"""Reusable structured Results Dashboard renderer for MultiSense AI."""

from __future__ import annotations

import html
import pandas as pd
import streamlit as st

from modules.export_manager import (
    export_analyses_csv_bytes,
    export_analysis_json_bytes,
    export_excel_workbook_bytes,
    export_pdf_report_bytes,
)
from modules.schemas import AnalysisResult, ValidationRecord
from utils.cloud_io import blob_download_button
from utils.ui_theme import render_styled_table


def _render_bullets(title: str, items: list[str], empty_text: str) -> None:
    st.markdown(f"**{title}**")
    if items:
        for item in items:
            st.markdown(f"- {item}")
    else:
        st.caption(empty_text)


def render_analysis_results(
    result: AnalysisResult,
    validation: ValidationRecord | None = None,
    key_prefix: str = "res",
) -> None:
    """Render the complete structured Results Dashboard for any AnalysisResult."""
    c1, c2, c3, c4 = st.columns(4)
    c1.metric("Input Modality", result.input_type.title())
    c2.metric("Detected Type", result.document_type)
    c3.metric("Qualitative Confidence", result.overall_confidence.upper())
    c4.metric("Latency", f"{result.processing_time_ms} ms")

    st.caption(
        f"Analysis ID: `{result.analysis_id}` | Source: `{result.file_name}` | "
        f"Prompt: `{result.prompt_label}` | Model: `{result.model_used}` | "
        f"Extraction: `{result.extraction_status}` | OCR Used: `{'Yes' if result.ocr_used else 'No'}`"
    )

    st.info(
        f"**Confidence & Verification Disclaimer:** {result.confidence_disclaimer}"
    )

    # Executive Summary
    st.subheader("Executive Summary")
    safe_summary = html.escape(result.summary or "No summary returned.").replace("\n", "<br/>")
    st.markdown(
        f"<div class='ms-section-box'>{safe_summary}</div>",
        unsafe_allow_html=True,
    )

    # Key Extracted Information Table
    st.subheader("Extracted Key Information (Source-Referenced)")
    if result.key_information:
        rows = [
            {
                "Field": item.field,
                "Extracted Value": item.value if item.value is not None else "unknown",
                "Source Reference": item.source_reference or "unspecified",
                "Qualitative Confidence": item.confidence,
                "Human Verification": item.verification_status,
            }
            for item in result.key_information
        ]
        render_styled_table(pd.DataFrame(rows))
    else:
        st.caption("No structured key_information items were extracted.")

    # Facts vs. Interpretations vs. Insights
    col_left, col_right = st.columns(2)
    with col_left:
        _render_bullets(
            "Explicitly Stated Facts (Observed in Source)",
            result.explicit_facts,
            "No separate explicit_facts list provided.",
        )
        _render_bullets(
            "Key Observations",
            result.observations,
            "No observations recorded.",
        )
        _render_bullets(
            "Potential Inconsistencies / Contradictions",
            result.potential_inconsistencies,
            "No internal inconsistencies detected.",
        )

    with col_right:
        _render_bullets(
            "AI Interpretations (Inferred — Verify Carefully)",
            result.ai_interpretations,
            "No separate AI interpretations recorded.",
        )
        _render_bullets(
            "Actionable Insights & Recommendations",
            result.actionable_insights,
            "No recommendations generated.",
        )
        _render_bullets(
            "Missing Information",
            result.missing_information,
            "No missing fields flagged.",
        )

    # Entities, Dates, Numbers, Keywords
    st.subheader("Entities, Dates, Numbers & Keywords")
    e1, e2, e3, e4 = st.columns(4)
    with e1:
        _render_bullets("Entities", result.entities, "None detected")
    with e2:
        _render_bullets("Dates & Timelines", result.dates, "None detected")
    with e3:
        _render_bullets("Numbers & Amounts", result.numbers, "None detected")
    with e4:
        _render_bullets("Keywords", result.keywords, "None detected")

    # Uncertainties, Potential Errors & Limitations
    with st.expander("Uncertainties, Potential Errors & Limitations", expanded=True):
        u1, u2, u3 = st.columns(3)
        with u1:
            _render_bullets("Uncertainties", result.uncertainties, "None reported")
        with u2:
            _render_bullets("Potential Errors / OCR Risks", result.potential_errors, "None reported")
        with u3:
            _render_bullets("System & Method Limitations", result.limitations, "None reported")

    if result.source_metadata:
        with st.expander("Input Preprocessing & Diagnostic Metadata", expanded=False):
            st.json(result.source_metadata)

    # Raw JSON Inspection & Quick Exports
    st.subheader("Raw JSON & Quick Export")
    b1, b2, b3, b4 = st.columns(4)
    json_bytes = export_analysis_json_bytes(result)
    csv_bytes = export_analyses_csv_bytes([result])
    val_list = [validation] if validation else []
    xlsx_bytes = export_excel_workbook_bytes([result], val_list)
    pdf_bytes = export_pdf_report_bytes([result], val_list)

    blob_download_button(
        "Download JSON",
        data=json_bytes,
        file_name=f"{result.analysis_id}_analysis.json",
        mime="application/json",
        key=f"{key_prefix}_dl_json_{result.analysis_id}",
        container=b1,
    )
    blob_download_button(
        "Download CSV",
        data=csv_bytes,
        file_name=f"{result.analysis_id}_analysis.csv",
        mime="text/csv",
        key=f"{key_prefix}_dl_csv_{result.analysis_id}",
        container=b2,
    )
    blob_download_button(
        "Download Excel (.xlsx)",
        data=xlsx_bytes,
        file_name=f"{result.analysis_id}_workbook.xlsx",
        mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        key=f"{key_prefix}_dl_xlsx_{result.analysis_id}",
        container=b3,
    )
    blob_download_button(
        "Download PDF Report",
        data=pdf_bytes,
        file_name=f"{result.analysis_id}_report.pdf",
        mime="application/pdf",
        key=f"{key_prefix}_dl_pdf_{result.analysis_id}",
        container=b4,
    )

    with st.expander("Inspect Raw Structured JSON", expanded=False):
        st.code(json_bytes.decode("utf-8"), language="json")
