"""
POST /feedback endpoint.

Accepts user corrections (thumbs up/down) and stores them for future retraining.
"""

import logging
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from ..database import get_db, Feedback, Article
from ..models import FeedbackRequest, FeedbackResponse

logger = logging.getLogger(__name__)
router = APIRouter()


@router.post(
    "/feedback",
    response_model=FeedbackResponse,
    summary="Submit feedback on a prediction",
    description=(
        "Accepts a thumbs-up or thumbs-down on a previous prediction identified "
        "by article_id. Stored for future retraining rounds."
    ),
)
async def submit_feedback(
    request: FeedbackRequest,
    db: Session = Depends(get_db),
) -> FeedbackResponse:
    """
    Store user feedback for a previously classified article.

    Returns 404 if the article_id does not exist in the database.
    """
    # Verify the article exists
    article = db.query(Article).filter(Article.id == request.article_id).first()
    if article is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Article with id={request.article_id} not found.",
        )

    # Determine what the user believes the correct label is
    if request.is_correct:
        user_label = article.predicted_label
    else:
        user_label = "REAL" if article.predicted_label == "FAKE" else "FAKE"

    try:
        fb = Feedback(
            article_id=request.article_id,
            user_label=user_label,
            is_correct=request.is_correct,
            comment=request.comment,
        )
        db.add(fb)
        db.commit()
        db.refresh(fb)
    except Exception as exc:
        logger.exception("Failed to persist feedback")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to save feedback.",
        )

    return FeedbackResponse(
        feedback_id=fb.id,
        message="Thank you for your feedback! It will be used to improve the model.",
    )
