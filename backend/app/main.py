"""
FastAPI application entry point for the Fake News Detector.

Registers all routers, sets up CORS for the React frontend, and initialises
the SQLite database on startup.
"""

import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from .database import init_db
from .routes import predict, metrics, feedback

# ─── Logging ──────────────────────────────────────────────────────────────────
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s  %(levelname)-8s  %(name)s  %(message)s",
)
logger = logging.getLogger(__name__)


# ─── Lifespan ─────────────────────────────────────────────────────────────────

@asynccontextmanager
async def lifespan(app: FastAPI):
    """Initialise the database on startup."""
    logger.info("Initialising database …")
    init_db()
    logger.info("Database ready.")
    yield
    logger.info("Shutting down Fake News Detector API.")


# ─── App ──────────────────────────────────────────────────────────────────────

app = FastAPI(
    title="Fake News Detector API",
    description=(
        "A linguistic-pattern classifier that flags potentially misleading articles. "
        "**Not a fact-checker** — this model identifies statistical patterns in writing "
        "style, not factual accuracy. Always verify claims through primary sources."
    ),
    version="1.0.0",
    lifespan=lifespan,
)

# Allow the Vite dev server (port 5173) and any localhost variant
app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:5173",
        "http://127.0.0.1:5173",
        "http://localhost:3000",
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# ─── Routers ──────────────────────────────────────────────────────────────────

app.include_router(predict.router, tags=["Prediction"])
app.include_router(metrics.router, tags=["Model"])
app.include_router(feedback.router, tags=["Feedback"])


@app.get("/", tags=["Health"])
async def health_check() -> dict:
    """Simple health-check endpoint."""
    return {"status": "ok", "service": "Fake News Detector API v1.0.0"}
