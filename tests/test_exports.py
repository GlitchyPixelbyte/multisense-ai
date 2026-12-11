"""Tests for JSON, CSV, 5-sheet Excel XLSX, and ReportLab PDF exports."""

from __future__ import annotations

import io
import json

import openpyxl
import pandas as pd
import pymupdf

from modules.export_manager import (
    export_analyses_csv_bytes,
    export_analysis_json_bytes,
    export_excel_workbook_bytes,
    export_pdf_report_bytes,
)
from modules.output_validator import build_analysis_result, parse_and_validate_payload
from modules.schemas import ValidationRecord


def _sample_result():
    payload = parse_and_validate_payload(
        json.dumps(
            {
                "document_type": "academic_policy",
                "summary": "Policy document describing Case Study 9 marks and budget.",
                "key_information": [
                    {
                        "field": "Total Budget",
                        "value": "INR 20,500",
                        "source_reference": "Page 2, Table 1",
                        "confidence": "high",
                    },
                    {
                        "field": "Contingency Reserve",
                        "value": None,
                        "source_reference": "Page 2",
                        "confidence": "low",
                    },
                ],
                "explicit_facts": ["Total sanctioned budget is INR 20,500."],
                "ai_interpretations": ["Contingency funding appears to require separate Dean sign-off."],
                "entities": ["Horizon Institute of Technology", "Mr. Rajesh Verma"],
                "dates": ["01 December 2026", "21 December 2026"],
                "numbers": ["40 marks", "20,500"],
                "keywords": ["Multimodal AI", "Case Study 9"],
                "observations": ["Page 2 contains a 5-row budget allocation table."],
                "actionable_insights": ["Confirm contingency reserve approval prior to procurement."],
                "missing_information": ["Exact contingency reserve ceiling"],
                "uncertainties": ["None on digital text layer."],
                "potential_errors": [],
                "limitations": ["No external accounting ledger linked."],
                "overall_confidence": "high",
            }
        )
    )
    return build_analysis_result(
        payload,
        file_name="test4_academic_schedule.pdf",
        input_type="document",
        prompt_version="v3_advanced",
        prompt_label="Version 3 – Advanced",
        model_used="gemini-3.8-flash",
        analysis_mode="Structured Document Audit",
        user_instructions="Extract budget and milestones",
        processing_time_ms=850,
    )


def test_json_csv_excel_and_pdf_exports() -> None:
    res = _sample_result()
    val = ValidationRecord(
        analysis_id=res.analysis_id,
        test_case_id="TEST-04",
        file_name=res.file_name,
        input_type="document",
        item_verdicts={0: "correct", 1: "uncertain"},
        correctly_extracted=["Total Budget: INR 20,500"],
        missing_details=[],
        reviewer_notes="Checked against Page 2.",
        validation_status="partially_accurate",
        manual_accuracy_pct=50.0,
    )

    json_bytes = export_analysis_json_bytes(res)
    parsed = json.loads(json_bytes.decode("utf-8"))
    assert parsed["file_name"] == "test4_academic_schedule.pdf"

    csv_bytes = export_analyses_csv_bytes([res])
    df = pd.read_csv(io.BytesIO(csv_bytes))
    assert len(df) == 2
    assert "Total Budget" in df["field"].tolist()

    xlsx_bytes = export_excel_workbook_bytes([res], [val])
    wb = openpyxl.load_workbook(io.BytesIO(xlsx_bytes))
    assert wb.sheetnames == [
        "Analysis Summary",
        "Extracted Information",
        "Entities & Keywords",
        "Observations & Insights",
        "Validation Results",
    ]
    assert wb["Analysis Summary"]["D2"].value == "test4_academic_schedule.pdf"
    assert wb["Extracted Information"]["E2"].value == "INR 20,500"
    assert wb["Validation Results"]["C2"].value == "TEST-04"

    pdf_bytes = export_pdf_report_bytes([res], [val])
    pdf_doc = pymupdf.open(stream=pdf_bytes, filetype="pdf")
    assert pdf_doc.page_count >= 1
    full_pdf_text = "\n".join(p.get_text("text") for p in pdf_doc)
    pdf_doc.close()
    assert "MultiSense AI" in full_pdf_text
    assert "test4_academic_schedule.pdf" in full_pdf_text
    assert "INR 20,500" in full_pdf_text
