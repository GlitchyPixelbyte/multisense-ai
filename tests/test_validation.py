"""Tests for JSON recovery, Pydantic schema validation, SQLite history, and manual validation."""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from modules.history_manager import HistoryManager
from modules.output_validator import (
    OutputValidationError,
    build_analysis_result,
    compute_manual_validation_metrics,
    parse_and_validate_payload,
)
from modules.prompt_manager import build_prompt, get_prompt_comparison_matrix
from modules.schemas import GeminiAnalysisPayload, ValidationRecord
from modules.validation import build_test_results_table, load_test_cases


def test_json_recovery_from_fences_and_trailing_commas() -> None:
    raw = """Here is the extracted data:
```json
{
  "document_type": "memo",
  "summary": "Status update for campus pilot.",
  "key_information": [
    {
      "field": "Budget",
      "value": "INR 12,000",
      "source_reference": "Paragraph 2",
      "confidence": "HIGH",
      "verification_status": "correct",
    },
  ],
  "entities": ["Aarav Sharma", "Aarav Sharma"],
  "overall_confidence": "high",
}
```
Hope this helps!"""
    payload = parse_and_validate_payload(raw)
    assert isinstance(payload, GeminiAnalysisPayload)
    assert payload.document_type == "memo"
    assert payload.entities == ["Aarav Sharma"]
    # AI response must NEVER self-mark verification_status as human-verified!
    assert payload.key_information[0].verification_status == "unverified"
    assert payload.key_information[0].confidence == "high"


def test_malformed_or_empty_ai_response_raises_without_fabricating() -> None:
    with pytest.raises(OutputValidationError):
        parse_and_validate_payload("")

    with pytest.raises(OutputValidationError):
        parse_and_validate_payload("{not valid json at all")

    with pytest.raises(OutputValidationError):
        parse_and_validate_payload('{"summary": "", "key_information": []}')


def test_manual_validation_requires_human_verdicts() -> None:
    status, acc, reviewed, correct = compute_manual_validation_metrics({0: "unverified", 1: "unverified"})
    assert status == "pending_review"
    assert acc is None
    assert reviewed == 0
    assert correct == 0

    status2, acc2, reviewed2, correct2 = compute_manual_validation_metrics(
        {0: "correct", 1: "correct", 2: "incorrect", 3: "uncertain"}
    )
    assert status2 == "partially_accurate"
    assert acc2 == 50.0
    assert reviewed2 == 4
    assert correct2 == 2


def test_sqlite_history_and_validation_persistence(tmp_path: Path) -> None:
    db_file = tmp_path / "test_history.db"
    hm = HistoryManager(db_path=db_file)

    payload = parse_and_validate_payload(
        json.dumps(
            {
                "document_type": "receipt",
                "summary": "Cafe purchase INR 441.00.",
                "key_information": [
                    {
                        "field": "Total",
                        "value": "441.00",
                        "source_reference": "Bottom line",
                        "confidence": "medium",
                    }
                ],
                "entities": ["GreenLeaf Cafe"],
                "dates": ["09/12/2026"],
                "numbers": ["441.00"],
                "overall_confidence": "medium",
            }
        )
    )
    result = build_analysis_result(
        payload,
        file_name="receipt.jpg",
        input_type="image",
        prompt_version="v3_advanced",
        prompt_label="Version 3 – Advanced",
        model_used="gemini-3.8-flash",
        analysis_mode="Receipt",
        user_instructions="Check total",
        processing_time_ms=420,
    )
    hm.save_analysis(result)

    stats = hm.get_dashboard_stats()
    assert stats["total_analyses"] == 1
    assert stats["images_processed"] == 1
    assert stats["documents_processed"] == 0

    val_rec = ValidationRecord(
        analysis_id=result.analysis_id,
        test_case_id="TEST-02",
        file_name=result.file_name,
        input_type="image",
        item_verdicts={0: "correct"},
        correctly_extracted=["Total: 441.00"],
        reviewer_notes="Verified visually.",
    )
    hm.save_validation(val_rec)

    loaded = hm.get_analysis(result.analysis_id)
    assert loaded is not None
    assert loaded.key_information[0].verification_status == "correct"

    table = build_test_results_table(hm)
    test2_row = [r for r in table if r["Test ID"] == "TEST-02"][0]
    assert "100.0%" in test2_row["Validation Status"]

    assert hm.delete_analysis(result.analysis_id) is True
    assert hm.get_dashboard_stats()["total_analyses"] == 0


def test_prompt_templates_and_five_sample_cases() -> None:
    for modality in ("image", "text", "document"):
        for ver in ("v1_basic", "v2_improved", "v3_advanced"):
            rendered = build_prompt(
                modality,  # type: ignore[arg-type]
                ver,
                user_context="Preserve {braces} safely",
                diagnostics_summary="diag ok",
            )
            assert "Preserve {braces} safely" in rendered
            assert len(rendered) > 100

    matrix = get_prompt_comparison_matrix("image")
    assert len(matrix) == 3

    cases = load_test_cases()
    assert len(cases) == 5
    assert all(case["source_exists"] for case in cases)
