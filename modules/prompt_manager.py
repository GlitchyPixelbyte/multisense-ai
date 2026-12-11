"""Prompt management and theoretical comparison catalog for MultiSense AI."""

from __future__ import annotations

from typing import Dict, List

from modules.schemas import InputType
from prompts.document_prompts import DOCUMENT_PROMPTS
from prompts.image_prompts import IMAGE_PROMPTS
from prompts.text_prompts import TEXT_PROMPTS

PROMPT_REGISTRY: Dict[InputType, Dict[str, Dict[str, str]]] = {
    "image": IMAGE_PROMPTS,
    "text": TEXT_PROMPTS,
    "document": DOCUMENT_PROMPTS,
}

PROMPT_VERSION_ORDER: List[str] = ["v1_basic", "v2_improved", "v3_advanced"]


def get_prompt_versions(input_type: InputType) -> Dict[str, Dict[str, str]]:
    """Return all prompt definitions for a given modality."""
    if input_type not in PROMPT_REGISTRY:
        raise ValueError(f"Unsupported input type for prompts: {input_type}")
    return PROMPT_REGISTRY[input_type]


def get_prompt_spec(input_type: InputType, version: str) -> Dict[str, str]:
    """Return metadata and raw template for a specific modality and version."""
    versions = get_prompt_versions(input_type)
    if version not in versions:
        raise ValueError(f"Unknown prompt version '{version}' for modality '{input_type}'.")
    return versions[version]


def build_prompt(
    input_type: InputType,
    version: str = "v3_advanced",
    user_context: str = "",
    analysis_mode: str = "standard",
    diagnostics_summary: str = "",
    ocr_excerpt: str = "",
) -> str:
    """Render a reusable prompt safely without brittle str.format interpolation."""
    spec = get_prompt_spec(input_type, version)
    template = spec["template"]

    replacements = {
        "{user_context}": user_context.strip() if user_context and user_context.strip() else "None provided.",
        "{analysis_mode}": analysis_mode.strip() if analysis_mode and analysis_mode.strip() else "standard",
        "{diagnostics_summary}": (
            diagnostics_summary.strip() if diagnostics_summary and diagnostics_summary.strip() else "None."
        ),
        "{ocr_excerpt}": (
            ocr_excerpt.strip() if ocr_excerpt and ocr_excerpt.strip() else "Local OCR unavailable or no text extracted."
        ),
    }

    rendered = template
    for placeholder, value in replacements.items():
        rendered = rendered.replace(placeholder, value)

    # Append optional user instructions even for Version 1 so user guidance is never silently dropped.
    if version == "v1_basic" and user_context and user_context.strip():
        rendered = f"{rendered}\n\nAdditional User Context:\n{user_context.strip()}"

    return rendered


def get_prompt_comparison_matrix(input_type: InputType = "image") -> List[Dict[str, str]]:
    """Return theoretical prompt design comparisons (clearly distinct from executed runs)."""
    versions = get_prompt_versions(input_type)
    rows: List[Dict[str, str]] = []
    use_case_map = {
        "v1_basic": "Quick exploratory description when strict provenance is not critical.",
        "v2_improved": "Standard operational extraction with context and baseline guardrails.",
        "v3_advanced": "Academic/audit workflows requiring provenance, contradiction checks, and null-safety.",
    }
    grounding_map = {
        "v1_basic": "Optional — may omit page/region citations.",
        "v2_improved": "Required — requests page, paragraph, or visual region references.",
        "v3_advanced": "Strict — enforces verifiable provenance plus explicit fact vs. inference split.",
    }
    for ver in PROMPT_VERSION_ORDER:
        spec = versions[ver]
        rows.append(
            {
                "Prompt Version": spec["label"],
                "Specificity": spec["specificity"],
                "Output Consistency": spec["output_consistency"],
                "Hallucination Control": spec["hallucination_control"],
                "Source Grounding": grounding_map[ver],
                "Recommended Use Case": use_case_map[ver],
            }
        )
    return rows
