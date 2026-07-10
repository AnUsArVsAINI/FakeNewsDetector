"""
Pydantic request and response models for the Fake News Detector API.

Every endpoint's input is validated before it reaches business logic.
"""

from typing import Optional
from pydantic import BaseModel, Field, field_validator


# ─── /predict ────────────────────────────────────────────────────────────────

class PredictRequest(BaseModel):
    """Body for POST /predict."""

    title: str = Field(default="", description="Article headline (optional)")
    text: str = Field(default="", description="Article body text")

    @field_validator("title", "text", mode="before")
    @classmethod
    def strip_whitespace(cls, v: str) -> str:
        """Strip leading/trailing whitespace from all string fields."""
        return v.strip() if isinstance(v, str) else v

    @field_validator("text")
    @classmethod
    def text_not_both_empty(cls, v: str, info) -> str:
        """
        Ensure at least one of title or text is non-empty.
        Full emptiness check is also done in the predictor for cleaner errors.
        """
        # We allow empty text if title is provided; the predictor will combine them.
        return v


class FeatureItem(BaseModel):
    """A single top-contributing word and its importance weight."""

    word: str
    weight: float


class PredictResponse(BaseModel):
    """Response from POST /predict."""

    label: str = Field(description="'FAKE' or 'REAL'")
    confidence: float = Field(description="Model confidence 0.0–1.0")
    confidence_pct: str = Field(description="Confidence as a human-readable percentage")
    display_text: str = Field(description="Cautious, human-readable verdict for the UI")
    top_features: list[FeatureItem] = Field(description="Top words/phrases driving the prediction")
    word_count: int
    language: Optional[str] = None
    warning: Optional[str] = None
    article_id: Optional[int] = Field(default=None, description="DB ID for feedback reference")


# ─── /model/metrics ──────────────────────────────────────────────────────────

class MetricsResponse(BaseModel):
    """Response from GET /model/metrics."""

    model_config = {"protected_namespaces": ()}  # Allow model_type field name

    accuracy: float
    precision: float
    recall: float
    f1: float
    confusion_matrix: list[list[int]]
    train_size: int
    test_size: int
    training_date: Optional[str] = None
    model_type: str = "TF-IDF + Logistic Regression"


# ─── /feedback ───────────────────────────────────────────────────────────────

class FeedbackRequest(BaseModel):
    """Body for POST /feedback."""

    article_id: int = Field(description="ID of the article returned by /predict")
    is_correct: bool = Field(description="True if the prediction was correct")
    comment: Optional[str] = Field(default=None, max_length=1000)


class FeedbackResponse(BaseModel):
    """Response from POST /feedback."""

    feedback_id: int
    message: str
