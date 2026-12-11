"""Optional local Tesseract OCR integration with graceful unavailability fallback."""

from __future__ import annotations

import shutil
from dataclasses import dataclass
from typing import Optional

import pytesseract
from PIL import Image

from config.settings import get_settings


@dataclass
class OCRResult:
    """Structured result from attempting local Tesseract OCR."""

    available: bool
    text: str
    engine: str
    word_count: int = 0
    avg_word_confidence: Optional[float] = None
    warning: Optional[str] = None
    error: Optional[str] = None


def _resolve_tesseract_executable() -> Optional[str]:
    settings = get_settings()
    if settings.tesseract_cmd:
        candidate = shutil.which(settings.tesseract_cmd) or settings.tesseract_cmd
        if candidate:
            return candidate
    return shutil.which("tesseract")


def get_ocr_status() -> dict:
    """Check whether local Tesseract OCR binary is installed and callable."""
    executable = _resolve_tesseract_executable()
    if not executable:
        return {
            "available": False,
            "engine": "unavailable",
            "executable": None,
            "version": None,
            "note": (
                "Tesseract OCR binary is not installed on this system. "
                "MultiSense AI will use Gemini's native multimodal vision OCR instead."
            ),
        }

    pytesseract.pytesseract.tesseract_cmd = executable
    try:
        version = str(pytesseract.get_tesseract_version())
        return {
            "available": True,
            "engine": "tesseract",
            "executable": executable,
            "version": version,
            "note": f"Local Tesseract OCR v{version} active as auxiliary fallback.",
        }
    except Exception as exc:
        return {
            "available": False,
            "engine": "unavailable",
            "executable": executable,
            "version": None,
            "note": f"Tesseract executable found but could not run ({exc}). Using Gemini multimodal vision.",
        }


def extract_text_with_ocr(image: Image.Image) -> OCRResult:
    """Run local Tesseract OCR on a PIL image if the binary is available."""
    status = get_ocr_status()
    if not status["available"]:
        return OCRResult(
            available=False,
            text="",
            engine="gemini_vision_fallback",
            warning=status["note"],
        )

    try:
        rgb_image = image.convert("RGB")
        extracted_text = pytesseract.image_to_string(rgb_image).strip()

        confidences = []
        try:
            data = pytesseract.image_to_data(rgb_image, output_type=pytesseract.Output.DICT)
            for raw_conf, word in zip(data.get("conf", []), data.get("text", [])):
                if str(word).strip():
                    conf_val = float(raw_conf)
                    if conf_val >= 0:
                        confidences.append(conf_val)
        except Exception:
            confidences = []

        words = [w for w in extracted_text.split() if w]
        avg_conf = round(sum(confidences) / len(confidences), 2) if confidences else None

        warning = None
        if not extracted_text:
            warning = "Tesseract OCR returned no readable characters; image may be non-textual, blurry, or skewed."

        return OCRResult(
            available=True,
            text=extracted_text,
            engine=f"tesseract_v{status.get('version') or 'unknown'}",
            word_count=len(words),
            avg_word_confidence=avg_conf,
            warning=warning,
        )
    except Exception as exc:
        return OCRResult(
            available=True,
            text="",
            engine="tesseract_error",
            warning="Local Tesseract OCR failed; falling back to Gemini multimodal vision.",
            error=str(exc),
        )
