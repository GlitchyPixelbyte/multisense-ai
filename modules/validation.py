"""Test case management and manual human-in-the-loop validation engine."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any, Dict, List, Optional

from config.settings import get_settings
from modules.gemini_client import process_input
from modules.history_manager import HistoryManager
from modules.schemas import AnalysisResult, InputType, ValidationRecord


def load_test_cases() -> List[Dict[str, Any]]:
    """Load the five Case Study 9 test definitions and expected datasets from disk."""
    settings = get_settings()
    expected_dir = settings.sample_inputs_dir / "expected"
    if not expected_dir.exists():
        return []

    cases: List[Dict[str, Any]] = []
    for json_path in sorted(expected_dir.glob("test*_expected.json")):
        data = json.loads(json_path.read_text(encoding="utf-8"))
        rel_source = str(data.get("source_file", ""))
        abs_source = settings.base_dir / rel_source
        data["source_path"] = str(abs_source)
        data["source_exists"] = abs_source.exists()
        cases.append(data)
    return cases


def get_test_case_by_id(test_id: str) -> Optional[Dict[str, Any]]:
    """Look up a single test case definition by its `TEST-XX` ID."""
    for case in load_test_cases():
        if case.get("test_id") == test_id:
            return case
    return None


def run_test_case(
    test_id: str,
    *,
    prompt_version: str = "v3_advanced",
    model_name: Optional[str] = None,
    api_key: Optional[str] = None,
    history_manager: Optional[HistoryManager] = None,
) -> AnalysisResult:
    """Execute real Gemini analysis on one of the five Case Study sample inputs."""
    case = get_test_case_by_id(test_id)
    if not case:
        raise ValueError(f"Unknown test case ID: {test_id}")

    source_path = Path(case["source_path"])
    if not source_path.exists():
        raise FileNotFoundError(f"Sample source file missing: {source_path}")

    input_type: InputType = case["input_type"]
    result = process_input(
        input_type=input_type,
        payload=source_path,
        prompt_version=prompt_version,
        analysis_mode=f"Case Study Validation ({test_id})",
        user_context=f"Academic evaluation run for {test_id}: {case.get('title', '')}",
        model_name=model_name,
        api_key=api_key,
    )

    hm = history_manager or HistoryManager()
    hm.save_analysis(result)

    # Create an initial unverified validation link (NEVER auto-marked as accurate).
    existing_val = hm.get_validation_for_analysis(result.analysis_id)
    if not existing_val:
        record = ValidationRecord(
            analysis_id=result.analysis_id,
            test_case_id=test_id,
            file_name=result.file_name,
            input_type=result.input_type,
            expected_summary=str(case.get("expected_summary", "")),
            expected_facts=list(case.get("expected_facts", [])),
            validation_status="pending_review",
            manual_accuracy_pct=None,
            reviewer_notes="Executed via Validation Centre; awaiting manual human comparison.",
        )
        hm.save_validation(record)

    return result


def build_test_results_table(history_manager: Optional[HistoryManager] = None) -> List[Dict[str, str]]:
    """Build the Case Study 9 validation summary table from actual records."""
    hm = history_manager or HistoryManager()
    cases = load_test_cases()
    validations = hm.list_validations()
    analyses = {a.analysis_id: a for a in hm.list_analyses(limit=500)}

    latest_by_test: Dict[str, ValidationRecord] = {}
    for val in validations:
        if val.test_case_id and val.test_case_id not in latest_by_test:
            latest_by_test[val.test_case_id] = val

    rows: List[Dict[str, str]] = []
    for case in cases:
        tid = str(case.get("test_id", ""))
        expected_facts = case.get("expected_facts", [])
        expected_preview = "; ".join(expected_facts[:3])
        if len(expected_facts) > 3:
            expected_preview += f" (+{len(expected_facts) - 3} more)"

        val = latest_by_test.get(tid)
        if not val:
            rows.append(
                {
                    "Test ID": tid,
                    "Input Type": str(case.get("input_type", "")),
                    "Expected Information": expected_preview,
                    "AI Extracted Information": "Not executed yet",
                    "Errors": "-",
                    "Validation Status": "Not Run (Pending Execution)",
                }
            )
            continue

        analysis = analyses.get(val.analysis_id)
        if analysis:
            extracted_preview = f"{analysis.summary[:120]}... ({len(analysis.key_information)} items)"
        else:
            extracted_preview = "Analysis record deleted"

        error_parts = []
        if val.missing_details:
            error_parts.append(f"Missing: {len(val.missing_details)}")
        if val.incorrect_interpretations:
            error_parts.append(f"Incorrect: {len(val.incorrect_interpretations)}")
        if val.unsupported_conclusions:
            error_parts.append(f"Unsupported: {len(val.unsupported_conclusions)}")
        errors_summary = ", ".join(error_parts) if error_parts else "None logged yet"

        if val.manual_accuracy_pct is not None:
            status_label = f"{val.validation_status} (Manual: {val.manual_accuracy_pct:.1f}%)"
        else:
            status_label = "pending_review (Manual check required)"

        rows.append(
            {
                "Test ID": tid,
                "Input Type": str(case.get("input_type", "")),
                "Expected Information": expected_preview,
                "AI Extracted Information": extracted_preview,
                "Errors": errors_summary,
                "Validation Status": status_label,
            }
        )

    return rows
