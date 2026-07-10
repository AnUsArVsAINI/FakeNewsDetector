"""
Data ingestion and cleaning script for the Fake News Detector.

Usage (from the backend/ directory):
    python scripts/ingest.py

Supported dataset formats (auto-detected):
  1. Bisaillon format: Fake.csv + True.csv (Kaggle, approx 45k rows)
  2. Single-CSV format: fake_or_real_news.csv (columns: id, title, text, label)

Cleaning steps:
  1. Load dataset with robust encoding handling
  2. Drop rows with missing text
  3. Strip HTML tags (BeautifulSoup)
  4. Remove URLs
  5. Normalise whitespace
  6. Report row counts and class balance
"""

import re
import sys
import logging
from pathlib import Path

import pandas as pd
from bs4 import BeautifulSoup

# Allow running from project root or backend/
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from app.config import settings

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s  %(levelname)-8s  %(message)s",
)
logger = logging.getLogger(__name__)

_URL_RE = re.compile(r"https?://\S+|www\.\S+", re.IGNORECASE)


def strip_html(text: str) -> str:
    """
    Remove HTML tags from *text* using BeautifulSoup.

    Args:
        text: Raw text that may contain HTML markup.

    Returns:
        Plain text with all HTML tags removed.
    """
    if not isinstance(text, str):
        return ""
    return BeautifulSoup(text, "lxml").get_text(separator=" ")


def strip_urls(text: str) -> str:
    """
    Remove HTTP/HTTPS URLs and bare www. links from *text*.

    Args:
        text: Text potentially containing URLs.

    Returns:
        Text with URLs replaced by a single space.
    """
    return _URL_RE.sub(" ", text)


def normalise_whitespace(text: str) -> str:
    """
    Collapse multiple whitespace characters into one space.

    Args:
        text: Text with potentially irregular whitespace.

    Returns:
        Text with normalised single-space separation, stripped.
    """
    return re.sub(r"\s+", " ", text).strip()


def clean_text(text: str) -> str:
    """
    Apply the full cleaning pipeline: strip HTML, remove URLs, normalise whitespace.

    Args:
        text: Raw article text.

    Returns:
        Cleaned, whitespace-normalised text.
    """
    text = strip_html(text)
    text = strip_urls(text)
    text = normalise_whitespace(text)
    return text


def _load_csv_with_encoding(path: Path) -> pd.DataFrame:
    """
    Load a CSV file trying UTF-8, then latin-1, then cp1252.

    Args:
        path: Path to the CSV file.

    Returns:
        Loaded DataFrame.

    Raises:
        FileNotFoundError: If file does not exist.
        ValueError: If no encoding works.
    """
    if not path.exists():
        raise FileNotFoundError(f"Dataset file not found: {path}")
    for enc in ("utf-8", "latin-1", "cp1252"):
        try:
            df = pd.read_csv(path, encoding=enc)
            logger.info("Loaded %s (%d rows, encoding=%s)", path.name, len(df), enc)
            return df
        except UnicodeDecodeError:
            logger.warning("Encoding %s failed for %s, trying next ...", enc, path.name)
    raise ValueError(f"Could not read {path} with any supported encoding.")


def _load_bisaillon(data_dir: Path) -> pd.DataFrame:
    """
    Load the Bisaillon dual-CSV format: Fake.csv (label=0) + True.csv (label=1).

    Args:
        data_dir: Directory containing Fake.csv and True.csv.

    Returns:
        Combined DataFrame with integer label column.
    """
    df_fake = _load_csv_with_encoding(data_dir / "Fake.csv")
    df_fake["label"] = 0
    df_real = _load_csv_with_encoding(data_dir / "True.csv")
    df_real["label"] = 1
    return pd.concat([df_fake, df_real], ignore_index=True)


def _load_single_csv(data_dir: Path) -> pd.DataFrame:
    """
    Load the single-CSV format with columns: id, title, text, label (FAKE/REAL strings).

    Args:
        data_dir: Directory containing fake_or_real_news.csv.

    Returns:
        DataFrame with label mapped to 0=FAKE, 1=REAL.
    """
    df = _load_csv_with_encoding(data_dir / "fake_or_real_news.csv")
    df["label"] = df["label"].map({"FAKE": 0, "REAL": 1})
    if df["label"].isna().any():
        raise ValueError(
            "Unexpected label values in fake_or_real_news.csv. "
            "Expected only 'FAKE' and 'REAL'."
        )
    return df


def ingest(output_path: "Path | None" = None) -> pd.DataFrame:
    """
    Load, clean, and combine the Fake/Real news CSV datasets.

    Auto-detects which format is available in DATA_DIR:
      1. Bisaillon: Fake.csv + True.csv (~45,000 rows)
      2. Single-CSV: fake_or_real_news.csv (~6,335 rows)

    Args:
        output_path: If provided, save the cleaned DataFrame to this path.

    Returns:
        Cleaned combined DataFrame with columns: title, text, label, combined_text.

    Raises:
        FileNotFoundError: If no recognised dataset files are found.
    """
    data_dir = Path(settings.data_dir)

    if (data_dir / "Fake.csv").exists() and (data_dir / "True.csv").exists():
        logger.info("Detected Bisaillon format (Fake.csv + True.csv)")
        df = _load_bisaillon(data_dir)
    elif (data_dir / "fake_or_real_news.csv").exists():
        logger.info("Detected single-CSV format (fake_or_real_news.csv)")
        df = _load_single_csv(data_dir)
    else:
        raise FileNotFoundError(
            f"No dataset found in '{data_dir}'.\n"
            "Please place Fake.csv + True.csv (Kaggle Bisaillon dataset) "
            "or fake_or_real_news.csv in the data/ directory. See README."
        )

    logger.info("Total rows before cleaning: %d", len(df))

    for col in ("title", "text"):
        if col not in df.columns:
            df[col] = ""

    before = len(df)
    df = df.dropna(subset=["text"])
    df = df[df["text"].str.strip() != ""]
    dropped = before - len(df)
    if dropped:
        logger.warning("Dropped %d rows with missing/empty text.", dropped)

    logger.info("Cleaning text fields ...")
    df["title"] = df["title"].fillna("").apply(clean_text)
    df["text"] = df["text"].fillna("").apply(clean_text)
    df["combined_text"] = (df["title"] + " " + df["text"]).str.strip()

    counts = df["label"].value_counts()
    total = len(df)
    logger.info("=" * 60)
    logger.info("Dataset summary after cleaning:")
    logger.info("  Total rows  : %d", total)
    logger.info("  FAKE (0)    : %d  (%.1f%%)", counts.get(0, 0), 100 * counts.get(0, 0) / total)
    logger.info("  REAL (1)    : %d  (%.1f%%)", counts.get(1, 0), 100 * counts.get(1, 0) / total)
    logger.info("=" * 60)

    if output_path is not None:
        output_path.parent.mkdir(parents=True, exist_ok=True)
        df.to_csv(output_path, index=False, encoding="utf-8")
        logger.info("Saved cleaned dataset to %s", output_path)

    return df


if __name__ == "__main__":
    output = Path(settings.data_dir) / "cleaned_news.csv"
    ingest(output_path=output)
    logger.info("Ingestion complete.")
