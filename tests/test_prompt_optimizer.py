"""Tests for the Gemini-powered Prompt Optimization Engine (Manual, Quick 28, Merge, Diff, Execute)."""

from __future__ import annotations

import json
from pathlib import Path
from types import SimpleNamespace

import pytest

from modules.document_processor import process_pdf_file
from modules.image_processor import process_image_file
from modules.prompt_optimizer import (
    PROMPT_TECHNIQUES,
    QUICK_MODE_TECHNIQUES,
    PromptOptimizationError,
    analyze_input_and_prompt,
    compare_execution_outputs,
    compute_prompt_diff_summary,
    generate_manual_suggestions,
    generate_quick_mode_suggestions,
    merge_prompt_improvements,
    run_prompt_against_input,
)
from modules.schemas import (
    InputPromptAudit,
    MergedPromptPayload,
    PromptSuggestionItem,
    SuggestionsBatchPayload,
    TechniqueSuggestionGroup,
)
from modules.text_processor import process_text_file


def _mock_audit_json() -> str:
    return InputPromptAudit(
        detected_input_type="blurry thermal receipt jpg",
        subject_and_purpose="Cafe receipt GL-2026-0842 totaling INR 441.00 with blurred SKU line.",
        content_highlights=["Merchant GreenLeaf Campus Cafe", "Subtotal 420.00 + GST 21.00 = 441.00", "Smudged SKU code"],
        current_prompt_strengths=["Requests summary and visible text."],
        prompt_weaknesses=["No arithmetic check instruction", "No explicit null-handling for smudged SKU"],
        missing_context=["Receipt capture blur & thermal paper noise"],
        unclear_instructions=["Does not specify visual region references"],
        missing_extraction_requirements=["GSTIN", "Payment UPI reference"],
        output_formatting_issues=["Needs atomic key_information entries"],
        accuracy_improvement_opportunities=["Flag smudged digits as null instead of guessing"],
        recommended_techniques=["Constraint-Based Prompting", "Evidence-Grounded Prompting"],
    ).model_dump_json()


def _mock_suggestions_factory():
    def _factory(api_key: str, timeout: int):
        class FakeModels:
            def generate_content(self, *, model, contents, config):
                schema = getattr(config, "response_schema", None)
                if schema is InputPromptAudit:
                    return SimpleNamespace(text=_mock_audit_json())
                if schema is SuggestionsBatchPayload:
                    prompt_str = contents[0] if isinstance(contents, list) else str(contents)
                    groups = []
                    for tech in QUICK_MODE_TECHNIQUES + ["Step-by-Step Task Decomposition", "Custom Technique: Chain-of-Verification"]:
                        if tech in prompt_str:
                            items = [
                                PromptSuggestionItem(
                                    technique=tech,
                                    title=f"{tech} Improvement {i}",
                                    prompt_modification=f"Add {tech} rule {i} referencing uploaded content.",
                                    why_useful=f"Addresses input gap {i}.",
                                    example_instruction=f"Example {tech} clause {i}.",
                                )
                                for i in range(1, 5)
                            ]
                            groups.append(TechniqueSuggestionGroup(technique=tech, suggestions=items))
                    return SimpleNamespace(text=SuggestionsBatchPayload(groups=groups).model_dump_json())
                if schema is MergedPromptPayload:
                    return SimpleNamespace(
                        text=MergedPromptPayload(
                            improved_prompt="Improved Prompt:\n- Verify totals\n- Cite visual region or page\n- Mark smudged digits null",
                            applied_techniques=["Constraint-Based Prompting", "Evidence-Grounded Prompting"],
                            added_instructions=["Verify totals", "Mark smudged digits null"],
                            modified_or_removed_instructions=["Refined generic summary phrasing"],
                            output_format_changes=["Enforced atomic key_information with source_reference"],
                            merge_rationale="Merged without duplicates.",
                        ).model_dump_json()
                    )
                return SimpleNamespace(
                    text=json.dumps(
                        {
                            "document_type": "receipt",
                            "summary": "Receipt GL-2026-0842 totaling INR 441.00.",
                            "key_information": [
                                {
                                    "field": "Grand Total",
                                    "value": "441.00",
                                    "source_reference": "Bottom total line",
                                    "confidence": "high",
                                }
                            ],
                            "explicit_facts": ["Grand Total is 441.00"],
                            "ai_interpretations": [],
                            "entities": ["GreenLeaf Campus Cafe & Books"],
                            "dates": ["09/12/2026"],
                            "numbers": ["441.00"],
                            "keywords": ["receipt", "UPI"],
                            "observations": ["Blurry capture"],
                            "actionable_insights": ["Verify SKU manually"],
                            "potential_inconsistencies": [],
                            "missing_information": ["Legible middle SKU code"],
                            "uncertainties": ["SKU code smudged"],
                            "potential_errors": ["Blur risk"],
                            "limitations": ["Low sharpness"],
                            "overall_confidence": "medium",
                        }
                    )
                )

        return SimpleNamespace(models=FakeModels())

    return _factory


def test_techniques_catalog_complete() -> None:
    assert len(PROMPT_TECHNIQUES) == 9
    assert len(QUICK_MODE_TECHNIQUES) == 7
    assert any(t["id"] == "custom_technique" for t in PROMPT_TECHNIQUES)


def test_empty_inputs_rejected_without_fake_output() -> None:
    with pytest.raises(PromptOptimizationError):
        analyze_input_and_prompt(
            input_type="text",
            processed_payload=None,
            current_prompt="Extract facts",
            api_key="AIzaTestDummyKey1234",
        )
    memo = process_text_file(Path("sample_inputs/text/test3_project_memo.txt"))
    with pytest.raises(PromptOptimizationError):
        analyze_input_and_prompt(
            input_type="text",
            processed_payload=memo,
            current_prompt="   ",
            api_key="AIzaTestDummyKey1234",
        )


def test_audit_manual_custom_quick28_merge_and_compare_across_modalities() -> None:
    factory = _mock_suggestions_factory()
    fake_key = "AIzaTestDummyKeyForOptimizer1234"

    # 1. Image (.jpg), Text (.txt), PDF (.pdf) audits
    img_payload = process_image_file(Path("sample_inputs/images/test2_receipt_blurry.jpg"), run_ocr=False)
    txt_payload = process_text_file(Path("sample_inputs/text/test3_project_memo.txt"))
    pdf_payload = process_pdf_file(Path("sample_inputs/documents/test4_academic_schedule.pdf"))

    for itype, pload in (("image", img_payload), ("text", txt_payload), ("document", pdf_payload)):
        audit = analyze_input_and_prompt(
            input_type=itype,  # type: ignore[arg-type]
            processed_payload=pload,
            current_prompt="Extract key details cleanly.",
            api_key=fake_key,
            client_factory=factory,
        )
        assert audit.detected_input_type
        assert len(audit.prompt_weaknesses) >= 1

    # 2. Manual selection including Custom Prompting Technique
    manual_groups = generate_manual_suggestions(
        input_type="image",
        processed_payload=img_payload,
        current_prompt="Extract key details cleanly.",
        selected_technique_ids=["constraint_based", "custom_technique"],
        custom_technique_text="Chain-of-Verification",
        api_key=fake_key,
        client_factory=factory,
    )
    assert len(manual_groups) == 2
    assert all(len(g.suggestions) == 4 for g in manual_groups)

    # 3. Quick Mode produces 7 categories x 4 = 28 suggestions
    quick_groups = generate_quick_mode_suggestions(
        input_type="document",
        processed_payload=pdf_payload,
        current_prompt="Analyse PDF",
        api_key=fake_key,
        client_factory=factory,
    )
    assert len(quick_groups) == 7
    assert sum(len(g.suggestions) for g in quick_groups) == 28
    assert all(len(g.suggestions) == 4 for g in quick_groups)

    # 4. Merge partial subset of Quick Mode suggestions + diff + execute both versions
    subset = [quick_groups[0].suggestions[0], quick_groups[5].suggestions[2]]
    merged = merge_prompt_improvements(
        original_prompt="Analyse PDF",
        selected_suggestions=subset,
        custom_instructions="Flag missing approvals.",
        input_type="document",
        api_key=fake_key,
        client_factory=factory,
    )
    assert "Improved Prompt" in merged.improved_prompt

    diff = compute_prompt_diff_summary("Analyse PDF", merged.improved_prompt)
    assert diff["candidate_chars"] > diff["original_chars"]
    assert len(diff["added_lines"]) >= 1

    r_orig = run_prompt_against_input(
        input_type="image",
        processed_payload=img_payload,
        prompt_text="Extract key details cleanly.",
        prompt_version_tag="original_prompt",
        prompt_label="Original Prompt",
        api_key=fake_key,
        client_factory=factory,
    )
    r_imp = run_prompt_against_input(
        input_type="image",
        processed_payload=img_payload,
        prompt_text=merged.improved_prompt,
        prompt_version_tag="improved_prompt",
        prompt_label="Improved Prompt",
        api_key=fake_key,
        client_factory=factory,
    )
    comp = compare_execution_outputs({"Original Prompt": r_orig, "Improved Prompt": r_imp})
    assert len(comp["metrics_table"]) == 2
    assert "human reviewer" in comp["accuracy_notice"].lower()
