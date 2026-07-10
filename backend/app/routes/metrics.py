"""
GET /model/metrics endpoint.

Returns the evaluation metrics computed during the last training run.
"""

import logging
from fastapi import APIRouter, HTTPException, status
from ..models import MetricsResponse
from ..predictor import load_metrics

logger = logging.getLogger(__name__)
router = APIRouter()


@router.get(
    "/model/metrics",
    response_model=MetricsResponse,
    summary="Return training evaluation metrics",
    description=(
        "Returns accuracy, precision, recall, F1, and confusion matrix from the "
        "most recent training run. Run 'python scripts/train.py' first."
    ),
)
async def get_metrics() -> MetricsResponse:
    """
    Load and return the saved training evaluation metrics.

    Returns 503 if the metrics file is missing (training has not been run).
    """
    try:
        metrics = load_metrics()
    except RuntimeError as exc:
        raise HTTPException(status_code=status.HTTP_503_SERVICE_UNAVAILABLE, detail=str(exc))
    except Exception as exc:
        logger.exception("Unexpected error loading metrics")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to load metrics.",
        )

    return MetricsResponse(**metrics)
