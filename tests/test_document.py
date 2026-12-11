"""Tests for PyMuPDF document extraction, scanned-page detection, and error handling."""

from __future__ import annotations

from pathlib import Path

import pymupdf
import pytest

from modules.document_processor import DocumentValidationError, process_pdf_bytes, process_pdf_file


def test_digital_pdf_extraction_preserves_pages() -> None:
    sample = Path("sample_inputs/documents/test4_academic_schedule.pdf")
    processed = process_pdf_file(sample, run_ocr_on_scanned=True)
    assert processed.page_count == 2
    assert processed.extraction_status == "complete"
    assert processed.scanned_pages == []
    assert "[Page 1]" in processed.combined_marked_text
    assert "[Page 2]" in processed.combined_marked_text
    assert "20,500" in processed.combined_marked_text


def test_scanned_pdf_triggers_image_render_fallback() -> None:
    sample = Path("sample_inputs/documents/test5_scanned_invoice.pdf")
    processed = process_pdf_file(sample, run_ocr_on_scanned=True)
    assert processed.page_count == 2
    assert processed.scanned_pages == [1, 2]
    assert processed.extraction_status == "partial_ocr_or_vision"
    assert len(processed.rendered_page_images) == 2
    assert any("Scanned or sparse text" in w for w in processed.extraction_warnings)


def test_invalid_and_encrypted_pdf_rejected() -> None:
    with pytest.raises(DocumentValidationError, match="empty"):
        process_pdf_bytes(b"", "empty.pdf")

    with pytest.raises(DocumentValidationError, match="valid PDF header"):
        process_pdf_bytes(b"not a pdf", "bad.pdf")

    # Build a password-encrypted PDF in memory to confirm graceful rejection.
    doc = pymupdf.open()
    page = doc.new_page()
    page.insert_text((72, 72), "Secret")
    encrypted_bytes = doc.tobytes(
        encryption=pymupdf.PDF_ENCRYPT_AES_256,
        owner_pw="owner123",
        user_pw="user123",
    )
    doc.close()

    with pytest.raises(DocumentValidationError, match="encrypted"):
        process_pdf_bytes(encrypted_bytes, "locked.pdf")
