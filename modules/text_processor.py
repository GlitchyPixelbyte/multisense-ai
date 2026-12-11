"""Plain-text and TXT file validation, segmentation, and preprocessing."""

from __future__ import annotations

import re
from dataclasses import dataclass
from pathlib import Path
from typing import List

from config.settings import SUPPORTED_TEXT_EXTENSIONS, get_settings


class TextValidationError(ValueError):
    """Raised when text input is empty, invalid, or exceeds configured limits."""


@dataclass
class ProcessedText:
    """Validated text payload with paragraph markers for verifiable citations."""

    file_name: str
    raw_text: str
    numbered_text: str
    paragraphs: List[str]
    char_count: int
    word_count: int
    line_count: int
    paragraph_count: int
    encoding_used: str
    source_kind: str  # "manual_text" | "txt_file"

    @property
    def diagnostics_summary(self) -> str:
        return (
            f"Source={self.file_name} ({self.source_kind}), Characters={self.char_count}, "
            f"Words={self.word_count}, Lines={self.line_count}, Paragraphs={self.paragraph_count}, "
            f"Encoding={self.encoding_used}."
        )

    @property
    def metadata_dict(self) -> dict:
        return {
            "file_name": self.file_name,
            "source_kind": self.source_kind,
            "char_count": self.char_count,
            "word_count": self.word_count,
            "line_count": self.line_count,
            "paragraph_count": self.paragraph_count,
            "encoding_used": self.encoding_used,
        }


def decode_text_bytes(raw_bytes: bytes, file_name: str = "uploaded.txt") -> tuple[str, str]:
    """Decode uploaded TXT bytes cleanly with fallback encodings."""
    settings = get_settings()
    if not raw_bytes:
        raise TextValidationError(f"Uploaded text file '{file_name}' is empty (0 bytes).")
    if len(raw_bytes) > settings.max_text_size_bytes:
        raise TextValidationError(
            f"Text file '{file_name}' ({len(raw_bytes) / (1024 * 1024):.1f} MB) exceeds the "
            f"{settings.max_text_size_mb} MB limit."
        )

    ext = Path(file_name).suffix.lower().lstrip(".")
    if ext and ext not in SUPPORTED_TEXT_EXTENSIONS:
        raise TextValidationError(
            f"Unsupported text extension '.{ext}'. Only .TXT files or pasted text are supported."
        )

    for encoding in ("utf-8-sig", "utf-8", "cp1252", "latin-1"):
        try:
            return raw_bytes.decode(encoding), encoding
        except UnicodeDecodeError:
            continue
    raise TextValidationError(f"Unable to decode '{file_name}' as readable text.")


def process_text_input(
    text: str,
    file_name: str = "manual_text_input.txt",
    source_kind: str = "manual_text",
    encoding_used: str = "utf-8",
) -> ProcessedText:
    """Validate text and add `[Paragraph N]` markers for accurate source referencing."""
    settings = get_settings()

    if text is None or not str(text).strip():
        raise TextValidationError("Input text is empty. Paste text or upload a non-empty .txt file.")

    normalized = str(text).replace("\r\n", "\n").replace("\r", "\n").strip()
    byte_len = len(normalized.encode("utf-8"))
    if byte_len > settings.max_text_size_bytes:
        raise TextValidationError(
            f"Input text ({byte_len / (1024 * 1024):.1f} MB) exceeds the {settings.max_text_size_mb} MB limit."
        )

    paragraphs = [p.strip() for p in re.split(r"\n\s*\n+", normalized) if p.strip()]
    if not paragraphs:
        paragraphs = [normalized]

    numbered_lines = [f"[Paragraph {idx}] {para}" for idx, para in enumerate(paragraphs, start=1)]
    numbered_text = "\n\n".join(numbered_lines)

    words = [w for w in re.split(r"\s+", normalized) if w]
    lines = [ln for ln in normalized.split("\n") if ln.strip()]

    return ProcessedText(
        file_name=file_name,
        raw_text=normalized,
        numbered_text=numbered_text,
        paragraphs=paragraphs,
        char_count=len(normalized),
        word_count=len(words),
        line_count=len(lines),
        paragraph_count=len(paragraphs),
        encoding_used=encoding_used,
        source_kind=source_kind,
    )


def process_text_bytes(raw_bytes: bytes, file_name: str) -> ProcessedText:
    """Decode and validate uploaded `.txt` bytes."""
    decoded, encoding = decode_text_bytes(raw_bytes, file_name=file_name)
    return process_text_input(
        text=decoded,
        file_name=file_name,
        source_kind="txt_file",
        encoding_used=encoding,
    )


def process_text_file(file_path: Path) -> ProcessedText:
    """Load and validate a `.txt` file from disk."""
    path = Path(file_path)
    if not path.exists() or not path.is_file():
        raise TextValidationError(f"Text file not found: {path}")
    return process_text_bytes(path.read_bytes(), file_name=path.name)
