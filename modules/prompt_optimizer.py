"""Gemini-powered Prompt Engineering Optimization Engine for MultiSense AI."""

from __future__ import annotations

import difflib
import time
from typing import Any, Callable, Dict, List, Optional, Type, TypeVar

from google.genai import types
from pydantic import BaseModel, ValidationError

from config.settings import get_settings
from modules.document_processor import ProcessedDocument
from modules.gemini_client import (
    GeminiClientError,
    _classify_exception,
    _create_client,
    _is_retryable,
    resolve_api_key,
)
from modules.image_processor import ProcessedImage
from modules.output_validator import (
    OutputValidationError,
    build_analysis_result,
    parse_and_validate_payload,
    recover_json_dict,
)
from modules.schemas import (
    AnalysisResult,
    GeminiAnalysisPayload,
    InputPromptAudit,
    InputType,
    MergedPromptPayload,
    PromptSuggestionItem,
    SuggestionsBatchPayload,
    TechniqueSuggestionGroup,
)
from modules.text_processor import ProcessedText

TModel = TypeVar("TModel", bound=BaseModel)


class PromptOptimizationError(ValueError):
    """Raised when prompt optimization inputs or responses are invalid."""


PROMPT_TECHNIQUES: List[Dict[str, str]] = [
    {
        "id": "zero_shot",
        "name": "Zero-Shot Prompting",
        "short_explanation": "Direct, unambiguous task instructions without examples, relying on sharp criteria and boundary definitions.",
        "purpose": "Clarify extraction targets, priorities, and non-fabrication boundaries concisely.",
        "example": "\"Extract invoice number, total payable, and due date; set unreadable digits to null.\"",
        "tooltip": "Best when you want crisp instructions without adding long few-shot examples.",
    },
    {
        "id": "few_shot",
        "name": "Few-Shot Prompting",
        "short_explanation": "Provides 1–3 input-output demonstration pairs illustrating standard cases, missing fields, and edge ambiguities.",
        "purpose": "Stabilize formatting, null-handling, and phrasing on tricky or domain-specific inputs.",
        "example": "\"Example missing field -> {'field': 'Approval Signature', 'value': null, 'confidence': 'low'}\"",
        "tooltip": "Reduces schema drift and teaches the model exactly how to report illegible or missing items.",
    },
    {
        "id": "contextual",
        "name": "Contextual Prompting",
        "short_explanation": "Injects domain background, workflow purpose, reader audience, and capture diagnostics (blur, OCR hints, PDF layout).",
        "purpose": "Align extraction depth and vocabulary with how the output will actually be used.",
        "example": "\"This is a thermal cafe receipt with mild camera blur; prioritize arithmetic verification.\"",
        "tooltip": "Helps Gemini weigh noise, domain terminology, and business or academic goals.",
    },
    {
        "id": "role_based",
        "name": "Role-Based Prompting",
        "short_explanation": "Assigns a specialized analyst persona with explicit accountability standards and domain verification habits.",
        "purpose": "Anchor tone, analytical rigor, and conservative caution against speculation.",
        "example": "\"Act as a forensic academic document auditor checking figures for human sign-off.\"",
        "tooltip": "Frames epistemic discipline and domain perspective.",
    },
    {
        "id": "structured_output",
        "name": "Structured Output Prompting",
        "short_explanation": "Enforces explicit field-level formatting, atomic key-value granularity, null conventions, and ordered sections.",
        "purpose": "Guarantee downstream compatibility with JSON validators, Excel sheets, and UI tables.",
        "example": "\"Keep dates in ISO or verbatim format and split each table row into an atomic key_information item.\"",
        "tooltip": "Prevents merged multi-fact blobs and inconsistent naming across runs.",
    },
    {
        "id": "constraint_based",
        "name": "Constraint-Based Prompting",
        "short_explanation": "Sets strict negative boundaries prohibiting guessing, extrapolation, or conflating facts with recommendations.",
        "purpose": "Curb hallucinations on smudged, cropped, or incomplete regions.",
        "example": "\"Do NOT guess obscured characters; record 'unknown (illegible)' and explain in uncertainties.\"",
        "tooltip": "Critical guardrail whenever source quality is imperfect or stakes are high.",
    },
    {
        "id": "task_decomposition",
        "name": "Step-by-Step Task Decomposition",
        "short_explanation": "Breaks complex analysis into sequential sub-tasks: classify -> extract -> cross-verify -> separate inferences.",
        "purpose": "Reduce missed details on multi-page PDFs, tables, and dense images.",
        "example": "\"Stage 1: Audit legibility. Stage 2: Extract fields per page. Stage 3: Cross-check totals.\"",
        "tooltip": "Improves thoroughness on multi-section or multi-page inputs.",
    },
    {
        "id": "evidence_grounded",
        "name": "Evidence-Grounded Prompting",
        "short_explanation": "Requires every extracted claim to cite an exact page number, paragraph index, or visual region.",
        "purpose": "Enable rapid human verification against the original source and isolate unsupported inferences.",
        "example": "\"Cite 'Page 2, Table 1' or 'Paragraph 3' in source_reference; separate explicit_facts from ai_interpretations.\"",
        "tooltip": "Essential for academic verification, compliance audits, and source provenance.",
    },
    {
        "id": "custom_technique",
        "name": "Custom Prompting Technique",
        "short_explanation": "Define your own specialized prompting strategy (e.g., Rubric-Aligned Grading, Cross-Table Reconciliation, Chain-of-Verification).",
        "purpose": "Incorporate domain-specific or experimental prompting methods not listed above.",
        "example": "\"Chain-of-Verification: generate draft claims, list verification questions, then emit only verified fields.\"",
        "tooltip": "Enter any custom technique name and instructions; Gemini will tailor 4 concrete suggestions for it.",
    },
]

PROMPT_TECHNIQUES_BY_ID: Dict[str, Dict[str, str]] = {t["id"]: t for t in PROMPT_TECHNIQUES}

QUICK_MODE_TECHNIQUES: List[str] = [
    "Zero-Shot Prompting",
    "Few-Shot Prompting",
    "Contextual Prompting",
    "Role-Based Prompting",
    "Structured Output Prompting",
    "Constraint-Based Prompting",
    "Evidence-Grounded Prompting",
]


def _run_structured_gemini_call(
    *,
    contents: Any,
    response_schema: Type[TModel],
    model_name: Optional[str] = None,
    api_key: Optional[str] = None,
    client_factory: Optional[Callable[[str, int], Any]] = None,
    temperature: float = 0.2,
    max_output_tokens: Optional[int] = None,
) -> TModel:
    """Execute a structured JSON Gemini API call with retry, timeout, recovery, and key protection."""
    settings = get_settings()
    resolved_key = resolve_api_key(api_key)
    target_model = (model_name or settings.gemini_model).strip() or settings.gemini_model
    factory = client_factory or _create_client
    client = factory(resolved_key, settings.gemini_timeout_seconds)

    config_kwargs: Dict[str, Any] = {
        "response_mime_type": "application/json",
        "response_schema": response_schema,
        "temperature": temperature,
    }
    if max_output_tokens is not None:
        config_kwargs["max_output_tokens"] = max_output_tokens
    config = types.GenerateContentConfig(**config_kwargs)

    last_exc: Optional[Exception] = None
    for attempt in range(1, settings.gemini_max_retries + 1):
        try:
            response = client.models.generate_content(
                model=target_model,
                contents=contents,
                config=config,
            )
            raw_text = getattr(response, "text", None) or ""
            data = recover_json_dict(raw_text)
            try:
                return response_schema.model_validate(data)
            except ValidationError as exc:
                raise OutputValidationError(
                    f"Gemini optimization output failed schema validation: {exc}"
                ) from exc
        except (OutputValidationError, GeminiClientError):
            raise
        except Exception as exc:
            last_exc = exc
            if attempt < settings.gemini_max_retries and _is_retryable(exc):
                time.sleep(min(8.0, 1.5 * (2 ** (attempt - 1))))
                continue
            raise _classify_exception(exc, resolved_key, target_model) from exc

    assert last_exc is not None
    raise _classify_exception(last_exc, resolved_key, target_model)


def build_multimodal_prompt_contents(
    input_type: InputType,
    processed_payload: Any,
    instruction_text: str,
) -> List[Any]:
    """Attach the actual uploaded image, text, or PDF pages alongside prompt-analysis instructions."""
    if processed_payload is None:
        raise PromptOptimizationError("No uploaded or selected input is loaded for analysis.")

    if input_type == "image":
        if not isinstance(processed_payload, ProcessedImage):
            raise PromptOptimizationError("Expected a ProcessedImage payload for image input.")
        ocr_note = (
            processed_payload.ocr_result.text[:2500]
            if processed_payload.ocr_result and processed_payload.ocr_result.text
            else (
                processed_payload.ocr_result.warning
                if processed_payload.ocr_result and processed_payload.ocr_result.warning
                else "No local OCR text available."
            )
        )
        context_block = (
            f"{instruction_text}\n\n"
            f"ACTUAL INPUT METADATA (IMAGE):\n"
            f"{processed_payload.diagnostics_summary}\n"
            f"Optional Local OCR Excerpt:\n{ocr_note}"
        )
        return [
            context_block,
            types.Part.from_bytes(data=processed_payload.image_bytes, mime_type=processed_payload.mime_type),
        ]

    if input_type == "text":
        if not isinstance(processed_payload, ProcessedText):
            raise PromptOptimizationError("Expected a ProcessedText payload for text input.")
        text_excerpt = processed_payload.numbered_text[:18000]
        context_block = (
            f"{instruction_text}\n\n"
            f"ACTUAL INPUT METADATA (TEXT):\n"
            f"{processed_payload.diagnostics_summary}\n\n"
            f"ACTUAL TEXT CONTENT:\n{text_excerpt}"
        )
        return [context_block]

    if input_type == "document":
        if not isinstance(processed_payload, ProcessedDocument):
            raise PromptOptimizationError("Expected a ProcessedDocument payload for PDF input.")
        doc_excerpt = processed_payload.combined_marked_text[:18000]
        context_block = (
            f"{instruction_text}\n\n"
            f"ACTUAL INPUT METADATA (PDF DOCUMENT):\n"
            f"{processed_payload.diagnostics_summary}\n"
            f"Optional OCR Excerpt:\n{processed_payload.ocr_excerpt}\n\n"
            f"EXTRACTED PDF CONTENT BY PAGE:\n{doc_excerpt}"
        )
        parts: List[Any] = [context_block]
        # Attach up to 4 rendered page images so scanned/visual PDFs are audited from real pixels.
        for page_num, png_bytes in processed_payload.rendered_page_images[:4]:
            parts.append(f"Rendered PDF Page {page_num} visual preview:")
            parts.append(types.Part.from_bytes(data=png_bytes, mime_type="image/png"))
        return parts

    raise PromptOptimizationError(f"Unsupported input_type '{input_type}'.")


def analyze_input_and_prompt(
    *,
    input_type: InputType,
    processed_payload: Any,
    current_prompt: str,
    model_name: Optional[str] = None,
    api_key: Optional[str] = None,
    client_factory: Optional[Callable[[str, int], Any]] = None,
) -> InputPromptAudit:
    """Use Gemini to audit the actual uploaded content and diagnose weaknesses in the current prompt."""
    if not current_prompt or not current_prompt.strip():
        raise PromptOptimizationError("Current prompt is empty. Enter or load a prompt before analysing.")

    instruction = f"""You are a senior Multimodal Prompt Engineering Auditor.
Inspect the ACTUAL uploaded {input_type} input provided below alongside the user's CURRENT PROMPT.

CURRENT PROMPT TO AUDIT:
\"\"\"
{current_prompt.strip()}
\"\"\"

Perform a concrete, input-specific diagnostic audit:
1. Identify the exact input type, subject, purpose, and notable elements observed in the uploaded content (e.g., specific fields, tables, dates, blur/smudge, contradictions, or scanned pages).
2. Identify what the current prompt already handles well for THIS input.
3. Identify concrete weaknesses, missing context, unclear instructions, missing extraction requirements (grounded in actual items seen in the input), output formatting gaps, and accuracy/anti-hallucination improvements.
4. Recommend the most suitable prompting techniques from: Zero-Shot Prompting, Few-Shot Prompting, Contextual Prompting, Role-Based Prompting, Structured Output Prompting, Constraint-Based Prompting, Step-by-Step Task Decomposition, Evidence-Grounded Prompting.

CRITICAL RULES:
- Ground every critique and recommendation directly in the ACTUAL uploaded content and CURRENT PROMPT.
- Never produce generic textbook filler unrelated to the input.
- Return valid JSON matching the InputPromptAudit schema."""

    contents = build_multimodal_prompt_contents(input_type, processed_payload, instruction)
    return _run_structured_gemini_call(
        contents=contents,
        response_schema=InputPromptAudit,
        model_name=model_name,
        api_key=api_key,
        client_factory=client_factory,
        temperature=0.15,
    )


def _normalize_suggestion_groups(
    groups: List[TechniqueSuggestionGroup],
    expected_techniques: List[str],
    prefix: str,
) -> List[TechniqueSuggestionGroup]:
    """Ensure deterministic unique IDs and exact technique ordering."""
    by_lower: Dict[str, TechniqueSuggestionGroup] = {
        g.technique.strip().lower(): g for g in groups if g.technique.strip()
    }
    normalized: List[TechniqueSuggestionGroup] = []

    for t_idx, tech_name in enumerate(expected_techniques, start=1):
        match = by_lower.get(tech_name.lower())
        if not match:
            # Fallback fuzzy match if model slightly altered casing/punctuation
            for key, grp in by_lower.items():
                if tech_name.split()[0].lower() in key:
                    match = grp
                    break

        items: List[PromptSuggestionItem] = []
        raw_items = match.suggestions if match else []
        for s_idx, item in enumerate(raw_items[:4], start=1):
            items.append(
                PromptSuggestionItem(
                    suggestion_id=f"{prefix}_t{t_idx}_s{s_idx}",
                    technique=tech_name,
                    title=item.title.strip() or f"{tech_name} Improvement {s_idx}",
                    prompt_modification=item.prompt_modification.strip(),
                    why_useful=item.why_useful.strip(),
                    example_instruction=item.example_instruction.strip(),
                )
            )
        if len(items) < 4:
            raise OutputValidationError(
                f"Gemini returned {len(items)} suggestion(s) for '{tech_name}' instead of the required 4. Please retry."
            )
        normalized.append(TechniqueSuggestionGroup(technique=tech_name, suggestions=items))

    return normalized


def _generate_suggestions_batch(
    *,
    input_type: InputType,
    processed_payload: Any,
    current_prompt: str,
    technique_specs: List[tuple[str, str]],
    audit_summary: Optional[InputPromptAudit],
    prefix: str,
    model_name: Optional[str] = None,
    api_key: Optional[str] = None,
    client_factory: Optional[Callable[[str, int], Any]] = None,
) -> List[TechniqueSuggestionGroup]:
    audit_context = (
        f"Prior Input & Prompt Audit:\n"
        f"- Subject & Purpose: {audit_summary.subject_and_purpose}\n"
        f"- Weaknesses: {'; '.join(audit_summary.prompt_weaknesses)}\n"
        f"- Missing Extraction Targets: {'; '.join(audit_summary.missing_extraction_requirements)}\n"
        f"- Formatting Gaps: {'; '.join(audit_summary.output_formatting_issues)}\n"
        if audit_summary
        else ""
    )

    tech_list_str = "\n".join(
        f"- {name}: {guidance}" for name, guidance in technique_specs
    )
    expected_names = [name for name, _ in technique_specs]

    instruction = f"""You are a senior Multimodal Prompt Engineering Specialist.
Generate EXACTLY 4 distinct, concrete, actionable prompt improvement suggestions for EACH prompting technique listed below, tailored specifically to the ACTUAL uploaded {input_type} input and the user's CURRENT PROMPT.

CURRENT PROMPT:
\"\"\"
{current_prompt.strip()}
\"\"\"

{audit_context}
REQUESTED PROMPTING TECHNIQUES (produce a `TechniqueSuggestionGroup` for EACH exact technique name below, with 4 distinct suggestions per group):
{tech_list_str}

REQUIREMENTS FOR EVERY SINGLE SUGGESTION:
1. `technique`: Must match one of the exact technique names requested above.
2. `title`: Concise, specific improvement title referencing this input's content or task.
3. `prompt_modification`: Actionable instruction to add or refine in the prompt.
4. `why_useful`: Specific reason grounded in the actual uploaded input and current prompt gaps.
5. `example_instruction`: Concrete ready-to-paste prompt clause showing how it updates the prompt.

CRITICAL RULES:
- Every group MUST contain EXACTLY 4 distinct suggestions (not 3, not 5).
- Make every suggestion directly relevant to the uploaded content (mention real sections, visual issues, text paragraphs, tables, entities, or format needs present in the input).
- Do NOT repeat identical suggestions across categories.
- Return valid JSON matching `SuggestionsBatchPayload`."""

    contents = build_multimodal_prompt_contents(input_type, processed_payload, instruction)
    batch = _run_structured_gemini_call(
        contents=contents,
        response_schema=SuggestionsBatchPayload,
        model_name=model_name,
        api_key=api_key,
        client_factory=client_factory,
        temperature=0.25,
    )
    return _normalize_suggestion_groups(batch.groups, expected_names, prefix=prefix)


def generate_manual_suggestions(
    *,
    input_type: InputType,
    processed_payload: Any,
    current_prompt: str,
    selected_technique_ids: List[str],
    custom_technique_text: str = "",
    audit_summary: Optional[InputPromptAudit] = None,
    model_name: Optional[str] = None,
    api_key: Optional[str] = None,
    client_factory: Optional[Callable[[str, int], Any]] = None,
) -> List[TechniqueSuggestionGroup]:
    """Generate 4 input-grounded suggestions for each user-selected prompting technique."""
    if not current_prompt or not current_prompt.strip():
        raise PromptOptimizationError("Current prompt cannot be empty.")
    if not selected_technique_ids:
        raise PromptOptimizationError("Select at least one prompting technique first.")

    specs: List[tuple[str, str]] = []
    for tid in selected_technique_ids:
        if tid == "custom_technique":
            cleaned_custom = custom_technique_text.strip()
            if not cleaned_custom:
                raise PromptOptimizationError(
                    "Enter a description for your Custom Prompting Technique before generating suggestions."
                )
            specs.append(
                (
                    f"Custom Technique: {cleaned_custom[:80]}",
                    f"Apply the user's custom prompting technique described as: {cleaned_custom}",
                )
            )
        elif tid in PROMPT_TECHNIQUES_BY_ID:
            info = PROMPT_TECHNIQUES_BY_ID[tid]
            specs.append((info["name"], f"{info['short_explanation']} Purpose: {info['purpose']}"))

    if not specs:
        raise PromptOptimizationError("No valid prompting techniques were selected.")

    # Process in chunks of up to 4 techniques per API request so every group reliably emits 4 complete items.
    all_groups: List[TechniqueSuggestionGroup] = []
    for chunk_idx in range(0, len(specs), 4):
        chunk = specs[chunk_idx : chunk_idx + 4]
        chunk_groups = _generate_suggestions_batch(
            input_type=input_type,
            processed_payload=processed_payload,
            current_prompt=current_prompt,
            technique_specs=chunk,
            audit_summary=audit_summary,
            prefix=f"man_b{chunk_idx // 4 + 1}",
            model_name=model_name,
            api_key=api_key,
            client_factory=client_factory,
        )
        all_groups.extend(chunk_groups)
    return all_groups


def generate_quick_mode_suggestions(
    *,
    input_type: InputType,
    processed_payload: Any,
    current_prompt: str,
    audit_summary: Optional[InputPromptAudit] = None,
    model_name: Optional[str] = None,
    api_key: Optional[str] = None,
    client_factory: Optional[Callable[[str, int], Any]] = None,
) -> List[TechniqueSuggestionGroup]:
    """Generate 28 total suggestions: 4 each across the 7 required Quick Mode techniques."""
    if not current_prompt or not current_prompt.strip():
        raise PromptOptimizationError("Current prompt cannot be empty.")

    quick_specs: List[tuple[str, str]] = []
    for tech_name in QUICK_MODE_TECHNIQUES:
        matched = next((t for t in PROMPT_TECHNIQUES if t["name"] == tech_name), None)
        guidance = (
            f"{matched['short_explanation']} Purpose: {matched['purpose']}"
            if matched
            else tech_name
        )
        quick_specs.append((tech_name, guidance))

    # Split 7 techniques into 2 clean batches (4 + 3 = 16 + 12 = 28 suggestions) to prevent output truncation.
    batch1 = _generate_suggestions_batch(
        input_type=input_type,
        processed_payload=processed_payload,
        current_prompt=current_prompt,
        technique_specs=quick_specs[:4],
        audit_summary=audit_summary,
        prefix="quick_b1",
        model_name=model_name,
        api_key=api_key,
        client_factory=client_factory,
    )
    batch2 = _generate_suggestions_batch(
        input_type=input_type,
        processed_payload=processed_payload,
        current_prompt=current_prompt,
        technique_specs=quick_specs[4:],
        audit_summary=audit_summary,
        prefix="quick_b2",
        model_name=model_name,
        api_key=api_key,
        client_factory=client_factory,
    )
    return batch1 + batch2


def merge_prompt_improvements(
    *,
    original_prompt: str,
    selected_suggestions: List[PromptSuggestionItem],
    custom_instructions: str = "",
    input_type: InputType = "text",
    model_name: Optional[str] = None,
    api_key: Optional[str] = None,
    client_factory: Optional[Callable[[str, int], Any]] = None,
) -> MergedPromptPayload:
    """Intelligently synthesize selected suggestions and custom instructions into a cohesive prompt."""
    if not original_prompt or not original_prompt.strip():
        raise PromptOptimizationError("Original prompt cannot be empty.")
    if not selected_suggestions and not custom_instructions.strip():
        raise PromptOptimizationError(
            "Select at least one suggestion or enter custom prompt instructions to apply."
        )

    suggestions_text = "\n".join(
        f"- [{s.technique}] {s.title}: {s.prompt_modification} (Example: {s.example_instruction})"
        for s in selected_suggestions
    ) or "None selected."

    custom_block = custom_instructions.strip() or "None provided."

    merge_prompt = f"""You are a senior Prompt Engineer synthesizing prompt refinements for a {input_type} analysis task.

ORIGINAL PROMPT:
\"\"\"
{original_prompt.strip()}
\"\"\"

SELECTED SUGGESTIONS TO INTEGRATE:
{suggestions_text}

USER CUSTOM INSTRUCTIONS / CONSTRAINTS / EXAMPLES:
\"\"\"
{custom_block}
\"\"\"

Task:
Produce a single clean, cohesive, non-redundant `improved_prompt` that integrates the selected suggestions and custom instructions intelligently into the original prompt.
Rules:
1. Preserve every important core goal and requirement of the ORIGINAL PROMPT unless directly refined by a selected improvement.
2. Do NOT blindly append duplicate or contradictory clauses; harmonize overlapping rules cleanly into well-structured sections (Role & Context, Task Decomposition, Extraction Requirements, Constraints, Uncertainty Handling, Output Format).
3. Document which techniques were applied, which instructions were added, which were modified/deduplicated, and any output format changes.
4. Return valid JSON matching `MergedPromptPayload`."""

    return _run_structured_gemini_call(
        contents=merge_prompt,
        response_schema=MergedPromptPayload,
        model_name=model_name,
        api_key=api_key,
        client_factory=client_factory,
        temperature=0.15,
    )


def run_prompt_against_input(
    *,
    input_type: InputType,
    processed_payload: Any,
    prompt_text: str,
    prompt_version_tag: str,
    prompt_label: str,
    model_name: Optional[str] = None,
    api_key: Optional[str] = None,
    client_factory: Optional[Callable[[str, int], Any]] = None,
) -> AnalysisResult:
    """Execute any arbitrary/improved/custom prompt against the actual uploaded input and validate JSON."""
    if not prompt_text or not prompt_text.strip():
        raise PromptOptimizationError("Prompt text cannot be empty before running.")

    enforced_prompt = (
        f"{prompt_text.strip()}\n\n"
        "[MultiSense Output Contract]\n"
        "Return ONLY valid JSON matching the structured Analysis schema. "
        "Keep `verification_status` as `unverified` and never invent missing values."
    )

    started = time.perf_counter()
    contents = build_multimodal_prompt_contents(input_type, processed_payload, enforced_prompt)
    payload = _run_structured_gemini_call(
        contents=contents,
        response_schema=GeminiAnalysisPayload,
        model_name=model_name,
        api_key=api_key,
        client_factory=client_factory,
        temperature=0.1,
    )
    elapsed_ms = int((time.perf_counter() - started) * 1000)

    # Re-run strict payload normalization ensuring verification_status starts unverified
    payload = parse_and_validate_payload(payload.model_dump_json())

    settings = get_settings()
    used_model = (model_name or settings.gemini_model).strip() or settings.gemini_model
    file_name = getattr(processed_payload, "file_name", "prompt_lab_input")
    ocr_used = False
    extraction_status = "complete"
    warnings: List[str] = []

    if isinstance(processed_payload, ProcessedImage):
        ocr_used = bool(
            processed_payload.ocr_result
            and processed_payload.ocr_result.available
            and processed_payload.ocr_result.text
        )
        warnings = list(processed_payload.quality_issues)
        if processed_payload.quality_issues:
            extraction_status = "quality_warnings_flagged"
        preview = f"Image {processed_payload.width}x{processed_payload.height}px"
    elif isinstance(processed_payload, ProcessedText):
        preview = processed_payload.raw_text[:800]
    elif isinstance(processed_payload, ProcessedDocument):
        ocr_used = processed_payload.ocr_used
        extraction_status = processed_payload.extraction_status
        warnings = list(processed_payload.extraction_warnings)
        preview = processed_payload.combined_marked_text[:800]
    else:
        preview = ""

    return build_analysis_result(
        payload,
        file_name=file_name,
        input_type=input_type,
        prompt_version=prompt_version_tag,
        prompt_label=prompt_label,
        model_used=used_model,
        analysis_mode="Prompt Engineering Lab Execution",
        user_instructions=f"Executed {prompt_label}",
        processing_time_ms=elapsed_ms,
        ocr_used=ocr_used,
        extraction_status=extraction_status,
        source_metadata=getattr(processed_payload, "metadata_dict", {}),
        input_preview=preview,
        system_warnings=warnings,
    )


def compute_prompt_diff_summary(
    original_prompt: str,
    candidate_prompt: str,
) -> Dict[str, Any]:
    """Compute transparent line-level additions, removals, and length deltas between two prompts."""
    orig_lines = [ln.strip() for ln in original_prompt.splitlines() if ln.strip()]
    cand_lines = [ln.strip() for ln in candidate_prompt.splitlines() if ln.strip()]

    matcher = difflib.SequenceMatcher(None, orig_lines, cand_lines)
    added: List[str] = []
    removed: List[str] = []
    for tag, i1, i2, j1, j2 in matcher.get_opcodes():
        if tag in ("insert", "replace"):
            added.extend(cand_lines[j1:j2])
        if tag in ("delete", "replace"):
            removed.extend(orig_lines[i1:i2])

    return {
        "original_chars": len(original_prompt),
        "candidate_chars": len(candidate_prompt),
        "char_delta": len(candidate_prompt) - len(original_prompt),
        "original_words": len(original_prompt.split()),
        "candidate_words": len(candidate_prompt.split()),
        "added_lines": added,
        "removed_or_modified_lines": removed,
    }


def compare_execution_outputs(
    runs: Dict[str, AnalysisResult],
) -> Dict[str, Any]:
    """Compare executed AnalysisResult objects objectively without claiming unverified accuracy."""
    comparison_rows: List[Dict[str, Any]] = []
    field_sets: Dict[str, set[str]] = {}

    for label, res in runs.items():
        fields = {item.field.strip().lower() for item in res.key_information}
        field_sets[label] = fields
        refs_count = sum(
            1
            for item in res.key_information
            if item.source_reference and item.source_reference.lower() != "unspecified"
        )
        comparison_rows.append(
            {
                "Prompt Version": label,
                "Latency (ms)": res.processing_time_ms,
                "Summary Words": len(res.summary.split()),
                "Key Info Items": len(res.key_information),
                "Items With Source Ref": refs_count,
                "Explicit Facts": len(res.explicit_facts),
                "AI Interpretations": len(res.ai_interpretations),
                "Missing Info Flags": len(res.missing_information),
                "Uncertainties": len(res.uncertainties),
                "Inconsistencies": len(res.potential_inconsistencies),
                "Qual. Confidence": res.overall_confidence,
            }
        )

    labels = list(runs.keys())
    extraction_diffs: List[str] = []
    if len(labels) >= 2:
        base_label = labels[0]
        base_fields = field_sets[base_label]
        for other_label in labels[1:]:
            added_fields = sorted(field_sets[other_label] - base_fields)
            dropped_fields = sorted(base_fields - field_sets[other_label])
            extraction_diffs.append(
                f"{other_label} vs {base_label}: "
                f"+{len(added_fields)} new field(s) ({', '.join(added_fields[:5]) or 'none'}), "
                f"-{len(dropped_fields)} omitted ({', '.join(dropped_fields[:5]) or 'none'})."
            )

    return {
        "metrics_table": comparison_rows,
        "extraction_diffs": extraction_diffs,
        "accuracy_notice": (
            "Objective structural comparison only. Do NOT conclude a prompt is more accurate until a human "
            "reviewer verifies extracted claims against the original source in Validation & Testing."
        ),
    }
