"""
Predictor module for the Fake News Detector.

Handles:
  - Loading the trained TF-IDF vectorizer and Logistic Regression model from disk
  - Input validation (empty, too short, too long, non-English)
  - Prediction with confidence and top contributing features
  - Graceful errors when model artifacts are missing
"""

import json
import re
import logging
from dataclasses import dataclass, field
from pathlib import Path
from typing import Optional

import joblib
import numpy as np
from sklearn.pipeline import Pipeline
from sklearn.linear_model import LogisticRegression
from sklearn.feature_extraction.text import TfidfVectorizer

from .config import settings

logger = logging.getLogger(__name__)

# ─── Constants ────────────────────────────────────────────────────────────────

_LABEL_MAP = {0: "FAKE", 1: "REAL"}
_FAKE_LABEL = "FAKE"
_REAL_LABEL = "REAL"


# ─── Result dataclass ─────────────────────────────────────────────────────────

@dataclass
class PredictionResult:
    """Complete output of a single prediction call."""

    label: str                          # "FAKE" or "REAL"
    confidence: float                   # 0.0 – 1.0
    top_features: list[dict]            # [{"word": str, "weight": float}, ...]
    word_count: int
    language: Optional[str] = None
    warning: Optional[str] = None      # Non-None when result is unreliable


# ─── Model registry (singleton) ───────────────────────────────────────────────

class _ModelRegistry:
    """Singleton that loads model artifacts lazily and caches them in memory."""

    def __init__(self) -> None:
        self._vectorizer: Optional[TfidfVectorizer] = None
        self._model: Optional[LogisticRegression] = None
        self._loaded: bool = False

    def _load(self) -> None:
        """Load vectorizer and model from disk. Raises RuntimeError if missing."""
        vpath = Path(settings.vectorizer_path)
        mpath = Path(settings.model_path)

        if not vpath.exists():
            raise RuntimeError(
                f"Vectorizer not found at '{vpath}'. "
                "Run 'python scripts/train.py' inside the backend/ directory first."
            )
        if not mpath.exists():
            raise RuntimeError(
                f"Model not found at '{mpath}'. "
                "Run 'python scripts/train.py' inside the backend/ directory first."
            )

        try:
            self._vectorizer = joblib.load(vpath)
            self._model = joblib.load(mpath)
            self._loaded = True
            logger.info("Model artifacts loaded successfully from %s", settings.models_dir)
        except Exception as exc:
            raise RuntimeError(
                f"Failed to deserialize model artifacts: {exc}. "
                "The files may be corrupt — re-run the training script."
            ) from exc

    @property
    def vectorizer(self) -> TfidfVectorizer:
        """Return the loaded TF-IDF vectorizer, loading it on first access."""
        if not self._loaded:
            self._load()
        return self._vectorizer  # type: ignore[return-value]

    @property
    def model(self) -> LogisticRegression:
        """Return the loaded Logistic Regression model, loading it on first access."""
        if not self._loaded:
            self._load()
        return self._model  # type: ignore[return-value]

    def reload(self) -> None:
        """Force a fresh load of model artifacts from disk (useful after retraining)."""
        self._loaded = False
        self._load()


_registry = _ModelRegistry()


# ─── Text utilities ───────────────────────────────────────────────────────────

def _count_words(text: str) -> int:
    """Return the number of whitespace-separated tokens in *text*."""
    return len(text.split())


def _truncate(text: str, max_words: int) -> str:
    """
    Truncate *text* to at most *max_words* words.

    This prevents memory/latency issues on pathologically long inputs without
    crashing or silently mangling the output.
    """
    words = text.split()
    if len(words) <= max_words:
        return text
    return " ".join(words[:max_words])


def _detect_language(text: str) -> Optional[str]:
    """
    Detect the language of *text* using langdetect.

    Returns the ISO 639-1 language code (e.g. 'en', 'fr') or None if detection
    fails (e.g. text is too short or contains only numbers/punctuation).
    """
    try:
        from langdetect import detect, LangDetectException
        return detect(text)
    except Exception:
        return None


# ─── Feature extraction ───────────────────────────────────────────────────────

def _top_contributing_features(
    vectorizer: TfidfVectorizer,
    model: LogisticRegression,
    text: str,
    label_idx: int,
    n: int = 10,
) -> list[dict]:
    """
    Return the top *n* TF-IDF features that most influenced the prediction.

    For Logistic Regression the contribution of each feature is the product of
    its TF-IDF value in the document and its learned coefficient for the
    predicted class.  Only features present in the document (non-zero TF-IDF)
    are considered so that the explanation is grounded in the actual text.

    Args:
        vectorizer: Fitted TfidfVectorizer.
        model: Fitted LogisticRegression (binary classifier, coef_ shape (1, n_features)).
        text: The raw (cleaned) input text.
        label_idx: Index of the predicted class (0 = FAKE, 1 = REAL).
        n: Number of top features to return.

    Returns:
        List of dicts with keys 'word' and 'weight' sorted by |weight| descending.
    """
    tfidf_vec = vectorizer.transform([text])
    feature_names = np.array(vectorizer.get_feature_names_out())

    # coef_ is shape (1, n_features) for binary classification
    coefficients = model.coef_[0]

    # Element-wise product of TF-IDF value and class coefficient
    # We use the sign of the coefficient to indicate direction
    tfidf_array = tfidf_vec.toarray()[0]
    contributions = tfidf_array * coefficients

    # Only keep features that are actually present in the document
    present_mask = tfidf_array > 0
    if not present_mask.any():
        return []

    present_indices = np.where(present_mask)[0]
    present_contribs = contributions[present_indices]
    present_names = feature_names[present_indices]

    # For the predicted class:
    #   label_idx == 1 (REAL): positive contribution is good
    #   label_idx == 0 (FAKE): negative contribution (lower log-odds for REAL) is influential
    if label_idx == 0:
        # Flip sign so "most influential toward FAKE" have positive weight
        present_contribs = -present_contribs

    top_indices = np.argsort(present_contribs)[::-1][:n]

    result = []
    for idx in top_indices:
        weight = float(present_contribs[idx])
        if weight <= 0:
            break  # Only include features that actually push toward this label
        result.append({"word": str(present_names[idx]), "weight": round(weight, 4)})

    return result


# ─── Public prediction function ───────────────────────────────────────────────

def predict(title: str, text: str) -> PredictionResult:
    """
    Classify an article as FAKE or REAL and return a full explanation.

    Validates input for edge cases before calling the model:
      - Empty combined input → raises ValueError
      - Under MIN_WORD_COUNT words → returns result with low-confidence warning
      - Over MAX_WORD_COUNT words → truncates silently (logged)
      - Non-English → returns result with language warning

    Args:
        title: Article headline (may be empty string).
        text: Article body text (may be empty string).

    Returns:
        PredictionResult with label, confidence, top_features, and any warnings.

    Raises:
        ValueError: If the combined input is empty after stripping.
        RuntimeError: If model artifacts cannot be loaded.
    """
    # Combine title + body for a richer signal
    combined = f"{title.strip()} {text.strip()}".strip()

    # ── Edge case: empty input ─────────────────────────────────────────────
    if not combined:
        raise ValueError(
            "Input is empty. Please provide at least a headline or article body."
        )

    word_count = _count_words(combined)
    warning: Optional[str] = None

    # ── Edge case: too short ───────────────────────────────────────────────
    too_short = word_count < settings.min_word_count
    if too_short:
        warning = (
            f"Input has only {word_count} word(s) — fewer than the {settings.min_word_count} "
            "needed for a reliable classification. Treat this result with caution."
        )

    # ── Edge case: too long → truncate ────────────────────────────────────
    if word_count > settings.max_word_count:
        logger.warning(
            "Input has %d words, truncating to %d.", word_count, settings.max_word_count
        )
        combined = _truncate(combined, settings.max_word_count)
        word_count = settings.max_word_count

    # ── Language detection ────────────────────────────────────────────────
    lang = _detect_language(combined)
    if lang and lang != "en":
        lang_warning = (
            f"Detected language '{lang}' (not English). "
            "This model was trained on English text only — results may be unreliable."
        )
        warning = f"{warning} {lang_warning}".strip() if warning else lang_warning

    # ── Run model ─────────────────────────────────────────────────────────
    vectorizer = _registry.vectorizer
    model = _registry.model

    proba = model.predict_proba(vectorizer.transform([combined]))[0]
    label_idx = int(np.argmax(proba))
    confidence = float(proba[label_idx])
    label = _LABEL_MAP[label_idx]

    # ── Interpretability ──────────────────────────────────────────────────
    top_features = _top_contributing_features(
        vectorizer, model, combined, label_idx, n=settings.top_features_count
    )

    # ── If too short, cap confidence to signal unreliability ──────────────
    if too_short:
        confidence = min(confidence, 0.60)

    return PredictionResult(
        label=label,
        confidence=round(confidence, 4),
        top_features=top_features,
        word_count=word_count,
        language=lang,
        warning=warning,
    )


def load_metrics() -> dict:
    """
    Load the training evaluation metrics saved by the training script.

    Returns:
        Dict containing accuracy, precision, recall, f1, confusion_matrix, etc.

    Raises:
        RuntimeError: If the metrics file does not exist.
    """
    mpath = Path(settings.metrics_path)
    if not mpath.exists():
        raise RuntimeError(
            f"Metrics file not found at '{mpath}'. "
            "Run 'python scripts/train.py' inside the backend/ directory first."
        )
    with open(mpath, "r", encoding="utf-8") as f:
        return json.load(f)
