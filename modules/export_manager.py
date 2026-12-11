"""Export engine generating JSON, CSV, styled 5-sheet Excel XLSX, and PDF reports."""

from __future__ import annotations

import io
import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Dict, List, Optional
from xml.sax.saxutils import escape

import openpyxl
import pandas as pd
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from openpyxl.utils import get_column_letter
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import mm
from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle

from modules.schemas import AnalysisResult, ValidationRecord


def export_analysis_json_bytes(result: AnalysisResult) -> bytes:
    """Serialize a single AnalysisResult to formatted UTF-8 JSON bytes."""
    return result.model_dump_json(indent=2).encode("utf-8")


def export_multiple_json_bytes(results: List[AnalysisResult]) -> bytes:
    """Serialize a list of AnalysisResult objects to formatted JSON bytes."""
    payload = [item.model_dump() for item in results]
    return json.dumps(payload, indent=2, ensure_ascii=False).encode("utf-8")


def export_analyses_csv_bytes(results: List[AnalysisResult]) -> bytes:
    """Export flattened extracted facts and summary rows into UTF-8 CSV bytes."""
    rows: List[Dict[str, object]] = []
    for res in results:
        if res.key_information:
            for item in res.key_information:
                rows.append(
                    {
                        "analysis_id": res.analysis_id,
                        "created_at": res.created_at,
                        "input_type": res.input_type,
                        "file_name": res.file_name,
                        "document_type": res.document_type,
                        "prompt_version": res.prompt_version,
                        "model_used": res.model_used,
                        "overall_confidence_qualitative": res.overall_confidence,
                        "summary": res.summary,
                        "field": item.field,
                        "value": item.value if item.value is not None else "unknown",
                        "source_reference": item.source_reference or "unspecified",
                        "item_confidence_qualitative": item.confidence,
                        "verification_status": item.verification_status,
                        "entities": "; ".join(res.entities),
                        "dates": "; ".join(res.dates),
                        "numbers": "; ".join(res.numbers),
                    }
                )
        else:
            rows.append(
                {
                    "analysis_id": res.analysis_id,
                    "created_at": res.created_at,
                    "input_type": res.input_type,
                    "file_name": res.file_name,
                    "document_type": res.document_type,
                    "prompt_version": res.prompt_version,
                    "model_used": res.model_used,
                    "overall_confidence_qualitative": res.overall_confidence,
                    "summary": res.summary,
                    "field": "",
                    "value": "",
                    "source_reference": "",
                    "item_confidence_qualitative": "",
                    "verification_status": "unverified",
                    "entities": "; ".join(res.entities),
                    "dates": "; ".join(res.dates),
                    "numbers": "; ".join(res.numbers),
                }
            )

    df = pd.DataFrame(rows)
    return df.to_csv(index=False).encode("utf-8-sig")


def _style_worksheet(ws: openpyxl.worksheet.worksheet.Worksheet, headers: List[str]) -> None:
    """Apply consistent SaaS-grade styling, column widths, freeze panes, and borders."""
    header_fill = PatternFill(start_color="1E3A5F", end_color="1E3A5F", fill_type="solid")
    zebra_fill = PatternFill(start_color="F5F8FC", end_color="F5F8FC", fill_type="solid")
    header_font = Font(name="Calibri", size=11, bold=True, color="FFFFFF")
    body_font = Font(name="Calibri", size=10, color="1F2937")
    thin_side = Side(style="thin", color="D1D5DB")
    cell_border = Border(left=thin_side, right=thin_side, top=thin_side, bottom=thin_side)

    ws.freeze_panes = "A2"
    ws.auto_filter.ref = f"A1:{get_column_letter(len(headers))}{max(1, ws.max_row)}"

    for col_idx in range(1, len(headers) + 1):
        cell = ws.cell(row=1, column=col_idx)
        cell.fill = header_fill
        cell.font = header_font
        cell.alignment = Alignment(horizontal="left", vertical="center", wrap_text=True)
        cell.border = cell_border
    ws.row_dimensions[1].height = 26

    for row_idx in range(2, ws.max_row + 1):
        use_zebra = row_idx % 2 == 0
        for col_idx in range(1, len(headers) + 1):
            cell = ws.cell(row=row_idx, column=col_idx)
            cell.font = body_font
            if use_zebra:
                cell.fill = zebra_fill
            cell.alignment = Alignment(horizontal="left", vertical="top", wrap_text=True)
            cell.border = cell_border

    for col_idx, header in enumerate(headers, start=1):
        max_len = len(str(header))
        for row_idx in range(2, ws.max_row + 1):
            val = ws.cell(row=row_idx, column=col_idx).value
            if val is not None:
                longest_line = max((len(line) for line in str(val).splitlines()), default=0)
                max_len = max(max_len, longest_line)
        ws.column_dimensions[get_column_letter(col_idx)].width = min(max(max_len + 4, 14), 52)


def export_excel_workbook_bytes(
    results: List[AnalysisResult],
    validations: Optional[List[ValidationRecord]] = None,
) -> bytes:
    """Generate a consolidated 5-sheet Excel XLSX workbook from actual results."""
    wb = openpyxl.Workbook()
    # Remove default sheet after creating named sheets
    default_sheet = wb.active

    # 1. Analysis Summary
    ws_summary = wb.create_sheet("Analysis Summary")
    summary_headers = [
        "Analysis ID",
        "Created At (UTC)",
        "Input Type",
        "File / Source Name",
        "Document Type",
        "Prompt Version",
        "Model Used",
        "Extraction Status",
        "OCR Used",
        "Qualitative Confidence",
        "Processing Time (ms)",
        "Executive Summary",
    ]
    ws_summary.append(summary_headers)
    for res in results:
        ws_summary.append(
            [
                res.analysis_id,
                res.created_at,
                res.input_type,
                res.file_name,
                res.document_type,
                res.prompt_label,
                res.model_used,
                res.extraction_status,
                "Yes" if res.ocr_used else "No",
                res.overall_confidence,
                res.processing_time_ms,
                res.summary,
            ]
        )
    _style_worksheet(ws_summary, summary_headers)

    # 2. Extracted Information
    ws_info = wb.create_sheet("Extracted Information")
    info_headers = [
        "Analysis ID",
        "File / Source Name",
        "Input Type",
        "Field / Category",
        "Extracted Value",
        "Source Reference",
        "Qualitative Confidence",
        "Human Verification Status",
    ]
    ws_info.append(info_headers)
    for res in results:
        if res.key_information:
            for item in res.key_information:
                ws_info.append(
                    [
                        res.analysis_id,
                        res.file_name,
                        res.input_type,
                        item.field,
                        item.value if item.value is not None else "unknown",
                        item.source_reference or "unspecified",
                        item.confidence,
                        item.verification_status,
                    ]
                )
        else:
            ws_info.append(
                [res.analysis_id, res.file_name, res.input_type, "none", "No structured items", "-", "unknown", "unverified"]
            )
    _style_worksheet(ws_info, info_headers)

    # 3. Entities & Keywords
    ws_ent = wb.create_sheet("Entities & Keywords")
    ent_headers = [
        "Analysis ID",
        "File / Source Name",
        "Category",
        "Extracted Item",
    ]
    ws_ent.append(ent_headers)
    for res in results:
        categories = [
            ("Entity", res.entities),
            ("Date", res.dates),
            ("Number / Metric", res.numbers),
            ("Keyword", res.keywords),
        ]
        added = False
        for cat_name, items in categories:
            for val in items:
                ws_ent.append([res.analysis_id, res.file_name, cat_name, val])
                added = True
        if not added:
            ws_ent.append([res.analysis_id, res.file_name, "Notice", "No entities, dates, numbers, or keywords extracted."])
    _style_worksheet(ws_ent, ent_headers)

    # 4. Observations & Insights
    ws_obs = wb.create_sheet("Observations & Insights")
    obs_headers = [
        "Analysis ID",
        "File / Source Name",
        "Section Type",
        "Statement",
    ]
    ws_obs.append(obs_headers)
    for res in results:
        groups = [
            ("Explicit Fact", res.explicit_facts),
            ("AI Interpretation (Verify)", res.ai_interpretations),
            ("Observation", res.observations),
            ("Actionable Insight", res.actionable_insights),
            ("Potential Inconsistency", res.potential_inconsistencies),
            ("Missing Information", res.missing_information),
            ("Uncertainty", res.uncertainties),
            ("Potential Error / Risk", res.potential_errors),
            ("Limitation", res.limitations),
        ]
        added = False
        for group_label, values in groups:
            for val in values:
                ws_obs.append([res.analysis_id, res.file_name, group_label, val])
                added = True
        if not added:
            ws_obs.append([res.analysis_id, res.file_name, "Notice", "No observations recorded."])
    _style_worksheet(ws_obs, obs_headers)

    # 5. Validation Results
    ws_val = wb.create_sheet("Validation Results")
    val_headers = [
        "Validation ID",
        "Analysis ID",
        "Test Case ID",
        "File / Source Name",
        "Input Type",
        "Validation Status",
        "Human-Verified Item Accuracy (%)",
        "Correctly Extracted",
        "Missing Details",
        "Incorrect Interpretations",
        "Unsupported Conclusions",
        "Reviewer Notes",
        "Updated At (UTC)",
    ]
    ws_val.append(val_headers)
    val_map: Dict[str, ValidationRecord] = {
        v.analysis_id: v for v in (validations or [])
    }
    for res in results:
        val = val_map.get(res.analysis_id)
        if val:
            ws_val.append(
                [
                    val.validation_id,
                    val.analysis_id,
                    val.test_case_id or "-",
                    val.file_name or res.file_name,
                    val.input_type,
                    val.validation_status,
                    f"{val.manual_accuracy_pct:.1f}%" if val.manual_accuracy_pct is not None else "Not manually scored",
                    "; ".join(val.correctly_extracted),
                    "; ".join(val.missing_details),
                    "; ".join(val.incorrect_interpretations),
                    "; ".join(val.unsupported_conclusions),
                    val.reviewer_notes,
                    val.updated_at,
                ]
            )
        else:
            ws_val.append(
                [
                    "-",
                    res.analysis_id,
                    "-",
                    res.file_name,
                    res.input_type,
                    "pending_review",
                    "Not manually scored",
                    "",
                    "",
                    "",
                    "",
                    "Awaiting human verification against original source.",
                    res.created_at,
                ]
            )
    _style_worksheet(ws_val, val_headers)

    wb.remove(default_sheet)
    buffer = io.BytesIO()
    wb.save(buffer)
    return buffer.getvalue()


def _p(text: object, style: ParagraphStyle) -> Paragraph:
    safe = escape(str(text or "")).replace("\n", "<br/>")
    return Paragraph(safe, style)


def export_pdf_report_bytes(
    results: List[AnalysisResult],
    validations: Optional[List[ValidationRecord]] = None,
) -> bytes:
    """Generate a clean readable multi-page academic/executive PDF report via ReportLab."""
    buffer = io.BytesIO()
    doc = SimpleDocTemplate(
        buffer,
        pagesize=A4,
        leftMargin=16 * mm,
        rightMargin=16 * mm,
        topMargin=16 * mm,
        bottomMargin=16 * mm,
        title="MultiSense AI Analysis Report",
    )

    styles = getSampleStyleSheet()
    title_style = ParagraphStyle(
        "MS_Title",
        parent=styles["Heading1"],
        fontSize=18,
        leading=22,
        textColor=colors.HexColor("#102A43"),
        spaceAfter=4,
    )
    subtitle_style = ParagraphStyle(
        "MS_Subtitle",
        parent=styles["Normal"],
        fontSize=9.5,
        leading=13,
        textColor=colors.HexColor("#486581"),
        spaceAfter=10,
    )
    h2_style = ParagraphStyle(
        "MS_H2",
        parent=styles["Heading2"],
        fontSize=13,
        leading=17,
        textColor=colors.HexColor("#1E3A5F"),
        spaceBefore=10,
        spaceAfter=4,
    )
    h3_style = ParagraphStyle(
        "MS_H3",
        parent=styles["Heading3"],
        fontSize=10.5,
        leading=14,
        textColor=colors.HexColor("#243B53"),
        spaceBefore=6,
        spaceAfter=3,
    )
    body_style = ParagraphStyle(
        "MS_Body",
        parent=styles["Normal"],
        fontSize=9,
        leading=12.5,
        textColor=colors.HexColor("#1F2933"),
    )
    disclaimer_style = ParagraphStyle(
        "MS_Disclaimer",
        parent=styles["Normal"],
        fontSize=8.5,
        leading=11.5,
        textColor=colors.HexColor("#7C2D12"),
    )

    val_map: Dict[str, ValidationRecord] = {v.analysis_id: v for v in (validations or [])}
    generated_ts = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC")

    story = [
        _p("MultiSense AI – Multimodal Analysis Report", title_style),
        _p(
            f"Generated: {generated_ts} | Analyses Included: {len(results)} | "
            "B.Tech CSE (2026–2030) – AI Tools & Prompt Engineering (Case Study 9)",
            subtitle_style,
        ),
        _p(
            "Verification Notice: Qualitative confidence labels (high/medium/low/unknown) are model "
            "self-assessments and NOT calibrated probabilities. Verify all extracted facts against the "
            "original source before operational or academic reliance.",
            disclaimer_style,
        ),
        Spacer(1, 6),
    ]

    for idx, res in enumerate(results, start=1):
        story.append(
            _p(
                f"{idx}. {res.file_name} [{res.input_type.upper()} — {res.document_type}]",
                h2_style,
            )
        )
        meta_rows = [
            [_p("Analysis ID", body_style), _p(res.analysis_id, body_style), _p("Prompt Version", body_style), _p(res.prompt_label, body_style)],
            [_p("Model Used", body_style), _p(res.model_used, body_style), _p("Qualitative Confidence", body_style), _p(res.overall_confidence, body_style)],
            [_p("Extraction Status", body_style), _p(res.extraction_status, body_style), _p("OCR Used", body_style), _p("Yes" if res.ocr_used else "No", body_style)],
        ]
        meta_table = Table(meta_rows, colWidths=[30 * mm, 55 * mm, 35 * mm, 58 * mm])
        meta_table.setStyle(
            TableStyle(
                [
                    ("BACKGROUND", (0, 0), (0, -1), colors.HexColor("#F0F4F8")),
                    ("BACKGROUND", (2, 0), (2, -1), colors.HexColor("#F0F4F8")),
                    ("GRID", (0, 0), (-1, -1), 0.5, colors.HexColor("#CBD5E1")),
                    ("VALIGN", (0, 0), (-1, -1), "TOP"),
                    ("PADDING", (0, 0), (-1, -1), 4),
                ]
            )
        )
        story.append(meta_table)
        story.append(Spacer(1, 5))

        story.append(_p("Executive Summary", h3_style))
        story.append(_p(res.summary or "No summary returned.", body_style))

        if res.key_information:
            story.append(_p("Extracted Key Information", h3_style))
            ki_data = [[
                _p("Field", body_style),
                _p("Value", body_style),
                _p("Reference", body_style),
                _p("Conf.", body_style),
                _p("Verified", body_style),
            ]]
            for item in res.key_information:
                ki_data.append(
                    [
                        _p(item.field, body_style),
                        _p(item.value if item.value is not None else "unknown", body_style),
                        _p(item.source_reference or "unspecified", body_style),
                        _p(item.confidence, body_style),
                        _p(item.verification_status, body_style),
                    ]
                )
            ki_table = Table(ki_data, colWidths=[35 * mm, 66 * mm, 36 * mm, 18 * mm, 23 * mm], repeatRows=1)
            ki_table.setStyle(
                TableStyle(
                    [
                        ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#1E3A5F")),
                        ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
                        ("GRID", (0, 0), (-1, -1), 0.4, colors.HexColor("#CBD5E1")),
                        ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#F8FAFC")]),
                        ("VALIGN", (0, 0), (-1, -1), "TOP"),
                        ("PADDING", (0, 0), (-1, -1), 4),
                    ]
                )
            )
            story.append(ki_table)

        bullet_sections = [
            ("Entities", res.entities),
            ("Dates", res.dates),
            ("Numbers & Amounts", res.numbers),
            ("Explicitly Stated Facts", res.explicit_facts),
            ("AI Interpretations (Unverified Inferences)", res.ai_interpretations),
            ("Observations", res.observations),
            ("Actionable Insights", res.actionable_insights),
            ("Potential Inconsistencies", res.potential_inconsistencies),
            ("Missing Information", res.missing_information),
            ("Uncertainties & Limitations", res.uncertainties + res.limitations),
        ]
        for label, entries in bullet_sections:
            if entries:
                story.append(_p(label, h3_style))
                for entry in entries:
                    story.append(_p(f"• {entry}", body_style))

        val = val_map.get(res.analysis_id)
        if val:
            story.append(_p("Human Validation Record", h3_style))
            acc_str = f"{val.manual_accuracy_pct:.1f}%" if val.manual_accuracy_pct is not None else "Not manually scored"
            story.append(
                _p(
                    f"Status: {val.validation_status} | Manual Accuracy: {acc_str} | Notes: {val.reviewer_notes or 'None'}",
                    body_style,
                )
            )

        story.append(Spacer(1, 10))

    doc.build(story)
    return buffer.getvalue()


def save_export_file(filename: str, content: bytes, exports_dir: Path) -> Path:
    """Persist export artifact safely under the designated exports directory."""
    exports_dir.mkdir(parents=True, exist_ok=True)
    safe_name = Path(filename).name
    target = exports_dir / safe_name
    target.write_bytes(content)
    return target
