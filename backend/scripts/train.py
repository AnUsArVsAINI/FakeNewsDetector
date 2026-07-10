"""
Model training script for the Fake News Detector.

Usage (from the backend/ directory):
    python scripts/train.py

Workflow:
  1. Run the ingestion pipeline (or load existing cleaned_news.csv)
  2. Stratified 80/20 train/test split with fixed random seed
  3. Fit TF-IDF vectorizer + Logistic Regression
  4. Evaluate with accuracy, precision, recall, F1, and confusion matrix
  5. Save model + vectorizer + metrics to the models/ directory

All metrics are printed to stdout AND saved to metrics.json so the API
can serve them without re-running training.
"""

import json
import logging
import sys
from datetime import datetime, timezone
from pathlib import Path

import joblib
import numpy as np
import pandas as pd
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import (
    accuracy_score,
    classification_report,
    confusion_matrix,
    f1_score,
    precision_score,
    recall_score,
)
from sklearn.model_selection import train_test_split

# Allow running from project root or backend/
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from app.config import settings
from scripts.ingest import ingest

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s  %(levelname)-8s  %(message)s",
)
logger = logging.getLogger(__name__)

RANDOM_SEED = 42


# ─── Helpers ─────────────────────────────────────────────────────────────────


def load_or_ingest() -> pd.DataFrame:
    """
    Return the cleaned dataset, loading it from cache if available.

    If cleaned_news.csv already exists in DATA_DIR, load it directly to
    avoid re-running the (slow) cleaning pipeline on every training run.
    Otherwise run the full ingestion pipeline first.

    Returns:
        DataFrame with at least 'combined_text' and 'label' columns.
    """
    cleaned_path = Path(settings.data_dir) / "cleaned_news.csv"
    if cleaned_path.exists():
        logger.info("Loading pre-cleaned dataset from %s", cleaned_path)
        df = pd.read_csv(cleaned_path, encoding="utf-8")
    else:
        logger.info("No cached dataset found — running ingestion pipeline …")
        df = ingest(output_path=cleaned_path)
    return df


def split_data(
    df: pd.DataFrame,
    test_size: float = 0.2,
    random_state: int = RANDOM_SEED,
) -> tuple[pd.Series, pd.Series, pd.Series, pd.Series]:
    """
    Perform a stratified 80/20 train/test split.

    Stratification ensures class proportions are preserved in both splits,
    which matters here because FAKE/REAL counts may differ.

    Args:
        df: Cleaned DataFrame with 'combined_text' and 'label' columns.
        test_size: Fraction of data to reserve for testing.
        random_state: Fixed seed for reproducibility.

    Returns:
        Tuple of (X_train, X_test, y_train, y_test) as pandas Series.
    """
    X = df["combined_text"]
    y = df["label"]
    return train_test_split(
        X, y,
        test_size=test_size,
        random_state=random_state,
        stratify=y,
    )


def build_vectorizer() -> TfidfVectorizer:
    """
    Build and return a configured TF-IDF vectorizer.

    Settings rationale:
      - sublinear_tf=True   : dampens very high term frequencies (log scaling)
      - ngram_range=(1, 2)  : unigrams + bigrams capture common phrases
      - max_features=100000 : caps vocabulary size for memory/speed
      - min_df=3            : ignores very rare terms (likely noise/typos)
      - strip_accents='unicode': normalises accented characters

    Returns:
        Configured (unfitted) TfidfVectorizer instance.
    """
    return TfidfVectorizer(
        sublinear_tf=True,
        ngram_range=(1, 2),
        max_features=100_000,
        min_df=3,
        strip_accents="unicode",
        decode_error="replace",
    )


def build_model() -> LogisticRegression:
    """
    Build and return a configured Logistic Regression classifier.

    Settings rationale:
      - C=1.0        : default regularisation; adequate for TF-IDF features
      - max_iter=1000: enough iterations to converge on large sparse matrices
      - solver='lbfgs': efficient for binary classification with dense output
      - random_state : fixed for reproducibility

    Returns:
        Configured (unfitted) LogisticRegression instance.
    """
    return LogisticRegression(
        C=1.0,
        max_iter=1000,
        solver="lbfgs",
        random_state=RANDOM_SEED,
        n_jobs=-1,
    )


def evaluate(
    y_true: pd.Series,
    y_pred: np.ndarray,
    label_names: list[str] = None,
) -> dict:
    """
    Compute and return a full suite of classification metrics.

    Args:
        y_true: Ground-truth labels.
        y_pred: Model-predicted labels.
        label_names: Human-readable names for each class.

    Returns:
        Dict with accuracy, precision, recall, f1, confusion_matrix,
        and the full classification_report string.
    """
    if label_names is None:
        label_names = ["FAKE", "REAL"]

    acc = accuracy_score(y_true, y_pred)
    prec = precision_score(y_true, y_pred, average="weighted")
    rec = recall_score(y_true, y_pred, average="weighted")
    f1 = f1_score(y_true, y_pred, average="weighted")
    cm = confusion_matrix(y_true, y_pred).tolist()
    report = classification_report(y_true, y_pred, target_names=label_names)

    return {
        "accuracy": round(float(acc), 4),
        "precision": round(float(prec), 4),
        "recall": round(float(rec), 4),
        "f1": round(float(f1), 4),
        "confusion_matrix": cm,
        "classification_report": report,
    }


def print_metrics(metrics: dict, train_size: int, test_size: int) -> None:
    """
    Print a formatted metrics summary to stdout.

    Args:
        metrics: Dict returned by evaluate().
        train_size: Number of training samples.
        test_size: Number of test samples.
    """
    sep = "=" * 60
    print(f"\n{sep}")
    print("  FAKE NEWS DETECTOR — Training Results")
    print(sep)
    print(f"  Train samples : {train_size:,}")
    print(f"  Test  samples : {test_size:,}")
    print(f"  Accuracy      : {metrics['accuracy']:.4f}  ({metrics['accuracy']*100:.2f}%)")
    print(f"  Precision (W) : {metrics['precision']:.4f}")
    print(f"  Recall    (W) : {metrics['recall']:.4f}")
    print(f"  F1        (W) : {metrics['f1']:.4f}")
    print(f"\n  Confusion Matrix (rows=actual, cols=predicted):")
    print(f"              FAKE   REAL")
    cm = metrics["confusion_matrix"]
    print(f"  Actual FAKE [{cm[0][0]:6d} {cm[0][1]:6d}]")
    print(f"  Actual REAL [{cm[1][0]:6d} {cm[1][1]:6d}]")
    print(f"\n  Full Classification Report:")
    print(metrics["classification_report"])
    print(sep)


# ─── Main training entry point ───────────────────────────────────────────────


def train() -> None:
    """
    Run the full training pipeline end to end.

    1. Load/ingest data
    2. Train/test split
    3. Fit TF-IDF + LogReg
    4. Evaluate
    5. Save artifacts
    """
    # ── Data ──────────────────────────────────────────────────────────────
    df = load_or_ingest()

    required = {"combined_text", "label"}
    missing = required - set(df.columns)
    if missing:
        raise ValueError(
            f"Dataset is missing columns: {missing}. "
            "Re-run with a fresh dataset or delete cleaned_news.csv."
        )

    # Drop any rows that lost text during cleaning
    df = df.dropna(subset=["combined_text"])
    df = df[df["combined_text"].str.strip() != ""]

    logger.info("Training on %d samples after null-drop.", len(df))

    # ── Split ─────────────────────────────────────────────────────────────
    X_train, X_test, y_train, y_test = split_data(df)
    logger.info(
        "Split: %d train / %d test (stratified, seed=%d)",
        len(X_train), len(X_test), RANDOM_SEED,
    )

    # ── Fit ───────────────────────────────────────────────────────────────
    logger.info("Fitting TF-IDF vectorizer …")
    vectorizer = build_vectorizer()
    X_train_tfidf = vectorizer.fit_transform(X_train)
    X_test_tfidf = vectorizer.transform(X_test)
    logger.info("Vocabulary size: %d terms", len(vectorizer.vocabulary_))

    logger.info("Training Logistic Regression …")
    model = build_model()
    model.fit(X_train_tfidf, y_train)
    logger.info("Training complete.")

    # ── Evaluate ──────────────────────────────────────────────────────────
    y_pred = model.predict(X_test_tfidf)
    metrics = evaluate(y_test, y_pred)
    print_metrics(metrics, len(X_train), len(X_test))

    # ── Save artifacts ────────────────────────────────────────────────────
    models_dir = Path(settings.models_dir)
    models_dir.mkdir(parents=True, exist_ok=True)

    vpath = Path(settings.vectorizer_path)
    mpath = Path(settings.model_path)
    metrics_path = Path(settings.metrics_path)

    joblib.dump(vectorizer, vpath)
    logger.info("Vectorizer saved to %s", vpath)

    joblib.dump(model, mpath)
    logger.info("Model saved to %s", mpath)

    # Enrich metrics with metadata before saving
    metrics["train_size"] = len(X_train)
    metrics["test_size"] = len(X_test)
    metrics["model_type"] = "TF-IDF + Logistic Regression"
    metrics["training_date"] = datetime.now(timezone.utc).isoformat()

    with open(metrics_path, "w", encoding="utf-8") as f:
        json.dump(metrics, f, indent=2)
    logger.info("Metrics saved to %s", metrics_path)

    logger.info("All artifacts saved. The API is ready to serve predictions.")


if __name__ == "__main__":
    train()
