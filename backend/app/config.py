"""
Configuration module for the Fake News Detector backend.

All paths and thresholds are read from environment variables or a .env file,
so no file paths are hardcoded in source code.
"""

from pathlib import Path
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Application settings loaded from environment / .env file."""

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
        protected_namespaces=("settings_",),  # Suppress model_ prefix conflict warning
    )

    # Directory paths (relative to where the server is launched from)
    data_dir: str = "../data"
    models_dir: str = "../models"

    # Model artifact filenames
    vectorizer_filename: str = "tfidf_vectorizer.joblib"
    model_filename: str = "logreg_model.joblib"
    metrics_filename: str = "metrics.json"

    # Database
    database_url: str = "sqlite:///./fake_news.db"

    # Prediction thresholds
    min_word_count: int = 20
    max_word_count: int = 10_000
    top_features_count: int = 10

    @property
    def vectorizer_path(self) -> Path:
        """Absolute path to the saved TF-IDF vectorizer."""
        return Path(self.models_dir) / self.vectorizer_filename

    @property
    def model_path(self) -> Path:
        """Absolute path to the saved Logistic Regression model."""
        return Path(self.models_dir) / self.model_filename

    @property
    def metrics_path(self) -> Path:
        """Absolute path to the saved training metrics JSON."""
        return Path(self.models_dir) / self.metrics_filename


settings = Settings()
