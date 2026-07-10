"""
pytest configuration and shared fixtures.

Sets sys.path so that 'from app.xxx import ...' works when running
pytest from the project root or the tests/ directory.

Also changes the working directory to backend/ so that relative paths
in .env (e.g., MODELS_DIR=../models) resolve correctly.
"""

import os
import sys
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

# Project layout:
#   FAKE NEWS DETECTOR/
#     backend/         <-- must be the CWD when importing app modules
#     tests/
PROJECT_ROOT = Path(__file__).resolve().parents[1]
BACKEND_DIR = PROJECT_ROOT / "backend"

# Add backend/ to import path so 'from app.xxx import ...' works
sys.path.insert(0, str(BACKEND_DIR))

# Change working directory to backend/ so relative paths in .env resolve
os.chdir(BACKEND_DIR)


@pytest.fixture(scope="session")
def client():
    """
    Create a FastAPI TestClient for the full application.

    Session-scoped so the app (and SQLite DB) is initialised once per run.
    Explicitly calls init_db() to ensure all tables exist before tests run.
    """
    from app.database import init_db
    from app.main import app

    # Ensure DB tables are created before any request is made
    init_db()

    return TestClient(app)
