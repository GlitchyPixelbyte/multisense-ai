"""Image validation, quality diagnostics, and preprocessing for MultiSense AI."""

from __future__ import annotations

import io
from dataclasses import dataclass, field
from pathlib import Path
from typing import List, Optional

import numpy as np
from PIL import Image, ImageOps, UnidentifiedImageError

from config.settings import SUPPORTED_IMAGE_EXTENSIONS, get_settings
from modules.ocr_processor import OCRResult, extract_text_with_ocr


class ImageValidationError(ValueError):
    """Raised when an uploaded or local image cannot be safely processed."""


@dataclass
class ProcessedImage:
    """Validated image payload ready for preview and Gemini analysis."""

    file_name: str
    mime_type: str
    image_bytes: bytes
    width: int
    height: int
    original_format: str
    color_mode: str
    file_size_bytes: int
    sharpness_score: float
    mean_brightness: float
    contrast_std: float
    quality_issues: List[str] = field(default_factory=list)
    ocr_result: Optional[OCRResult] = None

    @property
    def diagnostics_summary(self) -> str:
        issues = "; ".join(self.quality_issues) if self.quality_issues else "No major automated quality flags."
        return (
            f"Filename={self.file_name}, Dimensions={self.width}x{self.height}px, "
            f"Format={self.original_format}, Size={round(self.file_size_bytes / 1024, 1)}KB, "
            f"SharpnessScore={self.sharpness_score:.1f}, Brightness={self.mean_brightness:.1f}/255, "
            f"ContrastStd={self.contrast_std:.1f}. QualityFlags: {issues}"
        )

    @property
    def metadata_dict(self) -> dict:
        return {
            "file_name": self.file_name,
            "mime_type": self.mime_type,
            "width": self.width,
            "height": self.height,
            "original_format": self.original_format,
            "color_mode": self.color_mode,
            "file_size_bytes": self.file_size_bytes,
            "sharpness_score": round(self.sharpness_score, 2),
            "mean_brightness": round(self.mean_brightness, 2),
            "contrast_std": round(self.contrast_std, 2),
            "quality_issues": self.quality_issues,
            "ocr_available": self.ocr_result.available if self.ocr_result else False,
            "ocr_engine": self.ocr_result.engine if self.ocr_result else "not_run",
            "ocr_word_count": self.ocr_result.word_count if self.ocr_result else 0,
            "ocr_avg_word_confidence": self.ocr_result.avg_word_confidence if self.ocr_result else None,
        }


def _compute_image_metrics(rgb_img: Image.Image) -> tuple[float, float, float, List[str]]:
    """Estimate image sharpness, brightness, contrast, and common visual quality issues."""
    gray = np.asarray(rgb_img.convert("L"), dtype=np.float32)
    mean_brightness = float(gray.mean())
    contrast_std = float(gray.std())

    # Finite-difference gradient energy serves as a lightweight focus/blur proxy without OpenCV.
    if gray.shape[0] < 2 or gray.shape[1] < 2:
        sharpness_score = 0.0
    else:
        gx = np.diff(gray, axis=1)
        gy = np.diff(gray, axis=0)
        sharpness_score = float(np.mean(gx[:-1, :] ** 2 + gy[:, :-1] ** 2))

    width, height = rgb_img.size
    issues: List[str] = []

    if min(width, height) < 400:
        issues.append(f"Low resolution ({width}x{height}px); small text may be illegible.")
    if sharpness_score < 85.0:
        issues.append("Low edge sharpness detected (possible blur or out-of-focus capture).")
    if mean_brightness < 45.0:
        issues.append("Very dark image lighting; shadow regions may obscure details.")
    elif mean_brightness > 235.0:
        issues.append("Overexposed or washed-out highlights; low-contrast text may drop out.")
    if contrast_std < 22.0:
        issues.append("Low global contrast; faded ink or watermarked text may be missed.")

    aspect = max(width, height) / max(1, min(width, height))
    if aspect > 4.0:
        issues.append(f"Extreme aspect ratio ({aspect:.1f}:1); panoramic or strip crop may clip context.")

    return sharpness_score, mean_brightness, contrast_std, issues


def process_image_bytes(
    raw_bytes: bytes,
    file_name: str,
    run_ocr: bool = True,
) -> ProcessedImage:
    """Validate and preprocess image bytes without leaving temporary files on disk."""
    settings = get_settings()

    if not raw_bytes:
        raise ImageValidationError("The uploaded image file is empty (0 bytes).")

    if len(raw_bytes) > settings.max_file_size_bytes:
        raise ImageValidationError(
            f"Image '{file_name}' ({len(raw_bytes) / (1024 * 1024):.1f} MB) exceeds the "
            f"{settings.max_file_size_mb} MB size limit."
        )

    ext = Path(file_name).suffix.lower().lstrip(".")
    if ext and ext not in SUPPORTED_IMAGE_EXTENSIONS:
        raise ImageValidationError(
            f"Unsupported image extension '.{ext}'. Allowed formats: {', '.join(SUPPORTED_IMAGE_EXTENSIONS).upper()}."
        )

    try:
        with Image.open(io.BytesIO(raw_bytes)) as probe:
            probe.verify()
        with Image.open(io.BytesIO(raw_bytes)) as loaded:
            original_format = (loaded.format or ext or "PNG").upper()
            color_mode = loaded.mode
            oriented = ImageOps.exif_transpose(loaded)
            rgb_image = oriented.convert("RGB")
    except (UnidentifiedImageError, OSError, SyntaxError) as exc:
        raise ImageValidationError(f"Could not decode '{file_name}' as a valid image: {exc}") from exc

    if original_format not in {"PNG", "JPEG", "JPG", "WEBP"}:
        raise ImageValidationError(
            f"Decoded image format '{original_format}' is not supported. Use PNG, JPG, JPEG, or WEBP."
        )

    sharpness_score, mean_brightness, contrast_std, quality_issues = _compute_image_metrics(rgb_image)
    ocr_result = extract_text_with_ocr(rgb_image) if run_ocr else None

    # Normalize to clean PNG bytes for deterministic API upload unless already compact JPEG/WEBP
    out_buffer = io.BytesIO()
    if original_format in {"JPEG", "JPG"}:
        rgb_image.save(out_buffer, format="JPEG", quality=92)
        mime_type = "image/jpeg"
    elif original_format == "WEBP":
        rgb_image.save(out_buffer, format="WEBP", quality=92)
        mime_type = "image/webp"
    else:
        rgb_image.save(out_buffer, format="PNG")
        mime_type = "image/png"

    width, height = rgb_image.size
    return ProcessedImage(
        file_name=file_name,
        mime_type=mime_type,
        image_bytes=out_buffer.getvalue(),
        width=width,
        height=height,
        original_format=original_format,
        color_mode=color_mode,
        file_size_bytes=len(raw_bytes),
        sharpness_score=sharpness_score,
        mean_brightness=mean_brightness,
        contrast_std=contrast_std,
        quality_issues=quality_issues,
        ocr_result=ocr_result,
    )


def process_image_file(file_path: Path, run_ocr: bool = True) -> ProcessedImage:
    """Read an image file from disk and process it via process_image_bytes."""
    path = Path(file_path)
    if not path.exists() or not path.is_file():
        raise ImageValidationError(f"Image file not found: {path}")
    return process_image_bytes(path.read_bytes(), path.name, run_ocr=run_ocr)
