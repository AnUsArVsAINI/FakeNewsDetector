"""
Unit tests for the data cleaning functions in scripts/ingest.py.

These tests do NOT require the dataset files or a trained model.
They test the text-transformation functions in isolation.
"""

import sys
from pathlib import Path

import pytest

# Ensure backend/ is on path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "backend"))

from scripts.ingest import clean_text, strip_html, strip_urls, normalise_whitespace


class TestStripHtml:
    """Tests for the strip_html() function."""

    def test_removes_basic_tags(self) -> None:
        """HTML tags should be removed, leaving only text content."""
        result = strip_html("<p>Hello <b>world</b></p>")
        assert "Hello" in result
        assert "world" in result
        assert "<" not in result
        assert ">" not in result

    def test_handles_plain_text(self) -> None:
        """Plain text without HTML should be returned unchanged (modulo whitespace)."""
        result = strip_html("Just plain text here.")
        assert "Just plain text here." in result

    def test_handles_empty_string(self) -> None:
        """Empty string should return empty string."""
        assert strip_html("") == ""

    def test_handles_non_string(self) -> None:
        """Non-string input (e.g., NaN from pandas) should return empty string."""
        assert strip_html(None) == ""  # type: ignore[arg-type]

    def test_handles_nested_tags(self) -> None:
        """Deeply nested HTML should still yield clean text."""
        html = "<div><span><a href='http://example.com'>Link text</a></span></div>"
        result = strip_html(html)
        assert "Link text" in result
        assert "<" not in result


class TestStripUrls:
    """Tests for the strip_urls() function."""

    def test_removes_http_url(self) -> None:
        """HTTP URLs should be stripped from text."""
        result = strip_urls("Visit http://example.com for details.")
        assert "http" not in result
        assert "example.com" not in result

    def test_removes_https_url(self) -> None:
        """HTTPS URLs should be stripped from text."""
        result = strip_urls("See https://news.bbc.co.uk/article/123 for more.")
        assert "https" not in result

    def test_removes_www_url(self) -> None:
        """Bare www. URLs should also be stripped."""
        result = strip_urls("Go to www.reuters.com today.")
        assert "www." not in result

    def test_preserves_non_url_text(self) -> None:
        """Non-URL text should be preserved after stripping."""
        text = "The president announced new policies today."
        result = strip_urls(text)
        assert "president" in result
        assert "policies" in result


class TestNormaliseWhitespace:
    """Tests for the normalise_whitespace() function."""

    def test_collapses_spaces(self) -> None:
        """Multiple spaces should be collapsed to one."""
        assert normalise_whitespace("hello   world") == "hello world"

    def test_collapses_newlines(self) -> None:
        """Newlines should be collapsed to single space."""
        result = normalise_whitespace("line1\n\nline2\n")
        assert "\n" not in result
        assert "line1" in result

    def test_strips_leading_trailing(self) -> None:
        """Leading and trailing whitespace should be removed."""
        assert normalise_whitespace("  hello  ") == "hello"

    def test_handles_empty(self) -> None:
        """Empty string stays empty."""
        assert normalise_whitespace("") == ""

    def test_handles_tabs(self) -> None:
        """Tabs should be collapsed to single space."""
        result = normalise_whitespace("col1\t\tcol2")
        assert "\t" not in result
        assert "col1" in result


class TestCleanText:
    """Integration tests for the full clean_text() pipeline."""

    def test_full_pipeline(self) -> None:
        """HTML + URL + whitespace should all be cleaned in one pass."""
        raw = "<p>  Check out  http://spam.com  for  <b>fake news</b>!  </p>"
        result = clean_text(raw)
        assert "<" not in result
        assert "http" not in result
        assert "  " not in result  # No double spaces
        assert "fake news" in result

    def test_empty_input(self) -> None:
        """Empty input should produce empty output without errors."""
        assert clean_text("") == ""

    def test_real_headline_sample(self) -> None:
        """A realistic headline should pass through without mangling key words."""
        headline = "Senate passes $1.5 trillion budget — vote was 52-48"
        result = clean_text(headline)
        assert "Senate" in result
        assert "budget" in result
