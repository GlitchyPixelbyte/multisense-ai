"""Tests for image validation, quality diagnostics, and OCR fallback."""

from __future__ import annotations

import io
from pathlib import Path

import pytest
from PIL import Image, ImageFilter

from modules.image_processor import ImageValidationError, process_image_bytes, process_image_file
from modules.ocr_processor import get_ocr_status


def test_clear_sample_image_processing() -> None:
    sample = Path("sample_inputs/images/test1_clear_notice_photo.png")
    processed = process_image_file(sample, run_ocr=True)
    assert processed.width == 1280
    assert processed.height == 920
    assert processed.mime_type == "image/png"
    assert processed.sharpness_score > 100.0
    assert processed.quality_issues == []


def test_blurry_receipt_quality_detection() -> None:
    sample = Path("sample_inputs/images/test2_receipt_blurry.jpg")
    processed = process_image_file(sample, run_ocr=True)
    assert processed.mime_type == "image/jpeg"
    assert processed.sharpness_score < 85.0
    assert any("sharpness" in issue.lower() or "blur" in issue.lower() for issue in processed.quality_issues)


def test_empty_and_corrupt_image_rejected() -> None:
    with pytest.raises(ImageValidationError, match="empty"):
        process_image_bytes(b"", "empty.png")

    with pytest.raises(ImageValidationError, match="Unsupported image extension"):
        process_image_bytes(b"abc", "malicious.exe")

    with pytest.raises(ImageValidationError, match="Could not decode"):
        process_image_bytes(b"not-a-real-image", "fake.png")


def test_low_resolution_image_flagged() -> None:
    tiny = Image.new("RGB", (200, 150), color=(240, 240, 240))
    tiny = tiny.filter(ImageFilter.GaussianBlur(radius=1.0))
    buf = io.BytesIO()
    tiny.save(buf, format="WEBP")
    processed = process_image_bytes(buf.getvalue(), "tiny.webp", run_ocr=False)
    assert processed.mime_type == "image/webp"
    assert any("Low resolution" in issue for issue in processed.quality_issues)


def test_ocr_status_never_crashes() -> None:
    status = get_ocr_status()
    assert "available" in status
    assert "note" in status
