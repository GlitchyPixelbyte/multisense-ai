"""MultiSense AI – Multimodal Image, Text & Document Understanding System.

B.Tech CSE (2026–2030) | AI Tools & Prompt Engineering — Case Study 9.
"""

from __future__ import annotations

import io
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List, Optional
from uuid import uuid4

import pandas as pd
import streamlit as st

from config.settings import (
    RECOMMENDED_MODELS,
    SUPPORTED_DOCUMENT_EXTENSIONS,
    SUPPORTED_IMAGE_EXTENSIONS,
    SUPPORTED_TEXT_EXTENSIONS,
    get_settings,
    mask_api_key,
    reload_settings,
)
from modules.document_processor import DocumentValidationError, ProcessedDocument, process_pdf_bytes, process_pdf_file
from modules.export_manager import (
    export_analyses_csv_bytes,
    export_excel_workbook_bytes,
    export_multiple_json_bytes,
    export_pdf_report_bytes,
    save_export_file,
)
from modules.gemini_client import (
    GeminiClientError,
    analyze_document,
    analyze_image,
    analyze_text,
    list_available_models,
)
from modules.history_manager import HistoryManager
from modules.image_processor import ImageValidationError, ProcessedImage, process_image_bytes
from modules.ocr_processor import get_ocr_status
from modules.output_validator import OutputValidationError
from modules.prompt_manager import (
    PROMPT_VERSION_ORDER,
    get_prompt_spec,
)
from modules.schemas import AnalysisResult, ValidationRecord, VerificationStatus
from modules.text_processor import TextValidationError, ProcessedText, process_text_bytes, process_text_file, process_text_input
from modules.validation import build_test_results_table, load_test_cases, run_test_case
from utils.cloud_io import blob_download_button, render_inline_image, ws_file_uploader
from utils.dashboard_view import render_dashboard_page
from utils.landing_view import render_landing_page
from utils.prompt_lab_view import render_prompt_lab_page
from utils.results_view import render_analysis_results
from utils.ui_theme import apply_theme, render_page_header, render_privacy_banner, render_styled_table

NAV_PAGES = [
    "Home",
    "Dashboard",
    "Analyze Input",
    "Results & History",
    "Prompt Laboratory",
    "Validation & Testing",
    "Export Center",
    "About & Limitations",
]

ANALYZE_MODES = ["Image Analyzer", "Text Analyzer", "Document Analyzer"]


def _init_session_state() -> None:
    settings = get_settings()
    defaults: Dict[str, Any] = {
        "nav_page": "Home",
        "analyze_tab": "Image Analyzer",
        "theme_mode": "Light",
        "session_api_key": "",
        "selected_model": settings.gemini_model,
        "discovered_models": [m["id"] for m in RECOMMENDED_MODELS],
        "active_analysis_id": None,
        "last_comparison": None,
    }
    for key, value in defaults.items():
        if key not in st.session_state:
            st.session_state[key] = value


def _apply_query_params() -> None:
    """Support optional URL deep links (`?nav=prompt_lab&tab=image&theme=Dark`)."""
    qp = st.query_params
    if not qp:
        return

    nav_map = {
        "home": "Home",
        "landing": "Home",
        "dashboard": "Dashboard",
        "analyze": "Analyze Input",
        "history": "Results & History",
        "prompt_lab": "Prompt Laboratory",
        "validation": "Validation & Testing",
        "export": "Export Center",
        "about": "About & Limitations",
    }
    tab_map = {
        "image": "Image Analyzer",
        "text": "Text Analyzer",
        "document": "Document Analyzer",
    }
    changed = False
    if "nav" in qp:
        mapped = nav_map.get(str(qp.get("nav", "")).lower())
        if mapped:
            st.session_state["nav_page"] = mapped
            changed = True
    if "tab" in qp:
        mapped_tab = tab_map.get(str(qp.get("tab", "")).lower())
        if mapped_tab:
            st.session_state["analyze_tab"] = mapped_tab
            changed = True
    if "theme" in qp:
        t_val = str(qp.get("theme", "")).strip()
        if t_val in ("Light", "Dark"):
            st.session_state["theme_mode"] = t_val
            changed = True
    if changed:
        st.query_params.clear()


def _toggle_theme() -> None:
    current = st.session_state.get("theme_mode", "Light")
    st.session_state["theme_mode"] = "Dark" if current == "Light" else "Light"


def _navigate(page: str, analyze_tab: Optional[str] = None, analysis_id: Optional[str] = None) -> None:
    st.session_state["nav_page"] = page
    if analyze_tab:
        st.session_state["analyze_tab"] = analyze_tab
    if analysis_id:
        st.session_state["active_analysis_id"] = analysis_id


def _get_effective_api_key() -> str:
    session_key = str(st.session_state.get("session_api_key") or "").strip()
    if session_key:
        return session_key
    return get_settings().gemini_api_key


def _get_effective_model() -> str:
    return str(st.session_state.get("selected_model") or get_settings().gemini_model).strip()


def _render_sidebar(hm: HistoryManager) -> str:
    settings = get_settings()
    ocr_status = get_ocr_status()

    with st.sidebar:
        st.markdown("### MultiSense AI")
        st.caption(settings.academic_context)

        st.radio(
            "Appearance",
            options=["Light", "Dark"],
            horizontal=True,
            key="theme_mode",
        )

        st.divider()
        selected_page = st.radio(
            "Navigation",
            options=NAV_PAGES,
            key="nav_page",
        )

        st.divider()
        st.markdown("#### Gemini API & Runtime")

        effective_key = _get_effective_api_key()
        if effective_key:
            st.success(f"API Key: Configured ({mask_api_key(effective_key)})")
        else:
            st.warning("API Key: Not configured. Enter a Session API Key below or set `GEMINI_API_KEY` in `.env` / host environment variables.")

        st.text_input(
            "Session API Key (optional, memory-only)",
            type="password",
            key="session_api_key",
            help="Stored only in temporary session memory for this browser session; never written to git, logs, or SQLite.",
        )

        model_options = list(dict.fromkeys(st.session_state["discovered_models"] + [settings.gemini_model]))
        if st.session_state["selected_model"] not in model_options:
            model_options.insert(0, st.session_state["selected_model"])

        st.selectbox(
            "Gemini Model",
            options=model_options,
            key="selected_model",
            help="Configured via GEMINI_MODEL in .env or overridden here.",
        )
        custom_model = st.text_input(
            "Or enter custom model ID",
            value="",
            placeholder="e.g., gemini-3.5-flash-lite",
        )
        if custom_model.strip():
            st.session_state["selected_model"] = custom_model.strip()

        c_ref1, c_ref2 = st.columns(2)
        if c_ref1.button("Refresh Models", width="stretch", disabled=not bool(effective_key)):
            st.session_state["discovered_models"] = list_available_models(api_key=effective_key)
            st.toast("Updated model list from Gemini API.")
        if c_ref2.button("Reload .env", width="stretch"):
            reloaded = reload_settings()
            st.session_state["selected_model"] = reloaded.gemini_model
            st.toast("Reloaded configuration from .env.")

        st.divider()
        st.markdown("#### System Status")
        if ocr_status["available"]:
            st.caption(f"OCR Fallback: Tesseract v{ocr_status.get('version') or '?'}")
        else:
            st.caption("OCR Fallback: Tesseract binary not found — Gemini multimodal vision OCR active.")

        stats = hm.get_dashboard_stats()
        st.caption(
            f"SQLite Store: {stats['total_analyses']} analyses | "
            f"Retain Uploads: {'On' if settings.retain_uploaded_files else 'Off (In-Memory Only)'}"
        )

    return selected_page


# ----------------------------------------------------------------------
# Page 2: Analyze Input (Image / Text / Document)
# ----------------------------------------------------------------------
def _render_image_analyzer(hm: HistoryManager) -> None:
    st.subheader("Image Analyzer (PNG, JPG, JPEG, WEBP)")

    source_mode = st.radio(
        "Image Source",
        options=["Upload Image(s)", "Load Sample Test Image"],
        horizontal=True,
        key="img_source_mode",
    )

    items_to_process: List[tuple[str, bytes]] = []
    if source_mode == "Upload Image(s)":
        uploaded = ws_file_uploader(
            "Upload one or more images",
            type=list(SUPPORTED_IMAGE_EXTENSIONS),
            accept_multiple_files=True,
            key="img_uploader",
            max_size_mb=get_settings().max_file_size_mb,
        )
        if uploaded:
            items_to_process = [(f.name, f.getvalue()) for f in uploaded]
    else:
        sample_choice = st.selectbox(
            "Select Sample Image Fixture",
            options=[
                "sample_inputs/images/test1_clear_notice_photo.png",
                "sample_inputs/images/test2_receipt_blurry.jpg",
            ],
        )
        sample_path = Path(sample_choice)
        if sample_path.exists():
            items_to_process = [(sample_path.name, sample_path.read_bytes())]

    c1, c2, c3 = st.columns(3)
    analysis_type = c1.selectbox(
        "Analysis Type",
        options=[
            "General Visual Inspection",
            "Receipt / Invoice Extraction",
            "Notice / Signboard Transcription",
            "Diagram / Chart Interpretation",
            "Low-Quality / Blurry Image Audit",
        ],
    )
    prompt_ver = c2.selectbox(
        "Prompt Version",
        options=PROMPT_VERSION_ORDER,
        index=2,
        format_func=lambda v: get_prompt_spec("image", v)["label"],
        key="img_prompt_ver",
    )
    run_ocr = c3.checkbox("Use Local Tesseract OCR Fallback (if installed)", value=True, key="img_run_ocr")
    user_context = st.text_area(
        "Optional Analysis Instructions / Context",
        placeholder="e.g., Focus on invoice totals, GSTIN, dates, and flag any smudged digits.",
        key="img_user_context",
    )

    processed_images: List[ProcessedImage] = []
    for fname, raw_bytes in items_to_process:
        try:
            proc = process_image_bytes(raw_bytes, file_name=fname, run_ocr=run_ocr)
            processed_images.append(proc)
        except ImageValidationError as exc:
            st.error(f"Validation error for `{fname}`: {exc}")

    if processed_images:
        with st.expander("Image Preview & Automated Quality Diagnostics", expanded=True):
            for proc in processed_images:
                col_img, col_diag = st.columns([1, 1.3])
                with col_img:
                    render_inline_image(proc.image_bytes, caption=f"{proc.file_name} ({proc.width}x{proc.height}px)")
                with col_diag:
                    st.markdown(f"**Sharpness Score:** `{proc.sharpness_score:.1f}` | **Brightness:** `{proc.mean_brightness:.1f}/255` | **Contrast:** `{proc.contrast_std:.1f}`")
                    if proc.quality_issues:
                        for q in proc.quality_issues:
                            st.warning(q)
                    else:
                        st.success("No automated low-resolution, blur, or exposure warnings triggered.")
                    if proc.ocr_result:
                        if proc.ocr_result.available and proc.ocr_result.text:
                            st.text_area(
                                f"Tesseract OCR Text ({proc.file_name})",
                                value=proc.ocr_result.text,
                                height=110,
                                disabled=True,
                                key=f"ocr_prev_{proc.file_name}",
                            )
                        elif proc.ocr_result.warning:
                            st.caption(proc.ocr_result.warning)

    if st.button("Analyze Image(s)", type="primary", width="stretch", key="btn_analyze_image"):
        if not processed_images:
            st.warning("Upload a valid image or select a sample fixture first.")
            return

        results: List[AnalysisResult] = []
        with st.spinner(f"Analyzing {len(processed_images)} image(s) with {_get_effective_model()}..."):
            for proc in processed_images:
                try:
                    res = analyze_image(
                        proc,
                        prompt_version=prompt_ver,
                        analysis_mode=analysis_type,
                        user_context=user_context,
                        model_name=_get_effective_model(),
                        api_key=_get_effective_api_key(),
                    )
                    hm.save_analysis(res)
                    st.session_state["active_analysis_id"] = res.analysis_id
                    results.append(res)
                except (GeminiClientError, OutputValidationError, ImageValidationError) as exc:
                    st.error(f"Analysis failed for `{proc.file_name}`: {exc}")

        if results:
            st.success(f"Completed {len(results)} image analysis run(s) and saved to local SQLite history.")
            for idx, res in enumerate(results):
                if len(results) > 1:
                    st.markdown(f"### Result {idx + 1}: `{res.file_name}`")
                render_analysis_results(res, key_prefix=f"img_run_{idx}")


def _render_text_analyzer(hm: HistoryManager) -> None:
    st.subheader("Text Analyzer (Manual Input & .TXT Upload)")

    source_mode = st.radio(
        "Text Source",
        options=["Paste / Type Text", "Upload .TXT File(s)", "Load Sample Memo"],
        horizontal=True,
        key="txt_source_mode",
    )

    text_payloads: List[ProcessedText] = []
    if source_mode == "Paste / Type Text":
        manual_label = st.text_input("Source Label", value="manual_text_input.txt", key="txt_manual_label")
        pasted = st.text_area(
            "Enter or paste text to analyze",
            height=220,
            placeholder="Paste notes, memos, articles, emails, or transcripts here...",
            key="txt_manual_body",
        )
        if pasted.strip():
            try:
                text_payloads.append(
                    process_text_input(pasted, file_name=manual_label.strip() or "manual_text_input.txt")
                )
            except TextValidationError as exc:
                st.error(str(exc))
    elif source_mode == "Upload .TXT File(s)":
        uploaded = ws_file_uploader(
            "Upload one or more .txt files",
            type=list(SUPPORTED_TEXT_EXTENSIONS),
            accept_multiple_files=True,
            key="txt_uploader",
            max_size_mb=get_settings().max_text_size_mb,
        )
        if uploaded:
            for f in uploaded:
                try:
                    text_payloads.append(process_text_bytes(f.getvalue(), file_name=f.name))
                except TextValidationError as exc:
                    st.error(f"Validation error for `{f.name}`: {exc}")
    else:
        sample_path = Path("sample_inputs/text/test3_project_memo.txt")
        if sample_path.exists():
            proc = process_text_file(sample_path)
            text_payloads.append(proc)
            st.text_area("Sample Memo Preview", value=proc.raw_text, height=200, disabled=True)

    c1, c2 = st.columns(2)
    analysis_depth = c1.selectbox(
        "Analysis Depth",
        options=["Concise", "Standard", "Deep Audit"],
        index=1,
        key="txt_depth",
    )
    prompt_ver = c2.selectbox(
        "Prompt Version",
        options=PROMPT_VERSION_ORDER,
        index=2,
        format_func=lambda v: get_prompt_spec("text", v)["label"],
        key="txt_prompt_ver",
    )
    user_context = st.text_area(
        "Optional Context / Analysis Instructions",
        placeholder="e.g., Check for timeline contradictions, missing owners, and extract budget items.",
        key="txt_user_context",
    )

    if text_payloads:
        with st.expander("Text Segmentation & Diagnostics Preview", expanded=False):
            for proc in text_payloads:
                st.caption(proc.diagnostics_summary)
                st.text(proc.numbered_text[:1500])

    if st.button("Analyze Text", type="primary", width="stretch", key="btn_analyze_text"):
        if not text_payloads:
            st.warning("Enter non-empty text, upload a .txt file, or select the sample memo first.")
            return

        results: List[AnalysisResult] = []
        with st.spinner(f"Analyzing {len(text_payloads)} text input(s) with {_get_effective_model()}..."):
            for proc in text_payloads:
                try:
                    res = analyze_text(
                        proc,
                        prompt_version=prompt_ver,
                        analysis_mode=analysis_depth,
                        user_context=user_context,
                        model_name=_get_effective_model(),
                        api_key=_get_effective_api_key(),
                    )
                    hm.save_analysis(res)
                    st.session_state["active_analysis_id"] = res.analysis_id
                    results.append(res)
                except (GeminiClientError, OutputValidationError, TextValidationError) as exc:
                    st.error(f"Analysis failed for `{proc.file_name}`: {exc}")

        if results:
            st.success(f"Completed {len(results)} text analysis run(s) and saved to local SQLite history.")
            for idx, res in enumerate(results):
                render_analysis_results(res, key_prefix=f"txt_run_{idx}")


def _render_document_analyzer(hm: HistoryManager) -> None:
    st.subheader("Document Analyzer (Digital & Scanned PDFs)")

    source_mode = st.radio(
        "PDF Source",
        options=["Upload PDF File(s)", "Load Sample Test PDF"],
        horizontal=True,
        key="doc_source_mode",
    )

    raw_pdfs: List[tuple[str, bytes]] = []
    if source_mode == "Upload PDF File(s)":
        uploaded = ws_file_uploader(
            "Upload one or more PDF documents",
            type=list(SUPPORTED_DOCUMENT_EXTENSIONS),
            accept_multiple_files=True,
            key="doc_uploader",
            max_size_mb=get_settings().max_file_size_mb,
        )
        if uploaded:
            raw_pdfs = [(f.name, f.getvalue()) for f in uploaded]
    else:
        sample_choice = st.selectbox(
            "Select Sample PDF Fixture",
            options=[
                "sample_inputs/documents/test4_academic_schedule.pdf",
                "sample_inputs/documents/test5_scanned_invoice.pdf",
            ],
        )
        sample_path = Path(sample_choice)
        if sample_path.exists():
            raw_pdfs = [(sample_path.name, sample_path.read_bytes())]

    c1, c2, c3 = st.columns(3)
    doc_mode = c1.selectbox(
        "Document Analysis Mode",
        options=[
            "Structured Document Audit",
            "Academic / Policy Document Review",
            "Financial / Invoice Table Audit",
        ],
    )
    prompt_ver = c2.selectbox(
        "Prompt Version",
        options=PROMPT_VERSION_ORDER,
        index=2,
        format_func=lambda v: get_prompt_spec("document", v)["label"],
        key="doc_prompt_ver",
    )
    run_ocr = c3.checkbox("Enable Tesseract OCR on Scanned Pages", value=True, key="doc_run_ocr")
    user_context = st.text_area(
        "Optional Context / Analysis Instructions",
        placeholder="e.g., Summarise each page, extract tables with page references, and report missing signatures.",
        key="doc_user_context",
    )

    processed_docs: List[ProcessedDocument] = []
    for fname, raw_bytes in raw_pdfs:
        try:
            proc = process_pdf_bytes(raw_bytes, file_name=fname, run_ocr_on_scanned=run_ocr)
            processed_docs.append(proc)
        except DocumentValidationError as exc:
            st.error(f"PDF validation error for `{fname}`: {exc}")

    if processed_docs:
        with st.expander("PDF Extraction Preview, Page Count & Scanned Page Diagnostics", expanded=True):
            for proc in processed_docs:
                st.markdown(
                    f"**File:** `{proc.file_name}` | **Pages:** `{proc.page_count}` | "
                    f"**Status:** `{proc.extraction_status}` | **Scanned Pages:** `{proc.scanned_pages or 'None'}`"
                )
                for w in proc.extraction_warnings:
                    st.warning(w)
                if proc.rendered_page_images:
                    cols = st.columns(min(3, len(proc.rendered_page_images)))
                    for idx, (page_no, png_bytes) in enumerate(proc.rendered_page_images[:3]):
                        cols[idx].image(png_bytes, caption=f"Rendered Page {page_no}", width="stretch")
                st.text_area(
                    f"Extracted Page Text Preview ({proc.file_name})",
                    value=proc.combined_marked_text[:2500],
                    height=160,
                    disabled=True,
                    key=f"pdf_txt_{proc.file_name}",
                )

    if st.button("Analyze Document(s)", type="primary", width="stretch", key="btn_analyze_doc"):
        if not processed_docs:
            st.warning("Upload a valid PDF or select a sample document first.")
            return

        results: List[AnalysisResult] = []
        with st.spinner(f"Analyzing {len(processed_docs)} PDF document(s) with {_get_effective_model()}..."):
            for proc in processed_docs:
                try:
                    res = analyze_document(
                        proc,
                        prompt_version=prompt_ver,
                        analysis_mode=doc_mode,
                        user_context=user_context,
                        model_name=_get_effective_model(),
                        api_key=_get_effective_api_key(),
                    )
                    hm.save_analysis(res)
                    st.session_state["active_analysis_id"] = res.analysis_id
                    results.append(res)
                except (GeminiClientError, OutputValidationError, DocumentValidationError) as exc:
                    st.error(f"Document analysis failed for `{proc.file_name}`: {exc}")

        if results:
            st.success(f"Completed {len(results)} document analysis run(s) and saved to local SQLite history.")
            for idx, res in enumerate(results):
                render_analysis_results(res, key_prefix=f"doc_run_{idx}")


def _render_analyze_page(hm: HistoryManager) -> None:
    render_page_header(
        "Analyze Input",
        "Unified multimodal pipeline for Images, Text, and PDF Documents with structured JSON output.",
        badges=["Common Pipeline", "Source Grounding", "Error & Rate-Limit Handling"],
    )
    render_privacy_banner()

    mode = st.radio(
        "Select Input Modality",
        options=ANALYZE_MODES,
        horizontal=True,
        key="analyze_tab",
    )
    st.divider()

    if mode == "Image Analyzer":
        _render_image_analyzer(hm)
    elif mode == "Text Analyzer":
        _render_text_analyzer(hm)
    else:
        _render_document_analyzer(hm)


# ----------------------------------------------------------------------
# Page 3: Results & History
# ----------------------------------------------------------------------
def _render_results_history_page(hm: HistoryManager) -> None:
    render_page_header(
        "Results Dashboard & Analysis History",
        "Inspect structured analysis results, manage local SQLite records, and delete or export historical runs.",
    )

    f1, f2 = st.columns([1, 2])
    modality_filter = f1.selectbox("Filter by Modality", options=["all", "image", "text", "document"])
    search_query = f2.text_input("Search by filename, document type, or summary")

    records = hm.list_analyses(input_type=modality_filter, search_query=search_query)

    if not records:
        st.info("No stored analyses match your filter. Run an analysis under 'Analyze Input' or 'Validation & Testing'.")
        return

    table_rows = [
        {
            "Analysis ID": r.analysis_id,
            "Timestamp (UTC)": r.created_at,
            "Modality": r.input_type,
            "Source": r.file_name,
            "Detected Type": r.document_type,
            "Prompt": r.prompt_version,
            "Model": r.model_used,
            "Confidence (Qual.)": r.overall_confidence,
        }
        for r in records
    ]
    render_styled_table(pd.DataFrame(table_rows))

    id_to_label = {
        r.analysis_id: f"{r.file_name} | {r.input_type.upper()} | {r.prompt_version} | {r.analysis_id}"
        for r in records
    }
    all_ids = list(id_to_label.keys())
    default_idx = 0
    if st.session_state.get("active_analysis_id") in all_ids:
        default_idx = all_ids.index(st.session_state["active_analysis_id"])

    selected_id = st.selectbox(
        "Select Analysis to Inspect or Manage",
        options=all_ids,
        index=default_idx,
        format_func=lambda aid: id_to_label[aid],
    )
    st.session_state["active_analysis_id"] = selected_id

    c_del1, c_del2 = st.columns([1, 2])
    if c_del1.button("Delete Selected Record", type="secondary", width="stretch"):
        if hm.delete_analysis(selected_id):
            st.session_state["active_analysis_id"] = None
            st.success(f"Deleted analysis `{selected_id}`.")
            st.rerun()

    with c_del2.expander("Danger Zone: Clear All History & Generated Exports"):
        confirm_clear = st.checkbox("Confirm permanent deletion of all SQLite analyses and validations")
        also_clear_exports = st.checkbox("Also delete saved export files in exports/", value=True)
        if st.button("Clear All History", disabled=not confirm_clear):
            summary = hm.clear_all_history(clear_exports=also_clear_exports)
            st.session_state["active_analysis_id"] = None
            st.success(
                f"Cleared {summary['analyses_deleted']} analyses, "
                f"{summary['validations_deleted']} validations, and {summary['exports_deleted']} export file(s)."
            )
            st.rerun()

    st.divider()
    selected_record = hm.get_analysis(selected_id)
    if selected_record:
        validation_rec = hm.get_validation_for_analysis(selected_id)
        render_analysis_results(selected_record, validation=validation_rec, key_prefix="hist")


# ----------------------------------------------------------------------
# Page 5: Validation & Testing
# ----------------------------------------------------------------------
def _render_validation_page(hm: HistoryManager) -> None:
    render_page_header(
        "Validation & Testing Centre (Case Study 9)",
        "Execute the five benchmark test cases, compare AI outputs against ground truth, and record manual human verification.",
        badges=["5 Sample Test Cases", "Human-in-the-Loop Audit", "No Auto-Validation"],
    )

    cases = load_test_cases()
    if not cases:
        st.error("No sample test definitions found under `sample_inputs/expected/`.")
        return

    st.subheader("1. Case Study 9 Test Summary Dashboard")
    summary_table = build_test_results_table(hm)
    render_styled_table(pd.DataFrame(summary_table))

    validations = hm.list_validations()
    reviewed_vals = [v for v in validations if v.manual_accuracy_pct is not None]
    v1, v2, v3 = st.columns(3)
    v1.metric("Defined Test Cases", len(cases))
    v2.metric("Manually Verified Audits", len(reviewed_vals))
    if reviewed_vals:
        mean_acc = sum(v.manual_accuracy_pct or 0.0 for v in reviewed_vals) / len(reviewed_vals)
        v3.metric("Mean Human-Verified Item Accuracy", f"{mean_acc:.1f}%")
    else:
        v3.metric("Mean Human-Verified Item Accuracy", "Pending Manual Review")

    st.divider()
    st.subheader("2. Run a Benchmark Test Case & Compare Against Original Source")

    case_map = {f"{c['test_id']} — {c['title']} ({c['input_type']})": c for c in cases}
    selected_label = st.selectbox("Select Test Case", options=list(case_map.keys()))
    selected_case = case_map[selected_label]
    test_id = str(selected_case["test_id"])

    col_src, col_exp = st.columns(2)
    with col_src:
        st.markdown("**Original Sample Source**")
        src_path = Path(selected_case["source_path"])
        if selected_case["input_type"] == "image" and src_path.exists():
            render_inline_image(str(src_path), caption=src_path.name)
        elif selected_case["input_type"] == "text" and src_path.exists():
            st.text_area("Original Text File", value=src_path.read_text(encoding="utf-8"), height=240, disabled=True)
        elif selected_case["input_type"] == "document" and src_path.exists():
            pdf_preview = process_pdf_file(src_path, run_ocr_on_scanned=False)
            st.caption(f"Pages: {pdf_preview.page_count} | Extraction: {pdf_preview.extraction_status}")
            if pdf_preview.rendered_page_images:
                render_inline_image(pdf_preview.rendered_page_images[0][1], caption="Page 1 Preview")
            else:
                st.text_area("PDF Native Text Preview", value=pdf_preview.combined_marked_text[:1800], height=220, disabled=True)

    with col_exp:
        st.markdown("**Ground-Truth Expected Information**")
        st.write(selected_case.get("expected_summary", ""))
        for fact in selected_case.get("expected_facts", []):
            st.markdown(f"- {fact}")
        if selected_case.get("expected_limitations"):
            st.caption("Known Source Limitations: " + "; ".join(selected_case["expected_limitations"]))

    rc1, rc2 = st.columns([1.4, 1])
    test_prompt_ver = rc1.selectbox(
        "Prompt Version for Test Execution",
        options=PROMPT_VERSION_ORDER,
        index=2,
        format_func=lambda v: get_prompt_spec(selected_case["input_type"], v)["label"],
        key="val_prompt_ver",
    )
    if rc2.button(f"Execute {test_id} via Gemini API", type="primary", width="stretch"):
        with st.spinner(f"Running {test_id} on {_get_effective_model()}..."):
            try:
                res = run_test_case(
                    test_id,
                    prompt_version=test_prompt_ver,
                    model_name=_get_effective_model(),
                    api_key=_get_effective_api_key(),
                    history_manager=hm,
                )
                st.session_state["active_analysis_id"] = res.analysis_id
                st.success(f"Executed {test_id} -> Analysis ID `{res.analysis_id}`. Complete manual verification below.")
                st.rerun()
            except (GeminiClientError, OutputValidationError, FileNotFoundError) as exc:
                st.error(f"Test execution failed: {exc}")

    st.divider()
    st.subheader("3. Manual Human Verification Workbench")
    st.caption(
        "Accuracy is calculated ONLY when a human reviewer marks extracted items against the original source. "
        "Generated AI outputs are never automatically marked correct."
    )

    all_analyses = hm.list_analyses(limit=200)
    if not all_analyses:
        st.info("No analysis runs stored yet. Execute a test case above or analyze an input first.")
        return

    analysis_choices = {
        f"{a.file_name} | {a.input_type.upper()} | {a.prompt_version} | {a.analysis_id}": a
        for a in all_analyses
    }
    default_idx = 0
    for idx, a in enumerate(all_analyses):
        v = hm.get_validation_for_analysis(a.analysis_id)
        if v and v.test_case_id == test_id:
            default_idx = idx
            break

    chosen_analysis_lbl = st.selectbox(
        "Select Analysis Run to Verify",
        options=list(analysis_choices.keys()),
        index=default_idx,
    )
    target_analysis = analysis_choices[chosen_analysis_lbl]
    existing_val = hm.get_validation_for_analysis(target_analysis.analysis_id)

    st.markdown(f"**AI Summary:** {target_analysis.summary}")

    verdicts: Dict[int, VerificationStatus] = {}
    if target_analysis.key_information:
        st.markdown("**Verify Each Extracted Item Against Original Source:**")
        for idx, item in enumerate(target_analysis.key_information):
            c_item, c_verdict = st.columns([2.5, 1])
            c_item.markdown(
                f"**{item.field}:** `{item.value or 'unknown'}`  \n"
                f"Ref: _{item.source_reference}_ | Qual. Confidence: `{item.confidence}`"
            )
            current_v = (
                existing_val.item_verdicts.get(idx, item.verification_status)
                if existing_val
                else item.verification_status
            )
            options_v: List[VerificationStatus] = ["unverified", "correct", "incorrect", "uncertain"]
            verdicts[idx] = c_verdict.selectbox(
                "Verdict",
                options=options_v,
                index=options_v.index(current_v),
                key=f"verdict_{target_analysis.analysis_id}_{idx}",
                label_visibility="collapsed",
            )
    else:
        st.warning("This analysis produced 0 key_information items.")

    with st.form(key=f"val_form_{target_analysis.analysis_id}"):
        linked_test_id = st.text_input(
            "Linked Case Study Test ID (optional)",
            value=(existing_val.test_case_id if existing_val and existing_val.test_case_id else test_id),
        )
        correctly_txt = st.text_area(
            "Correctly Extracted Details (one per line)",
            value="\n".join(existing_val.correctly_extracted) if existing_val else "",
            height=80,
        )
        missing_txt = st.text_area(
            "Missing Details (expected in source but omitted by AI, one per line)",
            value="\n".join(existing_val.missing_details) if existing_val else "",
            height=80,
        )
        incorrect_txt = st.text_area(
            "Incorrect Interpretations / Misread Facts (one per line)",
            value="\n".join(existing_val.incorrect_interpretations) if existing_val else "",
            height=80,
        )
        unsupported_txt = st.text_area(
            "Unsupported / Hallucinated Conclusions (one per line)",
            value="\n".join(existing_val.unsupported_conclusions) if existing_val else "",
            height=80,
        )
        reviewer_notes = st.text_area(
            "Reviewer Notes & Observations",
            value=existing_val.reviewer_notes if existing_val else "",
            height=80,
        )
        submitted = st.form_submit_button("Save Manual Validation Audit", type="primary")
        if submitted:
            record = ValidationRecord(
                validation_id=existing_val.validation_id if existing_val else uuid4().hex[:12],
                analysis_id=target_analysis.analysis_id,
                test_case_id=linked_test_id.strip() or None,
                file_name=target_analysis.file_name,
                input_type=target_analysis.input_type,
                expected_summary=str(selected_case.get("expected_summary", "")),
                expected_facts=list(selected_case.get("expected_facts", [])),
                item_verdicts=verdicts,
                correctly_extracted=[ln.strip() for ln in correctly_txt.splitlines() if ln.strip()],
                missing_details=[ln.strip() for ln in missing_txt.splitlines() if ln.strip()],
                incorrect_interpretations=[ln.strip() for ln in incorrect_txt.splitlines() if ln.strip()],
                unsupported_conclusions=[ln.strip() for ln in unsupported_txt.splitlines() if ln.strip()],
                reviewer_notes=reviewer_notes.strip(),
            )
            hm.save_validation(record)
            acc_display = f"{record.manual_accuracy_pct:.1f}%" if record.manual_accuracy_pct is not None else "Pending"
            st.success(f"Validation saved! Status: `{record.validation_status}` | Human-Verified Accuracy: `{acc_display}`")
            st.rerun()


# ----------------------------------------------------------------------
# Page 6: Export Center
# ----------------------------------------------------------------------
def _render_export_page(hm: HistoryManager) -> None:
    render_page_header(
        "Export Center",
        "Generate real JSON, CSV, 5-sheet styled Excel XLSX workbooks, and formatted PDF reports from actual stored analyses.",
        badges=["JSON", "CSV", "5-Sheet Excel XLSX", "ReportLab PDF"],
    )

    records = hm.list_analyses(limit=300)
    if not records:
        st.info("No analyses available to export yet. Run at least one analysis first.")
        return

    option_map = {
        f"{r.file_name} | {r.input_type.upper()} | {r.created_at} | {r.analysis_id}": r
        for r in records
    }
    selected_labels = st.multiselect(
        "Select Analyses to Include in Export",
        options=list(option_map.keys()),
        default=list(option_map.keys())[: min(5, len(option_map))],
    )

    if not selected_labels:
        st.warning("Select at least one analysis to generate exports.")
        return

    selected_results = [option_map[lbl] for lbl in selected_labels]
    validations = hm.list_validations()

    render_styled_table(
        pd.DataFrame(
            [
                {
                    "Analysis ID": r.analysis_id,
                    "File / Source": r.file_name,
                    "Modality": r.input_type,
                    "Detected Type": r.document_type,
                    "Key Items": len(r.key_information),
                    "Confidence (Qual.)": r.overall_confidence,
                }
                for r in selected_results
            ]
        )
    )

    ts_slug = datetime.now(timezone.utc).strftime("%Y%m%d_%H%M%S")
    json_bytes = export_multiple_json_bytes(selected_results)
    csv_bytes = export_analyses_csv_bytes(selected_results)
    xlsx_bytes = export_excel_workbook_bytes(selected_results, validations)
    pdf_bytes = export_pdf_report_bytes(selected_results, validations)

    d1, d2, d3, d4 = st.columns(4)
    blob_download_button(
        "Download JSON",
        data=json_bytes,
        file_name=f"multisense_export_{ts_slug}.json",
        mime="application/json",
        key="exp_center_json",
        container=d1,
    )
    blob_download_button(
        "Download CSV",
        data=csv_bytes,
        file_name=f"multisense_export_{ts_slug}.csv",
        mime="text/csv",
        key="exp_center_csv",
        container=d2,
    )
    blob_download_button(
        "Download Excel (.xlsx)",
        data=xlsx_bytes,
        file_name=f"multisense_workbook_{ts_slug}.xlsx",
        mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        key="exp_center_xlsx",
        container=d3,
    )
    blob_download_button(
        "Download PDF Report",
        data=pdf_bytes,
        file_name=f"multisense_report_{ts_slug}.pdf",
        mime="application/pdf",
        key="exp_center_pdf",
        container=d4,
    )

    st.divider()
    settings = get_settings()
    st.subheader("Workspace `exports/` Folder Management")
    s1, s2 = st.columns(2)
    if s1.button("Save All 4 Formats to `exports/` Folder", width="stretch"):
        p_json = save_export_file(f"multisense_export_{ts_slug}.json", json_bytes, settings.exports_dir)
        p_csv = save_export_file(f"multisense_export_{ts_slug}.csv", csv_bytes, settings.exports_dir)
        p_xlsx = save_export_file(f"multisense_workbook_{ts_slug}.xlsx", xlsx_bytes, settings.exports_dir)
        p_pdf = save_export_file(f"multisense_report_{ts_slug}.pdf", pdf_bytes, settings.exports_dir)
        st.success(f"Saved 4 files into `{settings.exports_dir}`:\n- {p_json.name}\n- {p_csv.name}\n- {p_xlsx.name}\n- {p_pdf.name}")

    if s2.button("Delete Saved Files in `exports/` Folder", width="stretch"):
        removed = 0
        for p in settings.exports_dir.iterdir():
            if p.is_file() and p.name != ".gitkeep":
                p.unlink(missing_ok=True)
                removed += 1
        st.info(f"Removed {removed} generated file(s) from `exports/`.")


# ----------------------------------------------------------------------
# Page 7: About & Limitations
# ----------------------------------------------------------------------
def _render_about_page() -> None:
    render_page_header(
        "About MultiSense AI, Privacy & Limitations",
        "Transparent documentation of data handling, security practices, multimodal AI failure modes, and academic scope.",
    )

    st.warning(
        "**Important Caution:** Never upload confidential personal, banking, medical, government ID, or "
        "proprietary documents without explicit authorization. Always verify extracted facts against the original source."
    )

    c1, c2 = st.columns(2)
    with c1:
        st.markdown(
            """
            ### Privacy, Security & Data Lifecycle
            - **API Data Transmission:** Uploaded images, text passages, and extracted PDF text/page images are sent over HTTPS to Google's Gemini API for inference. Providers may process or retain data under their applicable API terms and policies — MultiSense AI never claims data is zero-retention or completely private.
            - **API Key Hygiene:** API credentials are read via `python-dotenv` from `.env` (or held ephemerally in `st.session_state` memory). Keys are masked in the UI (`••••XXXX`), sanitized from exception strings, and excluded from Git via `.gitignore`.
            - **Temporary File Handling:** Uploaded buffers are validated in memory without permanently saving source files to disk (`RETAIN_UPLOADED_FILES=false` by default).
            - **Local Storage:** Structured JSON outputs, timestamps, and human validation audits are saved locally in SQLite (`database/multisense.db`), which can be cleared anytime from **Results & History**.
            """
        )

    with c2:
        st.markdown(
            """
            ### Technical & Multimodal AI Limitations
            - **AI Hallucinations & Inferences:** Even with strict prompting, LLMs can misread characters or infer unstated facts. Explicit facts and AI interpretations are separated for auditability, and human verification is mandatory.
            - **Qualitative Confidence:** Labels (`high`, `medium`, `low`, `unknown`) reflect qualitative model self-assessment — they are **not** calibrated statistical accuracy probabilities.
            - **OCR & Handwriting Limits:** Local Tesseract OCR may be unavailable on machines without the system binary, and both Tesseract and vision models degrade on cursive handwriting, smudges, glare, or heavy blur.
            - **Complex Layouts & Tables:** Multi-column academic PDFs, merged table cells, or dense charts/diagrams can lead to column-order shuffling or numeric misattribution.
            - **Long Documents:** PDFs exceeding the visual render cap (`MAX_PDF_PAGES_FOR_IMAGES=12`) rely primarily on PyMuPDF native text for later pages and may require chunked analysis.
            """
        )

    st.divider()
    st.markdown(
        """
        ### API Key & Deployment Setup Guide (Local & Vercel)
        1. **Security note:** `.env` is intentionally listed in `.gitignore` and `.env.example` stays empty so live Gemini keys are never pushed to GitHub.
        2. **Local setup:** Copy `.env.example` to `.env`, add `GEMINI_API_KEY=...` from [Google AI Studio](https://aistudio.google.com/apikey), keep `GEMINI_MODEL=gemini-3.5-flash-lite`, and run `streamlit run app.py`.
        3. **Vercel / Cloud hosting:** Set `GEMINI_API_KEY` as a Sensitive/Encrypted Environment Variable in Vercel Project Settings (or enter a temporary **Session API Key** in the sidebar without saving to disk). File uploads and exports use pinned WebSocket & client-side Blob transfers for multi-instance stability.
        """
    )


def _render_workspace_topbar() -> None:
    """Compact persistent top bar on internal workspace pages for one-click navigation."""
    cols = st.columns([1.15, 1.05, 1.05, 1.15, 1.05, 1.0, 0.9])
    cols[0].button("← Landing Home", width="stretch", key="top_go_home", on_click=_navigate, args=("Home",))
    cols[1].button("Dashboard", width="stretch", key="top_go_dash", on_click=_navigate, args=("Dashboard",))
    cols[2].button("Analyze Input", width="stretch", key="top_go_an", on_click=_navigate, args=("Analyze Input",))
    cols[3].button("Prompt Lab", width="stretch", key="top_go_pl", on_click=_navigate, args=("Prompt Laboratory",))
    cols[4].button("Validation", width="stretch", key="top_go_val", on_click=_navigate, args=("Validation & Testing",))
    cols[5].button("Exports", width="stretch", key="top_go_exp", on_click=_navigate, args=("Export Center",))
    t_lbl = "☀️ Light" if st.session_state.get("theme_mode") == "Dark" else "🌙 Dark"
    cols[6].button(t_lbl, width="stretch", key="top_toggle_theme", on_click=_toggle_theme)


def main() -> None:
    st.set_page_config(
        page_title="MultiSense AI — Multimodal Understanding System",
        page_icon="🔍",
        layout="wide",
        initial_sidebar_state="collapsed",
    )
    _init_session_state()
    _apply_query_params()
    hm = HistoryManager()
    selected_page = _render_sidebar(hm)
    apply_theme(st.session_state["theme_mode"])

    if selected_page == "Home":
        render_landing_page(
            theme_mode=st.session_state["theme_mode"],
            effective_model=_get_effective_model(),
            navigate_cb=_navigate,
            toggle_theme_cb=_toggle_theme,
        )
        return

    _render_workspace_topbar()

    if selected_page == "Dashboard":
        render_dashboard_page(hm, _get_effective_model(), _navigate)
    elif selected_page == "Analyze Input":
        _render_analyze_page(hm)
    elif selected_page == "Results & History":
        _render_results_history_page(hm)
    elif selected_page == "Prompt Laboratory":
        render_prompt_lab_page(hm, _get_effective_api_key(), _get_effective_model())
    elif selected_page == "Validation & Testing":
        _render_validation_page(hm)
    elif selected_page == "Export Center":
        _render_export_page(hm)
    elif selected_page == "About & Limitations":
        _render_about_page()


if __name__ == "__main__":
    main()
