"""Centralised runtime configuration for MultiSense AI.

Reads environment variables cleanly via python-dotenv without exposing secrets
in logs, exceptions, or user interface components.
"""

from __future__ import annotations

import os
import re
from dataclasses import dataclass, field
from pathlib import Path
from typing import Optional

from dotenv import load_dotenv

BASE_DIR = Path(__file__).resolve().parent.parent
ENV_FILE = BASE_DIR / ".env"

RECOMMENDED_MODELS: list[dict[str, str]] = [
    {
        "id": "gemini-3.5-flash-lite",
        "label": "Gemini 3.5 Flash-Lite (Recommended Default)",
        "notes": "Fast, reliable, cost-efficient multimodal model for text, images, and PDFs.",
    },
    {
        "id": "gemini-3.8-flash",
        "label": "Gemini 3.8 Flash",
        "notes": "Advanced flash model balancing speed and deep multimodal reasoning.",
    },
    {
        "id": "gemini-3.7-flash",
        "label": "Gemini 3.7 Flash",
        "notes": "High-capability Flash model for structured multimodal workflows.",
    },
    {
        "id": "gemini-4-hydrogen",
        "label": "Gemini 4 Hydrogen",
        "notes": "High-speed frontier multimodal model with strong structured reasoning.",
    },
    {
        "id": "gemini-4-neon",
        "label": "Gemini 4 Neon",
        "notes": "Higher reasoning depth for dense documents and complex visual layouts.",
    },
    {
        "id": "gemini-4-carbon",
        "label": "Gemini 4 Carbon",
        "notes": "Maximum reasoning capability for intricate multi-page analysis.",
    },
]

SUPPORTED_IMAGE_EXTENSIONS = ("png", "jpg", "jpeg", "webp")
SUPPORTED_TEXT_EXTENSIONS = ("txt",)
SUPPORTED_DOCUMENT_EXTENSIONS = ("pdf",)


def _parse_bool(raw: Optional[str], default: bool = False) -> bool:
    if raw is None:
        return default
    return raw.strip().lower() in {"1", "true", "yes", "on"}


def _parse_int(raw: Optional[str], default: int, minimum: int = 1) -> int:
    if raw is None or not raw.strip():
        return default
    try:
        value = int(raw.strip())
        return max(minimum, value)
    except ValueError:
        return default


def mask_api_key(api_key: Optional[str]) -> str:
    """Return a non-sensitive display mask for an API key."""
    if not api_key or not api_key.strip():
        return "Not configured"
    cleaned = api_key.strip()
    if len(cleaned) <= 8:
        return "••••"
    return f"••••{cleaned[-4:]}"


def sanitize_error_message(message: str, api_key: Optional[str] = None) -> str:
    """Remove any accidental API key strings or key query params from error messages."""
    sanitized = str(message)
    if api_key and api_key.strip() and len(api_key.strip()) >= 6:
        sanitized = sanitized.replace(api_key.strip(), "[REDACTED_API_KEY]")
    sanitized = re.sub(r"(key=)[^&\s]+", r"\1[REDACTED]", sanitized, flags=re.IGNORECASE)
    sanitized = re.sub(r"AIza[0-9A-Za-z\-_]{10,}", "[REDACTED_API_KEY]", sanitized)
    sanitized = re.sub(r"AQ\.[0-9A-Za-z\-_]{10,}", "[REDACTED_API_KEY]", sanitized)
    return sanitized


@dataclass(frozen=True)
class AppSettings:
    """Application settings loaded from environment variables and `.env`."""

    app_name: str = "MultiSense AI"
    app_subtitle: str = "Multimodal Image, Text & Document Understanding System"
    academic_context: str = "B.Tech CSE (2026–2030) | AI Tools & Prompt Engineering — Case Study 9"
    base_dir: Path = BASE_DIR
    sample_inputs_dir: Path = BASE_DIR / "sample_inputs"
    exports_dir: Path = BASE_DIR / "exports"
    reports_dir: Path = BASE_DIR / "reports"
    database_path: Path = BASE_DIR / "database" / "multisense.db"
    gemini_api_key: str = field(default="", repr=False)
    gemini_model: str = "gemini-3.5-flash-lite"
    gemini_timeout_seconds: int = 60
    gemini_max_retries: int = 3
    max_file_size_mb: int = 20
    max_text_size_mb: int = 5
    max_pdf_pages_for_images: int = 12
    tesseract_cmd: str = ""
    retain_uploaded_files: bool = False

    @property
    def max_file_size_bytes(self) -> int:
        return self.max_file_size_mb * 1024 * 1024

    @property
    def max_text_size_bytes(self) -> int:
        return self.max_text_size_mb * 1024 * 1024

    @property
    def has_api_key(self) -> bool:
        return bool(self.gemini_api_key and self.gemini_api_key.strip())

    @property
    def masked_api_key(self) -> str:
        return mask_api_key(self.gemini_api_key)

    def ensure_directories(self) -> None:
        """Create required local directories if missing."""
        self.database_path.parent.mkdir(parents=True, exist_ok=True)
        self.exports_dir.mkdir(parents=True, exist_ok=True)
        self.reports_dir.mkdir(parents=True, exist_ok=True)


def _build_settings() -> AppSettings:
    if ENV_FILE.exists():
        load_dotenv(dotenv_path=ENV_FILE, override=False)

    api_key = (
        os.getenv("GEMINI_API_KEY")
        or os.getenv("GOOGLE_API_KEY")
        or ""
    ).strip()

    is_vercel = _parse_bool(os.getenv("VERCEL"), default=False)
    default_db = "/tmp/multisense.db" if is_vercel else "database/multisense.db"
    raw_db_path = (os.getenv("DATABASE_PATH") or default_db).strip()
    db_path = Path(raw_db_path)
    if not db_path.is_absolute():
        db_path = BASE_DIR / db_path

    default_exports = "/tmp/multisense_exports" if is_vercel else "exports"
    raw_exports_dir = (os.getenv("EXPORTS_DIR") or default_exports).strip()
    exports_path = Path(raw_exports_dir)
    if not exports_path.is_absolute():
        exports_path = BASE_DIR / exports_path

    settings = AppSettings(
        gemini_api_key=api_key,
        gemini_model=(os.getenv("GEMINI_MODEL") or "gemini-3.5-flash-lite").strip(),
        gemini_timeout_seconds=_parse_int(os.getenv("GEMINI_TIMEOUT_SECONDS"), 60, minimum=5),
        gemini_max_retries=_parse_int(os.getenv("GEMINI_MAX_RETRIES"), 3, minimum=1),
        max_file_size_mb=_parse_int(os.getenv("MAX_FILE_SIZE_MB"), 20, minimum=1),
        max_text_size_mb=_parse_int(os.getenv("MAX_TEXT_SIZE_MB"), 5, minimum=1),
        max_pdf_pages_for_images=_parse_int(os.getenv("MAX_PDF_PAGES_FOR_IMAGES"), 12, minimum=1),
        tesseract_cmd=(os.getenv("TESSERACT_CMD") or "").strip(),
        database_path=db_path,
        exports_dir=exports_path,
        retain_uploaded_files=_parse_bool(os.getenv("RETAIN_UPLOADED_FILES"), default=False),
    )
    settings.ensure_directories()
    return settings


_CACHED_SETTINGS: Optional[AppSettings] = None


def get_settings() -> AppSettings:
    """Return cached application settings."""
    global _CACHED_SETTINGS
    if _CACHED_SETTINGS is None:
        _CACHED_SETTINGS = _build_settings()
    return _CACHED_SETTINGS


def reload_settings() -> AppSettings:
    """Reload settings from disk `.env` and process environment."""
    global _CACHED_SETTINGS
    if ENV_FILE.exists():
        load_dotenv(dotenv_path=ENV_FILE, override=True)
    _CACHED_SETTINGS = _build_settings()
    return _CACHED_SETTINGS
