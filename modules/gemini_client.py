"""Google Gemini API client and reusable multimodal processing engine."""

from __future__ import annotations

import time
from pathlib import Path
from typing import Any, Callable, List, Optional, Union

from google import genai
from google.genai import errors as genai_errors
from google.genai import types

from config.settings import RECOMMENDED_MODELS, get_settings, sanitize_error_message
from modules.document_processor import ProcessedDocument, process_pdf_bytes, process_pdf_file
from modules.image_processor import ProcessedImage, process_image_bytes, process_image_file
from modules.output_validator import (
    OutputValidationError,
    build_analysis_result,
    parse_and_validate_payload,
)
from modules.prompt_manager import build_prompt, get_prompt_spec
from modules.schemas import AnalysisResult, GeminiAnalysisPayload, InputType
from modules.text_processor import ProcessedText, process_text_bytes, process_text_file, process_text_input


class GeminiClientError(RuntimeError):
    """Base exception for sanitized Gemini API failures."""


class MissingAPIKeyError(GeminiClientError):
    """Raised when no GEMINI_API_KEY / GOOGLE_API_KEY is configured."""


class InvalidAPIKeyError(GeminiClientError):
    """Raised when the configured Gemini API key is rejected (401/403)."""


class QuotaExceededError(GeminiClientError):
    """Raised when API billing or quota limits are exhausted."""


class RateLimitError(GeminiClientError):
    """Raised when temporary API rate limits persist across retries."""


class RequestTimeoutError(GeminiClientError):
    """Raised when a Gemini API request exceeds the configured timeout."""


class NetworkFailureError(GeminiClientError):
    """Raised when network connectivity to the Gemini API fails."""


class ModelConfigurationError(GeminiClientError):
    """Raised when the selected Gemini model identifier is invalid or unsupported."""


def resolve_api_key(override_api_key: Optional[str] = None) -> str:
    """Resolve Gemini API key from session override or environment settings."""
    candidate = (override_api_key or "").strip() or get_settings().gemini_api_key.strip()
    if not candidate:
        raise MissingAPIKeyError(
            "GEMINI_API_KEY is not configured. Copy `.env.example` to `.env`, set your "
            "Google AI Studio API key, or enter a session key in the sidebar configuration."
        )
    return candidate


def _create_client(api_key: str, timeout_seconds: int) -> genai.Client:
    """Instantiate the official Google GenAI SDK client with timeout configuration."""
    return genai.Client(
        api_key=api_key,
        http_options=types.HttpOptions(timeout=timeout_seconds * 1000),
    )


def _classify_exception(exc: Exception, api_key: str, model_name: str) -> GeminiClientError:
    """Translate raw SDK/HTTP exceptions into clear, key-sanitized user errors."""
    clean_msg = sanitize_error_message(str(exc), api_key=api_key)
    lower_msg = clean_msg.lower()

    if isinstance(exc, GeminiClientError):
        return exc

    if isinstance(exc, TimeoutError) or "timeout" in lower_msg or "timed out" in lower_msg:
        return RequestTimeoutError(
            f"Gemini API request timed out. Try increasing GEMINI_TIMEOUT_SECONDS or using a lighter model. ({clean_msg})"
        )

    if isinstance(exc, genai_errors.APIError):
        status_code = getattr(exc, "code", None)
        if status_code in (401, 403) or "api key not valid" in lower_msg or "permission_denied" in lower_msg:
            return InvalidAPIKeyError(
                "Gemini API authentication failed (401/403). Verify that your GEMINI_API_KEY (in .env, Vercel/host environment variables, or the sidebar Session API Key field) is valid and active."
            )
        if status_code == 404 or "not found" in lower_msg:
            return ModelConfigurationError(
                f"Gemini model '{model_name}' was not found or is unsupported. Select a supported model such as `gemini-3.8-flash`."
            )
        if status_code == 429 or "resource_exhausted" in lower_msg:
            if "quota" in lower_msg or "billing" in lower_msg:
                return QuotaExceededError(
                    "Gemini API quota exceeded. Check your Google AI Studio usage limits or billing plan."
                )
            return RateLimitError(
                "Gemini API rate limit reached after retries. Wait briefly and retry your request."
            )
        if status_code in (500, 502, 503, 504):
            return NetworkFailureError(
                f"Gemini service returned a temporary server error (HTTP {status_code}). Please retry shortly."
            )
        return GeminiClientError(f"Gemini API error (HTTP {status_code}): {clean_msg}")

    if any(tok in lower_msg for tok in ("connection", "dns", "name resolution", "ssl", "network", "unreachable")):
        return NetworkFailureError(
            f"Network failure while contacting Gemini API. Check internet connectivity. ({clean_msg})"
        )

    return GeminiClientError(f"Unexpected error during Gemini processing: {clean_msg}")


def _is_retryable(exc: Exception) -> bool:
    if isinstance(exc, genai_errors.APIError):
        status_code = getattr(exc, "code", None)
        if status_code in (429, 500, 502, 503, 504):
            msg = str(exc).lower()
            if status_code == 429 and "quota" in msg and "per minute" not in msg:
                return False
            return True
    lower = str(exc).lower()
    return "rate limit" in lower or "temporarily unavailable" in lower


def list_available_models(api_key: Optional[str] = None) -> List[str]:
    """List multimodal-capable Gemini model IDs via SDK, falling back to configured defaults."""
    fallback_ids = [m["id"] for m in RECOMMENDED_MODELS]
    try:
        resolved_key = resolve_api_key(api_key)
        client = _create_client(resolved_key, timeout_seconds=15)
        discovered: List[str] = []
        for model in client.models.list():
            name = getattr(model, "name", "") or ""
            short = name.removeprefix("models/")
            if "gemini" in short.lower() and "embedding" not in short.lower():
                discovered.append(short)
        return discovered or fallback_ids
    except Exception:
        return fallback_ids


def _generate_structured_analysis(
    *,
    contents: Union[str, List[Any]],
    model_name: Optional[str] = None,
    api_key: Optional[str] = None,
    client_factory: Optional[Callable[[str, int], Any]] = None,
) -> tuple[GeminiAnalysisPayload, str, int]:
    """Execute Gemini structured JSON generation with retry, timeout, and validation."""
    settings = get_settings()
    resolved_key = resolve_api_key(api_key)
    target_model = (model_name or settings.gemini_model).strip() or settings.gemini_model

    factory = client_factory or _create_client
    client = factory(resolved_key, settings.gemini_timeout_seconds)

    config = types.GenerateContentConfig(
        response_mime_type="application/json",
        response_schema=GeminiAnalysisPayload,
        temperature=0.1,
    )

    last_exc: Optional[Exception] = None
    started = time.perf_counter()

    for attempt in range(1, settings.gemini_max_retries + 1):
        try:
            response = client.models.generate_content(
                model=target_model,
                contents=contents,
                config=config,
            )
            raw_text = getattr(response, "text", None) or ""
            payload = parse_and_validate_payload(raw_text)
            elapsed_ms = int((time.perf_counter() - started) * 1000)
            return payload, target_model, elapsed_ms
        except OutputValidationError:
            raise
        except Exception as exc:
            last_exc = exc
            if attempt < settings.gemini_max_retries and _is_retryable(exc):
                time.sleep(min(8.0, 1.5 * (2 ** (attempt - 1))))
                continue
            raise _classify_exception(exc, resolved_key, target_model) from exc

    assert last_exc is not None
    raise _classify_exception(last_exc, resolved_key, target_model)


def analyze_image(
    image_input: Union[ProcessedImage, Path, bytes],
    *,
    file_name: Optional[str] = None,
    prompt_version: str = "v3_advanced",
    analysis_mode: str = "General Visual Inspection",
    user_context: str = "",
    model_name: Optional[str] = None,
    api_key: Optional[str] = None,
    run_ocr: bool = True,
    client_factory: Optional[Callable[[str, int], Any]] = None,
) -> AnalysisResult:
    """Analyze an image via Pillow diagnostics, optional Tesseract OCR, and Gemini Vision."""
    if isinstance(image_input, ProcessedImage):
        processed = image_input
    elif isinstance(image_input, (Path, str)):
        processed = process_image_file(Path(image_input), run_ocr=run_ocr)
    elif isinstance(image_input, (bytes, bytearray)):
        processed = process_image_bytes(
            bytes(image_input),
            file_name=file_name or "uploaded_image.png",
            run_ocr=run_ocr,
        )
    else:
        raise TypeError("image_input must be ProcessedImage, Path/str, or bytes.")

    prompt_spec = get_prompt_spec("image", prompt_version)
    ocr_excerpt = ""
    if processed.ocr_result:
        if processed.ocr_result.available and processed.ocr_result.text:
            ocr_excerpt = (
                f"Engine={processed.ocr_result.engine}, "
                f"AvgWordConf={processed.ocr_result.avg_word_confidence}\n"
                f"{processed.ocr_result.text[:2500]}"
            )
        elif processed.ocr_result.warning:
            ocr_excerpt = processed.ocr_result.warning

    prompt_text = build_prompt(
        input_type="image",
        version=prompt_version,
        user_context=user_context,
        analysis_mode=analysis_mode,
        diagnostics_summary=processed.diagnostics_summary,
        ocr_excerpt=ocr_excerpt,
    )

    image_part = types.Part.from_bytes(data=processed.image_bytes, mime_type=processed.mime_type)
    payload, used_model, elapsed_ms = _generate_structured_analysis(
        contents=[prompt_text, image_part],
        model_name=model_name,
        api_key=api_key,
        client_factory=client_factory,
    )

    system_warnings = list(processed.quality_issues)
    if processed.ocr_result and processed.ocr_result.warning:
        system_warnings.append(processed.ocr_result.warning)

    return build_analysis_result(
        payload,
        file_name=processed.file_name,
        input_type="image",
        prompt_version=prompt_version,
        prompt_label=prompt_spec["label"],
        model_used=used_model,
        analysis_mode=analysis_mode,
        user_instructions=user_context,
        processing_time_ms=elapsed_ms,
        ocr_used=bool(processed.ocr_result and processed.ocr_result.available and processed.ocr_result.text),
        extraction_status="complete" if not processed.quality_issues else "quality_warnings_flagged",
        source_metadata=processed.metadata_dict,
        input_preview=f"Image {processed.width}x{processed.height}px ({processed.original_format})",
        system_warnings=system_warnings,
    )


def analyze_text(
    text_input: Union[ProcessedText, Path, bytes, str],
    *,
    file_name: Optional[str] = None,
    prompt_version: str = "v3_advanced",
    analysis_mode: str = "Standard Analysis",
    user_context: str = "",
    model_name: Optional[str] = None,
    api_key: Optional[str] = None,
    client_factory: Optional[Callable[[str, int], Any]] = None,
) -> AnalysisResult:
    """Analyze plain text or an uploaded TXT file with paragraph provenance."""
    if isinstance(text_input, ProcessedText):
        processed = text_input
    elif isinstance(text_input, Path):
        processed = process_text_file(text_input)
    elif isinstance(text_input, (bytes, bytearray)):
        processed = process_text_bytes(bytes(text_input), file_name=file_name or "uploaded_text.txt")
    elif isinstance(text_input, str):
        processed = process_text_input(
            text_input,
            file_name=file_name or "manual_text_input.txt",
            source_kind="manual_text",
        )
    else:
        raise TypeError("text_input must be ProcessedText, Path, bytes, or str.")

    prompt_spec = get_prompt_spec("text", prompt_version)
    prompt_text = build_prompt(
        input_type="text",
        version=prompt_version,
        user_context=user_context,
        analysis_mode=analysis_mode,
        diagnostics_summary=processed.diagnostics_summary,
    )

    full_prompt = f"{prompt_text}\n\nSOURCE TEXT WITH PARAGRAPH MARKERS:\n{processed.numbered_text}"
    payload, used_model, elapsed_ms = _generate_structured_analysis(
        contents=full_prompt,
        model_name=model_name,
        api_key=api_key,
        client_factory=client_factory,
    )

    return build_analysis_result(
        payload,
        file_name=processed.file_name,
        input_type="text",
        prompt_version=prompt_version,
        prompt_label=prompt_spec["label"],
        model_used=used_model,
        analysis_mode=analysis_mode,
        user_instructions=user_context,
        processing_time_ms=elapsed_ms,
        ocr_used=False,
        extraction_status="complete",
        source_metadata=processed.metadata_dict,
        input_preview=processed.raw_text[:800],
    )


def analyze_document(
    document_input: Union[ProcessedDocument, Path, bytes],
    *,
    file_name: Optional[str] = None,
    prompt_version: str = "v3_advanced",
    analysis_mode: str = "Structured Document Audit",
    user_context: str = "",
    model_name: Optional[str] = None,
    api_key: Optional[str] = None,
    run_ocr_on_scanned: bool = True,
    client_factory: Optional[Callable[[str, int], Any]] = None,
) -> AnalysisResult:
    """Analyze a PDF document combining PyMuPDF page text, rendered scan images, and OCR."""
    if isinstance(document_input, ProcessedDocument):
        processed = document_input
    elif isinstance(document_input, (Path, str)):
        processed = process_pdf_file(Path(document_input), run_ocr_on_scanned=run_ocr_on_scanned)
    elif isinstance(document_input, (bytes, bytearray)):
        processed = process_pdf_bytes(
            bytes(document_input),
            file_name=file_name or "uploaded_document.pdf",
            run_ocr_on_scanned=run_ocr_on_scanned,
        )
    else:
        raise TypeError("document_input must be ProcessedDocument, Path/str, or bytes.")

    prompt_spec = get_prompt_spec("document", prompt_version)
    prompt_text = build_prompt(
        input_type="document",
        version=prompt_version,
        user_context=user_context,
        analysis_mode=analysis_mode,
        diagnostics_summary=processed.diagnostics_summary,
        ocr_excerpt=processed.ocr_excerpt,
    )

    contents: List[Any] = [
        f"{prompt_text}\n\nEXTRACTED DOCUMENT TEXT BY PAGE:\n{processed.combined_marked_text}"
    ]
    for page_num, png_bytes in processed.rendered_page_images:
        contents.append(f"Rendered visual image of Page {page_num} (inspect carefully for scanned text, stamps, tables, and layout):")
        contents.append(types.Part.from_bytes(data=png_bytes, mime_type="image/png"))

    payload, used_model, elapsed_ms = _generate_structured_analysis(
        contents=contents,
        model_name=model_name,
        api_key=api_key,
        client_factory=client_factory,
    )

    return build_analysis_result(
        payload,
        file_name=processed.file_name,
        input_type="document",
        prompt_version=prompt_version,
        prompt_label=prompt_spec["label"],
        model_used=used_model,
        analysis_mode=analysis_mode,
        user_instructions=user_context,
        processing_time_ms=elapsed_ms,
        ocr_used=processed.ocr_used,
        extraction_status=processed.extraction_status,
        source_metadata=processed.metadata_dict,
        input_preview=processed.combined_marked_text[:800],
        system_warnings=processed.extraction_warnings,
    )


def process_input(
    input_type: InputType,
    payload: Any,
    **kwargs: Any,
) -> AnalysisResult:
    """Unified reusable entry point supporting image, text, and document modalities."""
    if input_type == "image":
        return analyze_image(payload, **kwargs)
    if input_type == "text":
        return analyze_text(payload, **kwargs)
    if input_type == "document":
        return analyze_document(payload, **kwargs)
    raise ValueError(f"Unsupported input_type '{input_type}'. Expected 'image', 'text', or 'document'.")
