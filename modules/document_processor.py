"""PDF validation, PyMuPDF text extraction, scanned-page detection, and OCR fallback."""

from __future__ import annotations

import io
from dataclasses import dataclass, field
from pathlib import Path
from typing import Dict, List, Optional

import pymupdf
from PIL import Image

from config.settings import SUPPORTED_DOCUMENT_EXTENSIONS, get_settings
from modules.ocr_processor import extract_text_with_ocr, get_ocr_status


class DocumentValidationError(ValueError):
    """Raised when a PDF document cannot be opened, is empty, or is encrypted."""


@dataclass
class PDFPageExtract:
    """Per-page extraction record preserving page provenance."""

    page_number: int
    native_text: str
    ocr_text: str
    image_count: int
    drawing_count: int
    is_scanned_or_sparse: bool
    rendered_png_bytes: Optional[bytes] = None
    ocr_engine: Optional[str] = None
    ocr_warning: Optional[str] = None

    @property
    def combined_text(self) -> str:
        if self.native_text.strip():
            return self.native_text.strip()
        if self.ocr_text.strip():
            return f"[OCR Fallback Text]\n{self.ocr_text.strip()}"
        return ""


@dataclass
class ProcessedDocument:
    """Complete extracted PDF representation passed to Gemini and the UI."""

    file_name: str
    file_size_bytes: int
    page_count: int
    pdf_metadata: Dict[str, str]
    pages: List[PDFPageExtract]
    extraction_status: str  # "complete" | "partial_ocr_or_vision" | "incomplete"
    scanned_pages: List[int] = field(default_factory=list)
    extraction_warnings: List[str] = field(default_factory=list)
    ocr_used: bool = False
    rendered_page_images: List[tuple[int, bytes]] = field(default_factory=list)

    @property
    def combined_marked_text(self) -> str:
        sections: List[str] = []
        for page in self.pages:
            body = page.combined_text
            if body:
                sections.append(f"[Page {page.page_number}]\n{body}")
            else:
                sections.append(
                    f"[Page {page.page_number}]\n"
                    "[No selectable text extracted; rely on attached page image if rendered.]"
                )
        return "\n\n".join(sections)

    @property
    def ocr_excerpt(self) -> str:
        ocr_pages = [
            f"[Page {p.page_number} OCR ({p.ocr_engine})]\n{p.ocr_text}"
            for p in self.pages
            if p.ocr_text.strip()
        ]
        if not ocr_pages:
            ocr_status = get_ocr_status()
            return ocr_status["note"]
        return "\n\n".join(ocr_pages)[:3500]

    @property
    def diagnostics_summary(self) -> str:
        warnings = "; ".join(self.extraction_warnings) if self.extraction_warnings else "All pages yielded text."
        return (
            f"Filename={self.file_name}, Pages={self.page_count}, "
            f"ExtractionStatus={self.extraction_status}, ScannedOrSparsePages={self.scanned_pages or 'None'}, "
            f"RenderedImagesAttached={[p for p, _ in self.rendered_page_images] or 'None'}, "
            f"LocalOCRUsed={self.ocr_used}. Warnings: {warnings}"
        )

    @property
    def metadata_dict(self) -> dict:
        return {
            "file_name": self.file_name,
            "file_size_bytes": self.file_size_bytes,
            "page_count": self.page_count,
            "extraction_status": self.extraction_status,
            "scanned_pages": self.scanned_pages,
            "rendered_pages_count": len(self.rendered_page_images),
            "ocr_used": self.ocr_used,
            "extraction_warnings": self.extraction_warnings,
            "pdf_title": self.pdf_metadata.get("title") or "",
            "pdf_author": self.pdf_metadata.get("author") or "",
        }


def process_pdf_bytes(
    raw_bytes: bytes,
    file_name: str,
    run_ocr_on_scanned: bool = True,
    render_visual_pages: bool = True,
) -> ProcessedDocument:
    """Validate and extract text, metadata, and scanned page images from PDF bytes."""
    settings = get_settings()

    if not raw_bytes:
        raise DocumentValidationError(f"Uploaded PDF '{file_name}' is empty (0 bytes).")

    if len(raw_bytes) > settings.max_file_size_bytes:
        raise DocumentValidationError(
            f"PDF '{file_name}' ({len(raw_bytes) / (1024 * 1024):.1f} MB) exceeds the "
            f"{settings.max_file_size_mb} MB size limit."
        )

    ext = Path(file_name).suffix.lower().lstrip(".")
    if ext and ext not in SUPPORTED_DOCUMENT_EXTENSIONS:
        raise DocumentValidationError(
            f"Unsupported document extension '.{ext}'. Only PDF documents are supported."
        )

    if not raw_bytes.lstrip().startswith(b"%PDF-"):
        raise DocumentValidationError(
            f"File '{file_name}' does not appear to have a valid PDF header (%PDF-)."
        )

    try:
        doc = pymupdf.open(stream=raw_bytes, filetype="pdf")
    except Exception as exc:
        raise DocumentValidationError(f"Failed to open PDF '{file_name}': {exc}") from exc

    try:
        if doc.is_encrypted:
            raise DocumentValidationError(
                f"PDF '{file_name}' is password-protected or encrypted. Remove encryption before uploading."
            )

        page_count = doc.page_count
        if page_count == 0:
            raise DocumentValidationError(f"PDF '{file_name}' contains 0 pages.")

        raw_meta = doc.metadata or {}
        pdf_metadata = {
            "title": str(raw_meta.get("title") or "").strip(),
            "author": str(raw_meta.get("author") or "").strip(),
            "subject": str(raw_meta.get("subject") or "").strip(),
            "creator": str(raw_meta.get("creator") or "").strip(),
        }

        pages: List[PDFPageExtract] = []
        scanned_pages: List[int] = []
        extraction_warnings: List[str] = []
        rendered_page_images: List[tuple[int, bytes]] = []
        ocr_used = False
        ocr_status = get_ocr_status()

        for idx in range(page_count):
            page_num = idx + 1
            page = doc.load_page(idx)
            native_text = (page.get_text("text") or "").strip()
            images = page.get_images(full=True)
            drawings = page.get_drawings()

            is_scanned_or_sparse = len(native_text) < 40 and (len(images) > 0 or len(native_text) == 0)
            if is_scanned_or_sparse:
                scanned_pages.append(page_num)

            should_render = render_visual_pages and (
                is_scanned_or_sparse
                or (len(images) > 0 and page_count <= 6)
            )

            rendered_png: Optional[bytes] = None
            ocr_text = ""
            ocr_engine: Optional[str] = None
            ocr_warning: Optional[str] = None

            if should_render and len(rendered_page_images) < settings.max_pdf_pages_for_images:
                pix = page.get_pixmap(dpi=150)
                rendered_png = pix.tobytes("png")
                rendered_page_images.append((page_num, rendered_png))

                if is_scanned_or_sparse and run_ocr_on_scanned:
                    with Image.open(io.BytesIO(rendered_png)) as pil_page:
                        ocr_res = extract_text_with_ocr(pil_page)
                    ocr_engine = ocr_res.engine
                    ocr_warning = ocr_res.warning
                    if ocr_res.available and ocr_res.text:
                        ocr_text = ocr_res.text
                        ocr_used = True
            elif should_render and len(rendered_page_images) >= settings.max_pdf_pages_for_images:
                extraction_warnings.append(
                    f"Page {page_num} visual rendering skipped because render cap "
                    f"({settings.max_pdf_pages_for_images} pages) was reached."
                )

            pages.append(
                PDFPageExtract(
                    page_number=page_num,
                    native_text=native_text,
                    ocr_text=ocr_text,
                    image_count=len(images),
                    drawing_count=len(drawings),
                    is_scanned_or_sparse=is_scanned_or_sparse,
                    rendered_png_bytes=rendered_png,
                    ocr_engine=ocr_engine,
                    ocr_warning=ocr_warning,
                )
            )

        if scanned_pages:
            if not ocr_status["available"]:
                extraction_warnings.append(
                    f"Scanned or sparse text detected on page(s) {scanned_pages}. "
                    "Local Tesseract binary is unavailable; page images are sent to Gemini multimodal vision."
                )
            else:
                extraction_warnings.append(
                    f"Scanned or sparse text detected on page(s) {scanned_pages}; "
                    "rendered page images and Tesseract OCR fallback were applied."
                )

        pages_with_any_signal = sum(
            1 for p in pages if p.native_text or p.ocr_text or p.rendered_png_bytes is not None
        )
        if pages_with_any_signal < page_count:
            extraction_status = "incomplete"
            extraction_warnings.append(
                f"Only {pages_with_any_signal} of {page_count} pages yielded extractable text or rendered images."
            )
        elif scanned_pages:
            extraction_status = "partial_ocr_or_vision"
        else:
            extraction_status = "complete"

        return ProcessedDocument(
            file_name=file_name,
            file_size_bytes=len(raw_bytes),
            page_count=page_count,
            pdf_metadata=pdf_metadata,
            pages=pages,
            extraction_status=extraction_status,
            scanned_pages=scanned_pages,
            extraction_warnings=extraction_warnings,
            ocr_used=ocr_used,
            rendered_page_images=rendered_page_images,
        )
    finally:
        doc.close()


def process_pdf_file(
    file_path: Path,
    run_ocr_on_scanned: bool = True,
    render_visual_pages: bool = True,
) -> ProcessedDocument:
    """Open and extract a PDF file from disk."""
    path = Path(file_path)
    if not path.exists() or not path.is_file():
        raise DocumentValidationError(f"PDF file not found: {path}")
    return process_pdf_bytes(
        path.read_bytes(),
        file_name=path.name,
        run_ocr_on_scanned=run_ocr_on_scanned,
        render_visual_pages=render_visual_pages,
    )
