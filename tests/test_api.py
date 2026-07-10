"""
API integration tests for the Fake News Detector endpoints.

Uses FastAPI's TestClient so no server needs to be running.
"""

import sys
from pathlib import Path

import pytest

_PROJECT_ROOT = Path(__file__).resolve().parents[1]
_BACKEND_DIR = _PROJECT_ROOT / "backend"
sys.path.insert(0, str(_BACKEND_DIR))

_MODELS_DIR = _PROJECT_ROOT / "models"
MODEL_MISSING = (
    not (_MODELS_DIR / "logreg_model.joblib").exists()
    or not (_MODELS_DIR / "tfidf_vectorizer.joblib").exists()
)
MODEL_SKIP_REASON = (
    "Model artifacts not found — run 'python scripts/train.py' first."
)


class TestHealthCheck:
    """The health-check endpoint should always be reachable."""

    def test_health_ok(self, client) -> None:
        """GET / should return 200 with status=ok."""
        resp = client.get("/")
        assert resp.status_code == 200
        assert resp.json()["status"] == "ok"


class TestPredictValidation:
    """Validate Pydantic input validation on POST /predict."""

    def test_empty_body_returns_400(self, client) -> None:
        """Completely empty title + text should return 400."""
        resp = client.post("/predict", json={"title": "", "text": ""})
        # Either 400 (empty input ValueError) or 503 (model missing) is acceptable
        assert resp.status_code in (400, 503), (
            f"Expected 400 or 503, got {resp.status_code}: {resp.text}"
        )

    def test_whitespace_only_returns_400(self, client) -> None:
        """Whitespace-only input should be treated as empty."""
        resp = client.post("/predict", json={"title": "   ", "text": "   "})
        assert resp.status_code in (400, 503)

    def test_missing_body_returns_422(self, client) -> None:
        """Sending no JSON body at all should return 422 Unprocessable Entity."""
        resp = client.post("/predict")
        # FastAPI returns 422 for malformed request bodies
        assert resp.status_code == 422


@pytest.mark.skipif(MODEL_MISSING, reason=MODEL_SKIP_REASON)
class TestPredictEndpoint:
    """Full predict endpoint tests (require trained model)."""

    REAL_PAYLOAD = {
        "title": "Federal Reserve raises interest rates",
        "text": (
            "The Federal Reserve on Wednesday raised its benchmark interest rate by "
            "a quarter percentage point, lifting the federal funds rate to a target "
            "range of 5.25 to 5.50 percent. Fed Chair Jerome Powell said officials "
            "remain attentive to inflation risks while monitoring the labor market. "
            "The decision was unanimous among voting members of the Federal Open "
            "Market Committee. Economists surveyed by Reuters had broadly expected "
            "the move following recent inflation data."
        ),
    }

    FAKE_PAYLOAD = {
        "title": "SHOCKING truth the government is HIDING from you!!!",
        "text": (
            "BREAKING anonymous sources have CONFIRMED the deep state is conspiring "
            "to hide explosive evidence that will DESTROY the mainstream narrative. "
            "Elites are PANICKING as patriots rise up across the nation. Share before "
            "they DELETE this! The truth will NOT be suppressed. Wake up sheeple the "
            "globalist cabal is collapsing and the media is lying to you every single "
            "day. This information is banned everywhere so spread it now before they "
            "silence us all permanently. Absolute proof of the coverup is emerging."
        ),
    }

    def test_predict_returns_200(self, client) -> None:
        """Valid article should return 200."""
        resp = client.post("/predict", json=self.REAL_PAYLOAD)
        assert resp.status_code == 200

    def test_predict_response_shape(self, client) -> None:
        """Response must contain required fields."""
        resp = client.post("/predict", json=self.REAL_PAYLOAD)
        data = resp.json()
        assert "label" in data
        assert "confidence" in data
        assert "display_text" in data
        assert "top_features" in data
        assert "word_count" in data

    def test_label_is_valid(self, client) -> None:
        """Label must be FAKE or REAL."""
        resp = client.post("/predict", json=self.REAL_PAYLOAD)
        assert resp.json()["label"] in ("FAKE", "REAL")

    def test_confidence_in_range(self, client) -> None:
        """Confidence must be between 0 and 1."""
        resp = client.post("/predict", json=self.REAL_PAYLOAD)
        conf = resp.json()["confidence"]
        assert 0.0 <= conf <= 1.0

    def test_display_text_is_cautious(self, client) -> None:
        """Display text must not be a bare FAKE or REAL verdict."""
        for payload in (self.REAL_PAYLOAD, self.FAKE_PAYLOAD):
            resp = client.post("/predict", json=payload)
            display = resp.json()["display_text"]
            # Must include confidence percentage
            assert "%" in display
            # Must not be bare label
            assert display not in ("FAKE", "REAL")

    def test_top_features_list(self, client) -> None:
        """top_features must be a list of word/weight dicts."""
        resp = client.post("/predict", json=self.REAL_PAYLOAD)
        features = resp.json()["top_features"]
        assert isinstance(features, list)
        if features:
            assert "word" in features[0]
            assert "weight" in features[0]

    def test_article_id_returned(self, client) -> None:
        """article_id must be returned for feedback linkage."""
        resp = client.post("/predict", json=self.REAL_PAYLOAD)
        assert "article_id" in resp.json()
        assert resp.json()["article_id"] is not None


@pytest.mark.skipif(MODEL_MISSING, reason=MODEL_SKIP_REASON)
class TestMetricsEndpoint:
    """Tests for GET /model/metrics."""

    def test_metrics_returns_200(self, client) -> None:
        """Should return 200 when model has been trained."""
        resp = client.get("/model/metrics")
        assert resp.status_code == 200

    def test_metrics_fields_present(self, client) -> None:
        """All required metric fields must be present."""
        resp = client.get("/model/metrics")
        data = resp.json()
        for field in ("accuracy", "precision", "recall", "f1", "confusion_matrix"):
            assert field in data, f"Missing field: {field}"

    def test_accuracy_is_reasonable(self, client) -> None:
        """Accuracy must be above 0.5 (better than random) for a valid model."""
        resp = client.get("/model/metrics")
        assert resp.json()["accuracy"] > 0.5


class TestFeedbackEndpoint:
    """Tests for POST /feedback."""

    @pytest.mark.skipif(MODEL_MISSING, reason=MODEL_SKIP_REASON)
    def test_feedback_on_valid_article(self, client) -> None:
        """Submit feedback for a newly predicted article."""
        # First create an article via /predict
        pred_resp = client.post("/predict", json={
            "title": "Test article for feedback",
            "text": "The president signed a new executive order affecting tax policy "
                    "and economic regulations nationwide, officials confirmed Thursday. "
                    "The measure will take effect in thirty days according to sources "
                    "familiar with the administration deliberations on this matter.",
        })
        assert pred_resp.status_code == 200
        article_id = pred_resp.json()["article_id"]

        # Submit feedback
        fb_resp = client.post("/feedback", json={
            "article_id": article_id,
            "is_correct": True,
        })
        assert fb_resp.status_code == 200
        assert "feedback_id" in fb_resp.json()

    def test_feedback_invalid_article_id_returns_404(self, client) -> None:
        """Feedback for a non-existent article_id should return 404."""
        resp = client.post("/feedback", json={
            "article_id": 999999,
            "is_correct": False,
        })
        assert resp.status_code == 404
