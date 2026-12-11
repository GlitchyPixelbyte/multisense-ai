"""Pydantic schemas defining the common structured output and validation models."""

from __future__ import annotations

from datetime import datetime, timezone
from typing import Any, Dict, List, Literal, Optional
from uuid import uuid4

from pydantic import BaseModel, ConfigDict, Field, field_validator


ConfidenceLevel = Literal["high", "medium", "low", "unknown"]
VerificationStatus = Literal["unverified", "correct", "incorrect", "uncertain"]
InputType = Literal["image", "text", "document"]
ValidationOverallStatus = Literal[
    "pending_review",
    "verified_accurate",
    "partially_accurate",
    "inaccurate",
]


def _clean_string_list(value: Any) -> List[str]:
    """Normalize nullable or scalar values into a clean list of non-empty strings."""
    if value is None:
        return []
    if isinstance(value, str):
        stripped = value.strip()
        return [stripped] if stripped else []
    if isinstance(value, list):
        items: List[str] = []
        for item in value:
            if item is None:
                continue
            text = str(item).strip()
            if text and text not in items:
                items.append(text)
        return items
    return [str(value).strip()]


class KeyInformationItem(BaseModel):
    """A single structured fact or attribute extracted from the input."""

    model_config = ConfigDict(extra="ignore")

    field: str = Field(
        default="unspecified",
        description="Category or label of the extracted piece of information.",
    )
    value: Optional[str] = Field(
        default=None,
        description="Extracted factual value, or null/unknown if unavailable in the source.",
    )
    source_reference: Optional[str] = Field(
        default="unspecified",
        description="Exact page number, paragraph number, or visual region where observed.",
    )
    confidence: ConfidenceLevel = Field(
        default="medium",
        description="Qualitative assessment (high/medium/low/unknown), NOT a statistical probability.",
    )
    verification_status: VerificationStatus = Field(
        default="unverified",
        description="Human verification state; always starts as 'unverified' until checked.",
    )

    @field_validator("field", mode="before")
    @classmethod
    def _normalize_field(cls, value: Any) -> str:
        text = str(value).strip() if value is not None else ""
        return text or "unspecified"

    @field_validator("value", mode="before")
    @classmethod
    def _normalize_value(cls, value: Any) -> Optional[str]:
        if value is None:
            return None
        text = str(value).strip()
        return text if text else None

    @field_validator("source_reference", mode="before")
    @classmethod
    def _normalize_source_ref(cls, value: Any) -> Optional[str]:
        if value is None:
            return "unspecified"
        text = str(value).strip()
        return text or "unspecified"

    @field_validator("confidence", mode="before")
    @classmethod
    def _normalize_confidence(cls, value: Any) -> str:
        text = str(value).strip().lower() if value is not None else "unknown"
        return text if text in {"high", "medium", "low", "unknown"} else "unknown"

    @field_validator("verification_status", mode="before")
    @classmethod
    def _normalize_verification(cls, value: Any) -> str:
        text = str(value).strip().lower() if value is not None else "unverified"
        return text if text in {"unverified", "correct", "incorrect", "uncertain"} else "unverified"


class GeminiAnalysisPayload(BaseModel):
    """Strict structured JSON payload requested from the Google Gemini API."""

    model_config = ConfigDict(extra="ignore")

    document_type: str = Field(
        default="unknown",
        description="Detected subtype (e.g., receipt, photograph, policy PDF, memo, scanned invoice).",
    )
    summary: str = Field(
        default="",
        description="Concise, source-grounded executive summary without fabricated details.",
    )
    key_information: List[KeyInformationItem] = Field(
        default_factory=list,
        description="Structured list of extracted facts with source references.",
    )
    explicit_facts: List[str] = Field(
        default_factory=list,
        description="Statements directly and explicitly observed in the source.",
    )
    ai_interpretations: List[str] = Field(
        default_factory=list,
        description="Inferences or interpretations derived by AI rather than explicitly written.",
    )
    entities: List[str] = Field(
        default_factory=list,
        description="Named people, organisations, products, or locations present in the source.",
    )
    dates: List[str] = Field(
        default_factory=list,
        description="Explicit dates or time expressions present in the source.",
    )
    numbers: List[str] = Field(
        default_factory=list,
        description="Important numbers, amounts, quantities, IDs, or percentages present in the source.",
    )
    keywords: List[str] = Field(
        default_factory=list,
        description="Representative topical keywords grounded in the content.",
    )
    observations: List[str] = Field(
        default_factory=list,
        description="Notable visual, structural, or contextual observations.",
    )
    actionable_insights: List[str] = Field(
        default_factory=list,
        description="Practical next steps or recommendations separated from raw facts.",
    )
    potential_inconsistencies: List[str] = Field(
        default_factory=list,
        description="Contradictions, mismatched totals/dates, or conflicting statements found.",
    )
    missing_information: List[str] = Field(
        default_factory=list,
        description="Expected or relevant details absent or omitted from the source.",
    )
    uncertainties: List[str] = Field(
        default_factory=list,
        description="Ambiguous, blurry, illegible, or partially obscured items.",
    )
    potential_errors: List[str] = Field(
        default_factory=list,
        description="Possible OCR artefacts, extraction risks, or misreading hazards.",
    )
    limitations: List[str] = Field(
        default_factory=list,
        description="Methodological or input-specific limitations affecting this analysis.",
    )
    overall_confidence: ConfidenceLevel = Field(
        default="medium",
        description="Qualitative assessment (high/medium/low/unknown), not a probability.",
    )

    @field_validator("document_type", mode="before")
    @classmethod
    def _normalize_doc_type(cls, value: Any) -> str:
        text = str(value).strip() if value is not None else ""
        return text or "unknown"

    @field_validator("summary", mode="before")
    @classmethod
    def _normalize_summary(cls, value: Any) -> str:
        return str(value).strip() if value is not None else ""

    @field_validator(
        "explicit_facts",
        "ai_interpretations",
        "entities",
        "dates",
        "numbers",
        "keywords",
        "observations",
        "actionable_insights",
        "potential_inconsistencies",
        "missing_information",
        "uncertainties",
        "potential_errors",
        "limitations",
        mode="before",
    )
    @classmethod
    def _normalize_lists(cls, value: Any) -> List[str]:
        return _clean_string_list(value)

    @field_validator("overall_confidence", mode="before")
    @classmethod
    def _normalize_overall_conf(cls, value: Any) -> str:
        text = str(value).strip().lower() if value is not None else "unknown"
        return text if text in {"high", "medium", "low", "unknown"} else "unknown"


class AnalysisResult(GeminiAnalysisPayload):
    """Standardised output stored, displayed, validated, and exported across all modalities."""

    analysis_id: str = Field(default_factory=lambda: uuid4().hex[:12])
    file_name: str = Field(default="manual_input")
    input_type: InputType
    created_at: str = Field(
        default_factory=lambda: datetime.now(timezone.utc).isoformat(timespec="seconds")
    )
    prompt_version: str = Field(default="v3_advanced")
    prompt_label: str = Field(default="Version 3 – Advanced Evidence-Grounded")
    model_used: str = Field(default="")
    analysis_mode: str = Field(default="standard")
    user_instructions: str = Field(default="")
    processing_time_ms: int = Field(default=0)
    ocr_used: bool = Field(default=False)
    extraction_status: str = Field(default="complete")
    source_metadata: Dict[str, Any] = Field(default_factory=dict)
    input_preview: str = Field(default="")
    confidence_disclaimer: str = Field(
        default=(
            "Qualitative confidence labels (high/medium/low) reflect model self-assessment, "
            "NOT calibrated statistical accuracy. Human verification is required."
        )
    )

    @property
    def source_name(self) -> str:
        return self.file_name


class ValidationRecord(BaseModel):
    """Human-verified validation audit comparing AI output against ground truth."""

    validation_id: str = Field(default_factory=lambda: uuid4().hex[:12])
    analysis_id: str
    test_case_id: Optional[str] = None
    file_name: str = ""
    input_type: InputType = "text"
    expected_summary: str = ""
    expected_facts: List[str] = Field(default_factory=list)
    item_verdicts: Dict[int, VerificationStatus] = Field(default_factory=dict)
    correctly_extracted: List[str] = Field(default_factory=list)
    missing_details: List[str] = Field(default_factory=list)
    incorrect_interpretations: List[str] = Field(default_factory=list)
    unsupported_conclusions: List[str] = Field(default_factory=list)
    reviewer_notes: str = ""
    validation_status: ValidationOverallStatus = "pending_review"
    manual_accuracy_pct: Optional[float] = None
    updated_at: str = Field(
        default_factory=lambda: datetime.now(timezone.utc).isoformat(timespec="seconds")
    )


class PromptComparisonEntry(BaseModel):
    """One prompt version's actual execution outcome for side-by-side comparison."""

    prompt_version: str
    prompt_label: str
    model_used: str
    processing_time_ms: int
    prompt_text: str
    result: AnalysisResult


class InputPromptAudit(BaseModel):
    """Gemini-generated diagnostic audit of actual uploaded input and current prompt."""

    model_config = ConfigDict(extra="ignore")

    detected_input_type: str = Field(default="")
    subject_and_purpose: str = Field(default="")
    content_highlights: List[str] = Field(default_factory=list)
    current_prompt_strengths: List[str] = Field(default_factory=list)
    prompt_weaknesses: List[str] = Field(default_factory=list)
    missing_context: List[str] = Field(default_factory=list)
    unclear_instructions: List[str] = Field(default_factory=list)
    missing_extraction_requirements: List[str] = Field(default_factory=list)
    output_formatting_issues: List[str] = Field(default_factory=list)
    accuracy_improvement_opportunities: List[str] = Field(default_factory=list)
    recommended_techniques: List[str] = Field(default_factory=list)

    @field_validator(
        "content_highlights",
        "current_prompt_strengths",
        "prompt_weaknesses",
        "missing_context",
        "unclear_instructions",
        "missing_extraction_requirements",
        "output_formatting_issues",
        "accuracy_improvement_opportunities",
        "recommended_techniques",
        mode="before",
    )
    @classmethod
    def _norm_audit_lists(cls, value: Any) -> List[str]:
        return _clean_string_list(value)


class PromptSuggestionItem(BaseModel):
    """A single actionable, input-grounded prompt engineering suggestion."""

    model_config = ConfigDict(extra="ignore")

    suggestion_id: str = Field(default_factory=lambda: uuid4().hex[:8])
    technique: str = Field(default="")
    title: str = Field(default="")
    prompt_modification: str = Field(default="")
    why_useful: str = Field(default="")
    example_instruction: str = Field(default="")


class TechniqueSuggestionGroup(BaseModel):
    """Four distinct prompt suggestions grouped under one prompting technique."""

    model_config = ConfigDict(extra="ignore")

    technique: str
    suggestions: List[PromptSuggestionItem] = Field(default_factory=list)


class SuggestionsBatchPayload(BaseModel):
    """Structured batch returned by Gemini for one or more prompting techniques."""

    model_config = ConfigDict(extra="ignore")

    groups: List[TechniqueSuggestionGroup] = Field(default_factory=list)


class MergedPromptPayload(BaseModel):
    """Result of intelligently merging selected suggestions and custom instructions."""

    model_config = ConfigDict(extra="ignore")

    improved_prompt: str = Field(default="")
    applied_techniques: List[str] = Field(default_factory=list)
    added_instructions: List[str] = Field(default_factory=list)
    modified_or_removed_instructions: List[str] = Field(default_factory=list)
    output_format_changes: List[str] = Field(default_factory=list)
    merge_rationale: str = Field(default="")

    @field_validator(
        "applied_techniques",
        "added_instructions",
        "modified_or_removed_instructions",
        "output_format_changes",
        mode="before",
    )
    @classmethod
    def _norm_merge_lists(cls, value: Any) -> List[str]:
        return _clean_string_list(value)
