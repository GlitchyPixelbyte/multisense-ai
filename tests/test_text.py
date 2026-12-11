"""Tests for plain-text and TXT upload validation and paragraph tagging."""

from __future__ import annotations

from pathlib import Path

import pytest

from modules.text_processor import (
    TextValidationError,
    process_text_bytes,
    process_text_file,
    process_text_input,
)


def test_sample_memo_paragraph_segmentation() -> None:
    sample = Path("sample_inputs/text/test3_project_memo.txt")
    processed = process_text_file(sample)
    assert processed.paragraph_count == 5
    assert "[Paragraph 1]" in processed.numbered_text
    assert "[Paragraph 5]" in processed.numbered_text
    assert processed.word_count > 100
    assert processed.source_kind == "txt_file"


def test_manual_text_and_encoding_fallback() -> None:
    cp1252_bytes = "Budget — INR 12,000\n\nApproved by Lab".encode("cp1252")
    processed = process_text_bytes(cp1252_bytes, "notes.txt")
    assert processed.paragraph_count == 2
    assert "Budget" in processed.raw_text

    manual = process_text_input("First line.\n\nSecond paragraph.")
    assert manual.source_kind == "manual_text"
    assert manual.paragraph_count == 2


def test_empty_and_invalid_extension_rejected() -> None:
    with pytest.raises(TextValidationError, match="empty"):
        process_text_input("   \n  ")

    with pytest.raises(TextValidationError, match="empty"):
        process_text_bytes(b"", "empty.txt")

    with pytest.raises(TextValidationError, match="Unsupported text extension"):
        process_text_bytes(b"hello", "wrong.pdf")
