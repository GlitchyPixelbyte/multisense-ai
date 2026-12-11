"""JSON recovery, Pydantic schema validation, and manual verification scoring."""

from __future__ import annotations

import json
import re
from typing import Any, Dict, List, Optional

from pydantic import ValidationError

from modules.schemas import (
    AnalysisResult,
    GeminiAnalysisPayload,
    InputType,
    ValidationOverallStatus,
    VerificationStatus,
)


class OutputValidationError(ValueError):
    """Raised when an AI response cannot be recovered into a valid schema."""


def _strip_markdown_fences(raw_text: str) -> str:
    cleaned = raw_text.strip()
    fence_match = re.search(r"```(?:json)?\s*([\s\S]*?)\s*```", cleaned, flags=re.IGNORECASE)
    if fence_match:
        return fence_match.group(1).strip()
    return cleaned


def _extract_balanced_json_object(text: str) -> Optional[str]:
    """Find the outermost balanced JSON `{...}` object while ignoring braces inside strings."""
    start = text.find("{")
    if start == -1:
        return None

    depth = 0
    in_string = False
    escape = False
    for idx in range(start, len(text)):
        ch = text[idx]
        if in_string:
            if escape:
                escape = False
            elif ch == "\\":
                escape = True
            elif ch == '"':
                in_string = False
            continue

        if ch == '"':
            in_string = True
        elif ch == "{":
            depth += 1
        elif ch == "}":
            depth -= 1
            if depth == 0:
                return text[start : idx + 1]
    return None


def _remove_trailing_commas(json_str: str) -> str:
    """Safely strip trailing commas before `}` or `]` outside quoted strings."""
    result: List[str] = []
    in_string = False
    escape = False
    i = 0
    length = len(json_str)

    while i < length:
        ch = json_str[i]
        if in_string:
            result.append(ch)
            if escape:
                escape = False
            elif ch == "\\":
                escape = True
            elif ch == '"':
                in_string = False
            i += 1
            continue

        if ch == '"':
            in_string = True
            result.append(ch)
            i += 1
            continue

        if ch == ",":
            j = i + 1
            while j < length and json_str[j] in " \t\r\n":
                j += 1
            if j < length and json_str[j] in "}]":
                i += 1
                continue

        result.append(ch)
        i += 1

    return "".join(result)


def recover_json_dict(raw_text: str) -> Dict[str, Any]:
    """Attempt deterministic recovery of JSON from an LLM response without fabricating data."""
    if raw_text is None or not str(raw_text).strip():
        raise OutputValidationError("AI returned an empty response; cannot extract JSON.")

    candidate = _strip_markdown_fences(str(raw_text))
    attempts = [candidate]

    balanced = _extract_balanced_json_object(candidate)
    if balanced and balanced != candidate:
        attempts.append(balanced)

    for attempt in list(attempts):
        no_trailing = _remove_trailing_commas(attempt)
        if no_trailing not in attempts:
            attempts.append(no_trailing)

    last_error: Optional[Exception] = None
    for text_variant in attempts:
        try:
            parsed = json.loads(text_variant)
            if isinstance(parsed, dict):
                return parsed
            last_error = ValueError(f"Expected JSON object at root, got {type(parsed).__name__}.")
        except Exception as exc:
            last_error = exc

    raise OutputValidationError(
        f"Failed to parse AI output as valid JSON after recovery attempts: {last_error}"
    )


def parse_and_validate_payload(raw_text: str) -> GeminiAnalysisPayload:
    """Recover JSON and validate strictly against `GeminiAnalysisPayload`."""
    data = recover_json_dict(raw_text)
    try:
        payload = GeminiAnalysisPayload.model_validate(data)
    except ValidationError as exc:
        raise OutputValidationError(
            f"AI JSON response failed structured schema validation: {exc}"
        ) from exc

    # Enforce that raw AI output never marks extracted items as human-verified.
    for item in payload.key_information:
        item.verification_status = "unverified"

    if (
        not payload.summary
        and not payload.key_information
        and not payload.explicit_facts
        and not payload.observations
    ):
        raise OutputValidationError(
            "AI response contained empty summary and no extracted facts or observations."
        )

    return payload


def build_analysis_result(
    payload: GeminiAnalysisPayload,
    *,
    file_name: str,
    input_type: InputType,
    prompt_version: str,
    prompt_label: str,
    model_used: str,
    analysis_mode: str,
    user_instructions: str,
    processing_time_ms: int,
    ocr_used: bool = False,
    extraction_status: str = "complete",
    source_metadata: Optional[Dict[str, Any]] = None,
    input_preview: str = "",
    system_warnings: Optional[List[str]] = None,
) -> AnalysisResult:
    """Merge validated Gemini output with objective processing provenance."""
    limitations = list(payload.limitations)
    for warning in system_warnings or []:
        if warning and warning not in limitations:
            limitations.append(warning)

    return AnalysisResult(
        **payload.model_dump(exclude={"limitations"}),
        limitations=limitations,
        file_name=file_name,
        input_type=input_type,
        prompt_version=prompt_version,
        prompt_label=prompt_label,
        model_used=model_used,
        analysis_mode=analysis_mode,
        user_instructions=user_instructions,
        processing_time_ms=processing_time_ms,
        ocr_used=ocr_used,
        extraction_status=extraction_status,
        source_metadata=source_metadata or {},
        input_preview=input_preview[:1500],
    )


def compute_manual_validation_metrics(
    verdicts: Dict[int, VerificationStatus],
) -> tuple[ValidationOverallStatus, Optional[float], int, int]:
    """Compute human-verified accuracy strictly from manually audited items.

    Returns (validation_status, accuracy_pct_or_none, reviewed_count, correct_count).
    Never computes accuracy when no items have been reviewed by a human.
    """
    reviewed = [status for status in verdicts.values() if status in {"correct", "incorrect", "uncertain"}]
    if not reviewed:
        return "pending_review", None, 0, 0

    correct_count = sum(1 for status in reviewed if status == "correct")
    incorrect_count = sum(1 for status in reviewed if status == "incorrect")
    accuracy_pct = round((correct_count / len(reviewed)) * 100.0, 2)

    if incorrect_count == 0 and correct_count == len(reviewed):
        overall: ValidationOverallStatus = "verified_accurate"
    elif correct_count > 0:
        overall = "partially_accurate"
    else:
        overall = "inaccurate"

    return overall, accuracy_pct, len(reviewed), correct_count
