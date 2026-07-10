"""
POST /predict endpoint.

Accepts an article title + body, runs the classifier, persists the result to
the database, and returns a structured prediction with interpretability info.
"""
from __future__ import annotations

import json
import logging
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from ..database import get_db, Article
from ..models import PredictRequest, PredictResponse, FeatureItem
from ..predictor import predict, PredictionResult

logger = logging.getLogger(__name__)
router = APIRouter()

# Cautious display templates — never a bare FAKE/REAL verdict
_DISPLAY_TEMPLATES = {
    "FAKE": {
        "high":   "Likely misleading ({pct}% confidence) based on writing patterns",
        "medium": "Possibly misleading ({pct}% confidence) — treat with caution",
        "low":    "Uncertain ({pct}% confidence) — insufficient text for reliable analysis",
    },
    "REAL": {
        "high":   "Appears credible ({pct}% confidence) based on writing patterns",
        "medium": "Possibly credible ({pct}% confidence) — further verification recommended",
        "low":    "Uncertain ({pct}% confidence) — insufficient text for reliable analysis",
    },
}


def _confidence_tier(confidence: float) -> str:
    """Classify confidence into high/medium/low tier for display text selection."""
    if confidence >= 0.80:
        return "high"
    if confidence >= 0.60:
        return "medium"
    return "low"


def _build_display_text(label: str, confidence: float, warning: "Optional[str]") -> str:
    """
    Build a cautious, human-readable verdict string for the UI.

    Args:
        label: "FAKE" or "REAL".
        confidence: Model confidence 0.0–1.0.
        warning: Optional warning (short input, non-English, etc.).

    Returns:
        Formatted display string appropriate for the confidence level.
    """
    pct = round(confidence * 100)
    tier = _confidence_tier(confidence)
    template = _DISPLAY_TEMPLATES.get(label, _DISPLAY_TEMPLATES["FAKE"])
    text = template[tier].format(pct=pct)
    return text


@router.post(
    "/predict",
    response_model=PredictResponse,
    summary="Classify an article as FAKE or REAL",
    description=(
        "Accepts a news article title and/or body text, runs the TF-IDF + "
        "Logistic Regression classifier, and returns a label, confidence score, "
        "and the top words/phrases that drove the prediction."
    ),
)
async def predict_endpoint(
    request: PredictRequest,
    db: Session = Depends(get_db),
) -> PredictResponse:
    """
    Classify the submitted article and return a full prediction with explanation.

    Returns 422 for Pydantic validation failures.
    Returns 400 for empty input.
    Returns 503 if model artifacts are not available.
    """
    # ── Run prediction ────────────────────────────────────────────────────
    try:
        result: PredictionResult = predict(request.title, request.text)
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc))
    except RuntimeError as exc:
        raise HTTPException(status_code=status.HTTP_503_SERVICE_UNAVAILABLE, detail=str(exc))
    except Exception as exc:
        logger.exception("Unexpected error during prediction")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="An unexpected error occurred during classification.",
        )

    # ── Persist to DB ─────────────────────────────────────────────────────
    try:
        article = Article(
            title=request.title or None,
            text=request.text,
            predicted_label=result.label,
            confidence=result.confidence,
            top_features=json.dumps([f["word"] for f in result.top_features]),
            word_count=result.word_count,
            language_detected=result.language,
            warning=result.warning,
        )
        db.add(article)
        db.commit()
        db.refresh(article)
        article_id = article.id
    except Exception:
        logger.exception("Failed to persist article to database")
        article_id = None

    # ── Build response ────────────────────────────────────────────────────
    display_text = _build_display_text(result.label, result.confidence, result.warning)

    return PredictResponse(
        label=result.label,
        confidence=result.confidence,
        confidence_pct=f"{round(result.confidence * 100)}%",
        display_text=display_text,
        top_features=[FeatureItem(**f) for f in result.top_features],
        word_count=result.word_count,
        language=result.language,
        warning=result.warning,
        article_id=article_id,
    )
