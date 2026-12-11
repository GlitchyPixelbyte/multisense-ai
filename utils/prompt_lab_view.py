"""Interactive Advanced Prompt Engineering Lab UI for MultiSense AI."""

from __future__ import annotations

import hashlib
import html
from pathlib import Path
from typing import Any, Callable, Dict, List, Optional

import pandas as pd
import streamlit as st

from config.settings import (
    SUPPORTED_DOCUMENT_EXTENSIONS,
    SUPPORTED_IMAGE_EXTENSIONS,
    SUPPORTED_TEXT_EXTENSIONS,
    get_settings,
)
from utils.cloud_io import render_inline_image, ws_file_uploader
from modules.document_processor import DocumentValidationError, ProcessedDocument, process_pdf_bytes, process_pdf_file
from modules.gemini_client import GeminiClientError, process_input
from modules.history_manager import HistoryManager
from modules.image_processor import ImageValidationError, ProcessedImage, process_image_bytes, process_image_file
from modules.output_validator import OutputValidationError
from modules.prompt_manager import (
    PROMPT_VERSION_ORDER,
    build_prompt,
    get_prompt_comparison_matrix,
    get_prompt_spec,
)
from modules.prompt_optimizer import (
    PROMPT_TECHNIQUES,
    PROMPT_TECHNIQUES_BY_ID,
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
    AnalysisResult,
    InputPromptAudit,
    InputType,
    MergedPromptPayload,
    PromptComparisonEntry,
    PromptSuggestionItem,
    TechniqueSuggestionGroup,
)
from modules.text_processor import ProcessedText, TextValidationError, process_text_bytes, process_text_file, process_text_input
from utils.ui_theme import render_page_header, render_privacy_banner, render_styled_table

STARTER_PROMPTS: Dict[InputType, str] = {
    "image": (
        "Examine the uploaded image carefully. Summarise what it shows, extract visible text, "
        "dates, numbers, and names, and list any unclear or unreadable regions."
    ),
    "text": (
        "Read the uploaded text carefully. Summarise the main subject, extract key facts, entities, "
        "dates, and numbers, and highlight any contradictions or missing details."
    ),
    "document": (
        "Analyse the uploaded PDF document. Identify its purpose, summarise key sections, extract "
        "important dates, tables, amounts, and entities with page numbers, and note any incomplete extraction."
    ),
}


def _init_lab_state() -> None:
    defaults: Dict[str, Any] = {
        "plab_input_type": "image",
        "plab_input_signature": "",
        "plab_original_prompt": STARTER_PROMPTS["image"],
        "plab_current_editor": STARTER_PROMPTS["image"],
        "plab_improved_prompt": "",
        "plab_custom_prompt": "",
        "plab_audit": None,
        "plab_mode": "workspace",  # workspace | manual_suggestions | manual_editor | quick_mode
        "plab_manual_techs": [],
        "plab_custom_tech_text": "",
        "plab_manual_groups": [],
        "plab_manual_selected_ids": set(),
        "plab_quick_groups": [],
        "plab_quick_selected_ids": set(),
        "plab_custom_instructions": "",
        "plab_merge_meta": None,
        "plab_exec_runs": {},
        "plab_show_copy_improved": False,
        "plab_confirm_reset": False,
    }
    for k, v in defaults.items():
        if k not in st.session_state:
            st.session_state[k] = v


def _reset_optimization_state(keep_prompts: bool = True) -> None:
    """Clear audit, suggestions, and executions cleanly when input changes or user resets."""
    st.session_state["plab_audit"] = None
    st.session_state["plab_mode"] = "workspace"
    st.session_state["plab_manual_techs"] = []
    st.session_state["plab_manual_groups"] = []
    st.session_state["plab_manual_selected_ids"] = set()
    st.session_state["plab_quick_groups"] = []
    st.session_state["plab_quick_selected_ids"] = set()
    st.session_state["plab_merge_meta"] = None
    st.session_state["plab_exec_runs"] = {}
    st.session_state["plab_show_copy_improved"] = False
    st.session_state["plab_confirm_reset"] = False

    for key in list(st.session_state.keys()):
        if key.startswith(("plab_man_chk_", "plab_q_chk_", "plab_tech_chk_")):
            st.session_state[key] = False

    if not keep_prompts:
        itype = st.session_state.get("plab_input_type", "image")
        starter = STARTER_PROMPTS.get(itype, STARTER_PROMPTS["text"])
        st.session_state["plab_original_prompt"] = starter
        st.session_state["plab_current_editor"] = starter
        st.session_state["plab_improved_prompt"] = ""
        st.session_state["plab_custom_prompt"] = ""
        st.session_state["plab_custom_instructions"] = ""
        st.session_state["plab_custom_tech_text"] = ""


def _reset_improved_to_original_cb() -> None:
    st.session_state["plab_improved_prompt"] = st.session_state.get("plab_original_prompt", "")
    st.session_state["plab_merge_meta"] = None


def _copy_improved_to_custom_cb() -> None:
    st.session_state["plab_custom_prompt"] = st.session_state.get("plab_improved_prompt", "")
    st.session_state["plab_mode"] = "manual_editor"


def _restore_custom_to_original_cb() -> None:
    st.session_state["plab_custom_prompt"] = st.session_state.get("plab_original_prompt", "")


def _cancel_manual_suggestions_cb() -> None:
    """Strict Cancel behavior: unselect all, clear selections, preserve original prompt & input, open manual editor."""
    st.session_state["plab_manual_selected_ids"] = set()
    st.session_state["plab_manual_techs"] = []
    for key in list(st.session_state.keys()):
        if key.startswith(("plab_man_chk_", "plab_tech_chk_")):
            st.session_state[key] = False

    if not str(st.session_state.get("plab_custom_prompt") or "").strip():
        st.session_state["plab_custom_prompt"] = st.session_state.get("plab_original_prompt", "")
    st.session_state["plab_mode"] = "manual_editor"


def _compute_payload_signature(input_type: InputType, payload: Any) -> str:
    if payload is None:
        return ""
    if input_type == "image" and isinstance(payload, ProcessedImage):
        digest = hashlib.sha1(payload.image_bytes).hexdigest()[:12]
        return f"img:{payload.file_name}:{digest}"
    if input_type == "text" and isinstance(payload, ProcessedText):
        digest = hashlib.sha1(payload.raw_text.encode("utf-8")).hexdigest()[:12]
        return f"txt:{payload.file_name}:{digest}"
    if input_type == "document" and isinstance(payload, ProcessedDocument):
        digest = hashlib.sha1(payload.combined_marked_text.encode("utf-8")).hexdigest()[:12]
        return f"doc:{payload.file_name}:{payload.page_count}:{digest}"
    return f"{input_type}:unknown"


def _sync_checkbox_set(checkbox_key: str, target_set_key: str, item_id: str) -> None:
    target = set(st.session_state.get(target_set_key, set()))
    if st.session_state.get(checkbox_key, False):
        target.add(item_id)
    else:
        target.discard(item_id)
    st.session_state[target_set_key] = target


def _set_bulk_suggestions(
    groups: List[TechniqueSuggestionGroup],
    checkbox_prefix: str,
    target_set_key: str,
    select: bool,
    only_technique: Optional[str] = None,
) -> None:
    current = set(st.session_state.get(target_set_key, set()))
    for grp in groups:
        if only_technique is not None and grp.technique != only_technique:
            continue
        for sug in grp.suggestions:
            st.session_state[f"{checkbox_prefix}{sug.suggestion_id}"] = select
            if select:
                current.add(sug.suggestion_id)
            else:
                current.discard(sug.suggestion_id)
    st.session_state[target_set_key] = current


def _render_suggestion_cards(
    groups: List[TechniqueSuggestionGroup],
    checkbox_prefix: str,
    target_set_key: str,
    allow_category_bulk: bool = True,
    use_tabs: bool = False,
) -> None:
    """Render selectable suggestion cards cleanly across Manual or Quick Mode."""
    selected_ids: set[str] = set(st.session_state.get(target_set_key, set()))

    def _render_group_body(grp: TechniqueSuggestionGroup, g_idx: int) -> None:
        if allow_category_bulk:
            b1, b2, b3 = st.columns([1, 1, 2])
            b1.button(
                "Select All in Category",
                key=f"{checkbox_prefix}cat_all_{g_idx}",
                width="stretch",
                on_click=_set_bulk_suggestions,
                args=(groups, checkbox_prefix, target_set_key, True, grp.technique),
            )
            b2.button(
                "Deselect Category",
                key=f"{checkbox_prefix}cat_none_{g_idx}",
                width="stretch",
                on_click=_set_bulk_suggestions,
                args=(groups, checkbox_prefix, target_set_key, False, grp.technique),
            )
            cat_count = sum(1 for s in grp.suggestions if s.suggestion_id in selected_ids)
            b3.caption(f"Selected in {grp.technique}: {cat_count} / {len(grp.suggestions)}")

        c_left, c_right = st.columns(2)
        for idx, sug in enumerate(grp.suggestions):
            col = c_left if idx % 2 == 0 else c_right
            chk_key = f"{checkbox_prefix}{sug.suggestion_id}"
            is_checked = sug.suggestion_id in selected_ids
            if chk_key not in st.session_state:
                st.session_state[chk_key] = is_checked

            card_cls = "ms-sug-card ms-sug-card--selected" if is_checked else "ms-sug-card"
            with col:
                st.markdown(
                    f"""
                    <div class="{card_cls}">
                        <div class="ms-float-tag">{html.escape(sug.technique)}</div>
                        <div class="ms-sug-title">{html.escape(sug.title)}</div>
                        <div class="ms-sug-mod"><strong>Modification:</strong> {html.escape(sug.prompt_modification)}</div>
                        <div class="ms-sug-meta"><strong>Why useful:</strong> {html.escape(sug.why_useful)}</div>
                        <div class="ms-sug-meta" style="margin-top:0.35rem;"><strong>Example:</strong> <code>{html.escape(sug.example_instruction)}</code></div>
                    </div>
                    """,
                    unsafe_allow_html=True,
                )
                st.checkbox(
                    f"Select: {sug.title}",
                    key=chk_key,
                    on_change=_sync_checkbox_set,
                    args=(chk_key, target_set_key, sug.suggestion_id),
                )

    if use_tabs and len(groups) > 1:
        tab_labels = []
        for grp in groups:
            cnt = sum(1 for s in grp.suggestions if s.suggestion_id in selected_ids)
            short_lbl = grp.technique.replace(" Prompting", "")
            tab_labels.append(f"{short_lbl} ({cnt}/{len(grp.suggestions)})")
        tabs = st.tabs(tab_labels)
        for tab, (g_idx, grp) in zip(tabs, enumerate(groups)):
            with tab:
                _render_group_body(grp, g_idx)
    else:
        for g_idx, grp in enumerate(groups):
            cnt = sum(1 for s in grp.suggestions if s.suggestion_id in selected_ids)
            with st.expander(f"{grp.technique} — {len(grp.suggestions)} Suggestions ({cnt} selected)", expanded=True):
                _render_group_body(grp, g_idx)


def _gather_selected_suggestions(
    groups: List[TechniqueSuggestionGroup],
    selected_ids: set[str],
) -> List[PromptSuggestionItem]:
    chosen: List[PromptSuggestionItem] = []
    for grp in groups:
        for sug in grp.suggestions:
            if sug.suggestion_id in selected_ids:
                chosen.append(sug)
    return chosen


def _render_input_loader() -> tuple[InputType, Any, str]:
    """Step 1: Upload or select Image, Text, or PDF Document and preview it."""
    st.subheader("Step 1 · Upload or Select Input Information")
    modality = st.radio(
        "Input Type",
        options=["image", "text", "document"],
        horizontal=True,
        format_func=lambda m: {"image": "Image (PNG/JPG/WEBP)", "text": "Text / .TXT", "document": "PDF Document"}[m],
        key="plab_modality_selector",
    )

    if modality != st.session_state.get("plab_input_type"):
        st.session_state["plab_input_type"] = modality
        starter = STARTER_PROMPTS[modality]  # type: ignore[index]
        st.session_state["plab_original_prompt"] = starter
        st.session_state["plab_current_editor"] = starter
        st.session_state["plab_input_signature"] = ""
        _reset_optimization_state(keep_prompts=True)

    payload: Any = None
    source_name = ""

    if modality == "image":
        src_mode = st.radio(
            "Image Source",
            options=["Upload Image", "Use Sample Image"],
            horizontal=True,
            key="plab_img_src_mode",
        )
        if src_mode == "Upload Image":
            up = ws_file_uploader(
                "Upload an image to analyze and optimize prompts for",
                type=list(SUPPORTED_IMAGE_EXTENSIONS),
                key="plab_img_up",
                max_size_mb=get_settings().max_file_size_mb,
            )
            if up:
                try:
                    payload = process_image_bytes(up.getvalue(), up.name)
                    source_name = up.name
                except ImageValidationError as exc:
                    st.error(str(exc))
        else:
            sample = st.selectbox(
                "Choose Sample Image",
                options=[
                    "sample_inputs/images/test1_clear_notice_photo.png",
                    "sample_inputs/images/test2_receipt_blurry.jpg",
                ],
                key="plab_img_sample",
            )
            p = Path(sample)
            if p.exists():
                payload = process_image_file(p)
                source_name = p.name

        if isinstance(payload, ProcessedImage):
            c_img, c_meta = st.columns([1, 1.4])
            render_inline_image(
                payload.image_bytes,
                caption=f"{payload.file_name} ({payload.width}x{payload.height}px)",
                container=c_img,
            )
            with c_meta:
                st.markdown(f"**Diagnostics:** `{payload.diagnostics_summary}`")
                if payload.quality_issues:
                    for issue in payload.quality_issues:
                        st.warning(issue)
                if payload.ocr_result and payload.ocr_result.text:
                    st.text_area("Local OCR Excerpt", value=payload.ocr_result.text[:800], height=110, disabled=True)

    elif modality == "text":
        src_mode = st.radio(
            "Text Source",
            options=["Paste / Enter Text", "Upload .TXT File", "Use Sample Memo"],
            horizontal=True,
            key="plab_txt_src_mode",
        )
        if src_mode == "Paste / Enter Text":
            txt_val = st.text_area(
                "Enter or paste text",
                height=160,
                placeholder="Paste any memo, report, article, or transcript...",
                key="plab_txt_manual",
            )
            if txt_val.strip():
                try:
                    payload = process_text_input(txt_val, file_name="prompt_lab_manual.txt")
                    source_name = payload.file_name
                except TextValidationError as exc:
                    st.error(str(exc))
        elif src_mode == "Upload .TXT File":
            up = ws_file_uploader(
                "Upload a .txt file",
                type=list(SUPPORTED_TEXT_EXTENSIONS),
                key="plab_txt_up",
                max_size_mb=get_settings().max_text_size_mb,
            )
            if up:
                try:
                    payload = process_text_bytes(up.getvalue(), up.name)
                    source_name = up.name
                except TextValidationError as exc:
                    st.error(str(exc))
        else:
            p = Path("sample_inputs/text/test3_project_memo.txt")
            if p.exists():
                payload = process_text_file(p)
                source_name = p.name

        if isinstance(payload, ProcessedText):
            st.caption(payload.diagnostics_summary)
            st.text_area("Uploaded Text Preview", value=payload.raw_text[:2000], height=140, disabled=True, key="plab_txt_prev")

    else:
        src_mode = st.radio(
            "PDF Source",
            options=["Upload PDF", "Use Sample PDF"],
            horizontal=True,
            key="plab_doc_src_mode",
        )
        if src_mode == "Upload PDF":
            up = ws_file_uploader(
                "Upload a PDF document",
                type=list(SUPPORTED_DOCUMENT_EXTENSIONS),
                key="plab_doc_up",
                max_size_mb=get_settings().max_file_size_mb,
            )
            if up:
                try:
                    payload = process_pdf_bytes(up.getvalue(), up.name)
                    source_name = up.name
                except DocumentValidationError as exc:
                    st.error(str(exc))
        else:
            sample = st.selectbox(
                "Choose Sample PDF",
                options=[
                    "sample_inputs/documents/test4_academic_schedule.pdf",
                    "sample_inputs/documents/test5_scanned_invoice.pdf",
                ],
                key="plab_doc_sample",
            )
            p = Path(sample)
            if p.exists():
                payload = process_pdf_file(p)
                source_name = p.name

        if isinstance(payload, ProcessedDocument):
            st.caption(payload.diagnostics_summary)
            for w in payload.extraction_warnings:
                st.warning(w)
            c_pdf1, c_pdf2 = st.columns([1, 1.4])
            if payload.rendered_page_images:
                render_inline_image(payload.rendered_page_images[0][1], caption="Page 1 Preview", container=c_pdf1)
            else:
                c_pdf1.info("Digital text PDF — page text extracted directly via PyMuPDF.")
            c_pdf2.text_area(
                "Extracted PDF Content Preview",
                value=payload.combined_marked_text[:2000],
                height=160,
                disabled=True,
                key="plab_doc_prev",
            )

    new_sig = _compute_payload_signature(modality, payload)  # type: ignore[arg-type]
    if new_sig != st.session_state.get("plab_input_signature", ""):
        st.session_state["plab_input_signature"] = new_sig
        _reset_optimization_state(keep_prompts=True)

    return modality, payload, source_name  # type: ignore[return-value]


def _render_audit_summary(audit: InputPromptAudit) -> None:
    st.success("Input & Prompt Audit Complete — Manual Suggestion Mode and Quick Mode are now unlocked.")
    with st.expander("Input & Current Prompt Diagnostic Summary", expanded=True):
        st.markdown(f"**Detected Input:** `{audit.detected_input_type}` — {audit.subject_and_purpose}")
        a1, a2 = st.columns(2)
        with a1:
            st.markdown("**What the Uploaded Input Contains:**")
            for item in audit.content_highlights:
                st.markdown(f"- {item}")
            st.markdown("**What Your Current Prompt Does Well:**")
            for item in audit.current_prompt_strengths or ["Provides basic extraction intent."]:
                st.markdown(f"- {item}")
        with a2:
            st.markdown("**What the Current Prompt Is Missing / Weaknesses:**")
            gaps = (
                audit.prompt_weaknesses
                + audit.missing_context
                + audit.unclear_instructions
                + audit.missing_extraction_requirements
                + audit.output_formatting_issues
            )
            for item in gaps or ["No critical weaknesses flagged."]:
                st.markdown(f"- {item}")
            st.markdown("**Opportunities to Improve Accuracy:**")
            for item in audit.accuracy_improvement_opportunities:
                st.markdown(f"- {item}")
        if audit.recommended_techniques:
            st.caption("Recommended Techniques: " + ", ".join(audit.recommended_techniques))


def _render_manual_suggestion_workspace(
    modality: InputType,
    payload: Any,
    audit: InputPromptAudit,
    api_key: str,
    model_name: str,
) -> None:
    st.subheader("Step 3A · Manual Suggestion Mode (Select Prompting Techniques)")
    st.caption(
        "Choose one or more prompting techniques below (or enter your own custom technique), generate 4 concrete "
        "suggestions per technique, select the ones you want, and apply them—or click Cancel to return directly to manual editing."
    )

    selected_tech_ids: List[str] = []
    t_cols = st.columns(3)
    for idx, tech in enumerate(PROMPT_TECHNIQUES):
        col = t_cols[idx % 3]
        chk_key = f"plab_tech_chk_{tech['id']}"
        with col:
            checked = st.checkbox(
                tech["name"],
                key=chk_key,
                help=tech["tooltip"],
            )
            st.caption(f"{tech['short_explanation']} Purpose: {tech['purpose']}")
            with st.expander("Mini Example", expanded=False):
                st.code(tech["example"], language="text")
            if checked:
                selected_tech_ids.append(tech["id"])

    st.session_state["plab_manual_techs"] = selected_tech_ids

    custom_tech_text = ""
    if "custom_technique" in selected_tech_ids:
        custom_tech_text = st.text_area(
            "Describe Your Custom Prompting Technique",
            key="plab_custom_tech_text",
            height=90,
            placeholder="e.g., Chain-of-Verification: draft extracted claims, generate verification questions against source pages, then keep only verified items.",
        )

    b_gen, b_cancel = st.columns([2, 1])
    if b_gen.button(
        "Generate 4 Context-Aware Suggestions per Selected Technique",
        type="primary",
        width="stretch",
        key="btn_gen_manual_sug",
    ):
        if not selected_tech_ids:
            st.warning("Select at least one prompting technique above (or use the Custom Prompting Area below).")
        else:
            st.markdown('<span class="ms-ai-pulse">Generating input-grounded suggestions with Gemini...</span>', unsafe_allow_html=True)
            with st.spinner(f"Generating 4 suggestions per selected technique using {model_name}..."):
                try:
                    groups = generate_manual_suggestions(
                        input_type=modality,
                        processed_payload=payload,
                        current_prompt=st.session_state["plab_original_prompt"],
                        selected_technique_ids=selected_tech_ids,
                        custom_technique_text=custom_tech_text,
                        audit_summary=audit,
                        model_name=model_name,
                        api_key=api_key,
                    )
                    st.session_state["plab_manual_groups"] = groups
                    st.session_state["plab_manual_selected_ids"] = set()
                    for k in list(st.session_state.keys()):
                        if k.startswith("plab_man_chk_"):
                            st.session_state[k] = False
                    st.rerun()
                except (PromptOptimizationError, GeminiClientError, OutputValidationError) as exc:
                    st.error(f"Suggestion generation failed: {exc}")

    b_cancel.button(
        "Cancel & Edit Manually",
        width="stretch",
        key="btn_cancel_manual_top",
        on_click=_cancel_manual_suggestions_cb,
    )

    manual_groups: List[TechniqueSuggestionGroup] = st.session_state.get("plab_manual_groups", [])
    if manual_groups:
        total_sugs = sum(len(g.suggestions) for g in manual_groups)
        selected_ids: set[str] = set(st.session_state.get("plab_manual_selected_ids", set()))
        st.markdown(f"#### Selectable Suggestions ({len(selected_ids)} / {total_sugs} selected)")

        g1, g2, g3, g4 = st.columns(4)
        g1.button(
            "Select All",
            width="stretch",
            key="btn_man_sel_all",
            on_click=_set_bulk_suggestions,
            args=(manual_groups, "plab_man_chk_", "plab_manual_selected_ids", True, None),
        )
        g2.button(
            "Deselect All",
            width="stretch",
            key="btn_man_desel_all",
            on_click=_set_bulk_suggestions,
            args=(manual_groups, "plab_man_chk_", "plab_manual_selected_ids", False, None),
        )
        apply_clicked = g3.button(
            "Apply Selected Suggestions",
            type="primary",
            width="stretch",
            key="btn_man_apply",
        )
        g4.button(
            "Cancel",
            width="stretch",
            key="btn_man_cancel_bottom",
            on_click=_cancel_manual_suggestions_cb,
        )

        _render_suggestion_cards(
            manual_groups,
            checkbox_prefix="plab_man_chk_",
            target_set_key="plab_manual_selected_ids",
            allow_category_bulk=True,
            use_tabs=False,
        )

        if apply_clicked:
            chosen = _gather_selected_suggestions(manual_groups, selected_ids)
            custom_extra = st.session_state.get("plab_custom_instructions", "")
            if not chosen and not str(custom_extra).strip():
                st.warning("Select at least one suggestion card or add custom instructions below before applying.")
            else:
                with st.spinner("Synthesizing selected improvements into an improved prompt..."):
                    try:
                        merged = merge_prompt_improvements(
                            original_prompt=st.session_state["plab_original_prompt"],
                            selected_suggestions=chosen,
                            custom_instructions=str(custom_extra),
                            input_type=modality,
                            model_name=model_name,
                            api_key=api_key,
                        )
                        st.session_state["plab_improved_prompt"] = merged.improved_prompt
                        st.session_state["plab_merge_meta"] = merged
                        st.success("Applied selected improvements into the Improved Prompt editor below.")
                    except (PromptOptimizationError, GeminiClientError, OutputValidationError) as exc:
                        st.error(f"Could not merge prompt improvements: {exc}")

    # D. Custom Prompting Area (always available even without selecting predefined techniques)
    st.divider()
    st.markdown("#### Custom Prompting Area (Optional Additional Instructions / Constraints / Examples)")
    st.text_area(
        "Write custom instructions, constraints, context, or few-shot examples to combine or apply directly",
        key="plab_custom_instructions",
        height=115,
        placeholder="e.g., Prioritize GSTIN and subtotal checks; output 'unknown (smudged)' if digits are blurry.",
    )
    if st.button("Apply Custom Instructions to Original Prompt", key="btn_apply_custom_only"):
        chosen = _gather_selected_suggestions(
            manual_groups,
            set(st.session_state.get("plab_manual_selected_ids", set())),
        )
        with st.spinner("Merging custom instructions with Gemini..."):
            try:
                merged = merge_prompt_improvements(
                    original_prompt=st.session_state["plab_original_prompt"],
                    selected_suggestions=chosen,
                    custom_instructions=st.session_state.get("plab_custom_instructions", ""),
                    input_type=modality,
                    model_name=model_name,
                    api_key=api_key,
                )
                st.session_state["plab_improved_prompt"] = merged.improved_prompt
                st.session_state["plab_merge_meta"] = merged
                st.success("Updated Improved Prompt with your custom instructions.")
            except (PromptOptimizationError, GeminiClientError, OutputValidationError) as exc:
                st.error(str(exc))


def _render_quick_mode_workspace(
    modality: InputType,
    payload: Any,
    audit: InputPromptAudit,
    api_key: str,
    model_name: str,
) -> None:
    st.subheader("Step 3B · Quick Mode – AI Prompt Optimisation (28 Input-Grounded Suggestions)")
    st.caption(
        "Automatically generates 4 distinct suggestions across all 7 required prompting techniques "
        "(28 total), tailored to your uploaded content and current prompt."
    )

    quick_groups: List[TechniqueSuggestionGroup] = st.session_state.get("plab_quick_groups", [])
    if not quick_groups:
        st.info("Click below to generate all 28 category-organized prompt improvements via Gemini.")
        if st.button("Generate All 28 Quick Mode Suggestions", type="primary", width="stretch", key="btn_gen_quick_28"):
            with st.spinner(f"Generating 28 suggestions across 7 techniques with {model_name}..."):
                try:
                    groups = generate_quick_mode_suggestions(
                        input_type=modality,
                        processed_payload=payload,
                        current_prompt=st.session_state["plab_original_prompt"],
                        audit_summary=audit,
                        model_name=model_name,
                        api_key=api_key,
                    )
                    st.session_state["plab_quick_groups"] = groups
                    st.session_state["plab_quick_selected_ids"] = set()
                    st.rerun()
                except (PromptOptimizationError, GeminiClientError, OutputValidationError) as exc:
                    st.error(f"Quick Mode generation failed: {exc}")
        return

    total_count = sum(len(g.suggestions) for g in quick_groups)
    selected_ids: set[str] = set(st.session_state.get("plab_quick_selected_ids", set()))

    q_top1, q_top2, q_top3, q_top4 = st.columns([1, 1, 1.3, 1])
    q_top1.button(
        f"Select All {total_count}",
        width="stretch",
        key="btn_quick_all",
        on_click=_set_bulk_suggestions,
        args=(quick_groups, "plab_q_chk_", "plab_quick_selected_ids", True, None),
    )
    q_top2.button(
        "Deselect All",
        width="stretch",
        key="btn_quick_none",
        on_click=_set_bulk_suggestions,
        args=(quick_groups, "plab_q_chk_", "plab_quick_selected_ids", False, None),
    )
    apply_quick = q_top3.button(
        "Apply Selected Improvements",
        type="primary",
        width="stretch",
        key="btn_quick_apply",
    )
    if q_top4.button("Regenerate 28", width="stretch", key="btn_quick_regen"):
        st.session_state["plab_quick_groups"] = []
        st.session_state["plab_quick_selected_ids"] = set()
        for k in list(st.session_state.keys()):
            if k.startswith("plab_q_chk_"):
                st.session_state[k] = False
        st.rerun()

    st.caption(f"**Selection Counter:** {len(selected_ids)} / {total_count} suggestions selected across {len(quick_groups)} categories.")

    view_style = st.radio(
        "Quick Mode Layout",
        options=["Tabs by Technique", "Expandable Sections"],
        horizontal=True,
        key="plab_quick_layout",
    )
    _render_suggestion_cards(
        quick_groups,
        checkbox_prefix="plab_q_chk_",
        target_set_key="plab_quick_selected_ids",
        allow_category_bulk=True,
        use_tabs=(view_style == "Tabs by Technique"),
    )

    if apply_quick:
        chosen = _gather_selected_suggestions(quick_groups, selected_ids)
        if not chosen:
            st.warning("Select at least one suggestion across any of the 7 categories first.")
        else:
            with st.spinner("Intelligently merging selected improvements (deduplicating & preserving original intent)..."):
                try:
                    merged = merge_prompt_improvements(
                        original_prompt=st.session_state["plab_original_prompt"],
                        selected_suggestions=chosen,
                        custom_instructions=st.session_state.get("plab_custom_instructions", ""),
                        input_type=modality,
                        model_name=model_name,
                        api_key=api_key,
                    )
                    st.session_state["plab_improved_prompt"] = merged.improved_prompt
                    st.session_state["plab_merge_meta"] = merged
                    st.success("Applied selected Quick Mode improvements! Inspect and edit the Improved Prompt below.")
                except (PromptOptimizationError, GeminiClientError, OutputValidationError) as exc:
                    st.error(f"Could not apply improvements: {exc}")


def _render_prompt_editors_and_comparison(
    modality: InputType,
    payload: Any,
    hm: HistoryManager,
    api_key: str,
    model_name: str,
) -> None:
    st.divider()
    st.subheader("Step 4 · Improved & Custom Prompt Workspace + Version Comparison")

    orig_prompt = st.session_state.get("plab_original_prompt", "")
    improved_prompt = st.session_state.get("plab_improved_prompt", "")
    merge_meta: Optional[MergedPromptPayload] = st.session_state.get("plab_merge_meta")

    if merge_meta:
        with st.expander("Merge Summary (Applied Techniques & Deduplication Rationale)", expanded=False):
            st.write(merge_meta.merge_rationale)
            if merge_meta.applied_techniques:
                st.markdown("**Techniques Applied:** " + ", ".join(merge_meta.applied_techniques))
            if merge_meta.output_format_changes:
                st.markdown("**Output Format Changes:** " + "; ".join(merge_meta.output_format_changes))

    col_imp, col_cust = st.columns(2)
    with col_imp:
        st.markdown("#### Improved Prompt (Inspect & Edit)")
        edited_improved = st.text_area(
            "Improved Prompt Editor",
            height=220,
            key="plab_improved_prompt",
            placeholder="Apply suggestions from Manual Mode or Quick Mode to populate the Improved Prompt...",
        )

        ib1, ib2, ib3, ib4 = st.columns(4)
        if ib1.button("Copy Prompt", width="stretch", key="btn_copy_imp", disabled=not bool(edited_improved.strip())):
            st.session_state["plab_show_copy_improved"] = not st.session_state.get("plab_show_copy_improved", False)
        ib2.button(
            "Reset to Original",
            width="stretch",
            key="btn_reset_imp",
            disabled=not bool(edited_improved.strip()),
            on_click=_reset_improved_to_original_cb,
        )
        ib3.button(
            "Edit Manually",
            width="stretch",
            key="btn_edit_man_imp",
            disabled=not bool(edited_improved.strip()),
            on_click=_copy_improved_to_custom_cb,
        )
        run_imp = ib4.button(
            "Run Improved",
            type="primary",
            width="stretch",
            key="btn_run_imp_only",
            disabled=not bool(edited_improved.strip()) or payload is None,
        )

        if st.session_state.get("plab_show_copy_improved") and edited_improved.strip():
            st.caption("Use the copy button in the top-right corner of the code box:")
            st.code(edited_improved, language="markdown")

        if run_imp and payload is not None:
            with st.spinner(f"Executing Improved Prompt against uploaded {modality}..."):
                try:
                    res = run_prompt_against_input(
                        input_type=modality,
                        processed_payload=payload,
                        prompt_text=edited_improved,
                        prompt_version_tag="improved_prompt",
                        prompt_label="Improved Prompt",
                        model_name=model_name,
                        api_key=api_key,
                    )
                    hm.save_analysis(res)
                    runs = dict(st.session_state.get("plab_exec_runs", {}))
                    runs["Improved Prompt"] = res
                    st.session_state["plab_exec_runs"] = runs
                    st.success(f"Improved Prompt executed ({res.processing_time_ms} ms).")
                except (PromptOptimizationError, GeminiClientError, OutputValidationError) as exc:
                    st.error(f"Execution failed: {exc}")

    with col_cust:
        st.markdown("#### Custom Prompt (Direct Manual Authoring)")
        if not str(st.session_state.get("plab_custom_prompt") or "").strip():
            st.session_state["plab_custom_prompt"] = orig_prompt
        edited_custom = st.text_area(
            "Custom Prompt Editor",
            height=220,
            key="plab_custom_prompt",
            placeholder="Write or refine your custom prompt directly here...",
        )
        cb1, cb2 = st.columns(2)
        cb1.button(
            "Restore Original Into Custom",
            width="stretch",
            key="btn_cust_restore",
            on_click=_restore_custom_to_original_cb,
        )
        run_cust = cb2.button(
            "Run Custom Prompt",
            type="secondary",
            width="stretch",
            key="btn_run_cust_only",
            disabled=not bool(str(edited_custom).strip()) or payload is None,
        )
        if run_cust and payload is not None:
            with st.spinner(f"Executing Custom Prompt against uploaded {modality}..."):
                try:
                    res = run_prompt_against_input(
                        input_type=modality,
                        processed_payload=payload,
                        prompt_text=str(edited_custom),
                        prompt_version_tag="custom_prompt",
                        prompt_label="Custom Prompt",
                        model_name=model_name,
                        api_key=api_key,
                    )
                    hm.save_analysis(res)
                    runs = dict(st.session_state.get("plab_exec_runs", {}))
                    runs["Custom Prompt"] = res
                    st.session_state["plab_exec_runs"] = runs
                    st.success(f"Custom Prompt executed ({res.processing_time_ms} ms).")
                except (PromptOptimizationError, GeminiClientError, OutputValidationError) as exc:
                    st.error(f"Execution failed: {exc}")

    # Side-by-Side Structural Prompt Diff
    st.markdown("#### Side-by-Side Prompt Structure Comparison")
    version_rows: List[Dict[str, Any]] = []
    prompts_map: Dict[str, str] = {"Original Prompt": orig_prompt}
    if edited_improved.strip():
        prompts_map["Improved Prompt"] = edited_improved
    if str(edited_custom).strip() and str(edited_custom).strip() != orig_prompt.strip():
        prompts_map["Custom Prompt"] = str(edited_custom)

    for vname, ptext in prompts_map.items():
        diff_info = compute_prompt_diff_summary(orig_prompt, ptext)
        techniques_txt = (
            ", ".join(merge_meta.applied_techniques)
            if vname == "Improved Prompt" and merge_meta and merge_meta.applied_techniques
            else ("Manual / Custom" if vname == "Custom Prompt" else "Baseline")
        )
        fmt_changes = (
            "; ".join(merge_meta.output_format_changes)
            if vname == "Improved Prompt" and merge_meta and merge_meta.output_format_changes
            else "Matches base JSON output contract"
        )
        version_rows.append(
            {
                "Version": vname,
                "Characters": diff_info["candidate_chars"],
                "Words": diff_info["candidate_words"],
                "Techniques Used": techniques_txt,
                "Added Instructions (Lines)": len(diff_info["added_lines"]),
                "Modified/Removed Lines": len(diff_info["removed_or_modified_lines"]),
                "Output Format Changes": fmt_changes,
            }
        )
    render_styled_table(pd.DataFrame(version_rows))

    if edited_improved.strip():
        diff_imp = compute_prompt_diff_summary(orig_prompt, edited_improved)
        with st.expander("View Added / Modified Prompt Lines (Original vs. Improved)", expanded=False):
            d1, d2 = st.columns(2)
            with d1:
                st.markdown("**Added Instructions:**")
                for ln in diff_imp["added_lines"] or ["None"]:
                    st.markdown(f"+ {ln}")
            with d2:
                st.markdown("**Modified / Removed Baseline Lines:**")
                for ln in diff_imp["removed_or_modified_lines"] or ["None"]:
                    st.markdown(f"- {ln}")

    # Run Prompt Versions Against Same Input
    st.markdown("#### Step 5 · Run Prompt Versions Against the Same Input & Compare Results")
    r_col1, r_col2 = st.columns([1.2, 1])
    if r_col1.button(
        "Run Original Prompt",
        width="stretch",
        key="btn_run_orig",
        disabled=not bool(orig_prompt.strip()) or payload is None,
    ):
        with st.spinner(f"Running Original Prompt on {model_name}..."):
            try:
                res = run_prompt_against_input(
                    input_type=modality,
                    processed_payload=payload,
                    prompt_text=orig_prompt,
                    prompt_version_tag="original_prompt",
                    prompt_label="Original Prompt",
                    model_name=model_name,
                    api_key=api_key,
                )
                hm.save_analysis(res)
                runs = dict(st.session_state.get("plab_exec_runs", {}))
                runs["Original Prompt"] = res
                st.session_state["plab_exec_runs"] = runs
            except (PromptOptimizationError, GeminiClientError, OutputValidationError) as exc:
                st.error(str(exc))

    if r_col2.button(
        "Run All Available Prompt Versions Side-by-Side",
        type="primary",
        width="stretch",
        key="btn_run_all_versions",
        disabled=payload is None or len(prompts_map) < 2,
    ):
        runs = dict(st.session_state.get("plab_exec_runs", {}))
        progress = st.progress(0.0, text="Running prompt comparison...")
        for idx, (vlabel, ptext) in enumerate(prompts_map.items(), start=1):
            progress.progress((idx - 1) / len(prompts_map), text=f"Running {vlabel}...")
            try:
                res = run_prompt_against_input(
                    input_type=modality,
                    processed_payload=payload,
                    prompt_text=ptext,
                    prompt_version_tag=vlabel.lower().replace(" ", "_"),
                    prompt_label=vlabel,
                    model_name=model_name,
                    api_key=api_key,
                )
                hm.save_analysis(res)
                runs[vlabel] = res
            except (PromptOptimizationError, GeminiClientError, OutputValidationError) as exc:
                st.error(f"{vlabel} failed: {exc}")
                break
        progress.progress(1.0, text="Done.")
        st.session_state["plab_exec_runs"] = runs

    exec_runs: Dict[str, AnalysisResult] = st.session_state.get("plab_exec_runs", {})
    if exec_runs:
        comp = compare_execution_outputs(exec_runs)
        st.info(comp["accuracy_notice"])
        render_styled_table(pd.DataFrame(comp["metrics_table"]))
        for diff_line in comp["extraction_diffs"]:
            st.caption(f"Extraction Delta: {diff_line}")

        res_cols = st.columns(len(exec_runs))
        for col, (lbl, res) in zip(res_cols, exec_runs.items()):
            with col:
                st.markdown(f"##### {lbl}")
                st.caption(f"Latency: {res.processing_time_ms} ms | Qual. Confidence: {res.overall_confidence}")
                st.markdown("**Summary:**")
                st.write(res.summary)
                st.markdown("**Extracted Fields:**")
                if res.key_information:
                    render_styled_table(
                        pd.DataFrame(
                            [
                                {
                                    "Field": k.field,
                                    "Value": k.value or "unknown",
                                    "Ref": k.source_reference or "-",
                                }
                                for k in res.key_information
                            ]
                        ),
                        max_height_px=240,
                    )
                with st.expander("Missing Info, Uncertainties & JSON"):
                    st.write(
                        {
                            "missing_information": res.missing_information,
                            "uncertainties": res.uncertainties,
                            "potential_inconsistencies": res.potential_inconsistencies,
                        }
                    )
                    st.code(res.model_dump_json(indent=2), language="json")


def _render_preset_v1_v2_v3_tab(hm: HistoryManager, api_key: str, model_name: str) -> None:
    """Preserve original V1 Basic / V2 Improved / V3 Advanced preset lab."""
    lab_modality = st.selectbox(
        "Select Modality",
        options=["image", "text", "document"],
        format_func=lambda m: {"image": "Image Analysis", "text": "Text Analysis", "document": "Document (PDF) Analysis"}[m],
        key="preset_lab_mod",
    )

    st.subheader("Theoretical Prompt Design Matrix (Design Criteria — Not Execution Output)")
    render_styled_table(pd.DataFrame(get_prompt_comparison_matrix(lab_modality)))  # type: ignore[arg-type]

    st.subheader("Inspect Preset Templates (V1 Basic / V2 Improved / V3 Advanced)")
    inspect_ver = st.radio(
        "Select Version to Inspect",
        options=PROMPT_VERSION_ORDER,
        horizontal=True,
        format_func=lambda v: get_prompt_spec(lab_modality, v)["label"],  # type: ignore[arg-type]
        key="preset_inspect_ver",
    )
    rendered_preview = build_prompt(
        input_type=lab_modality,  # type: ignore[arg-type]
        version=inspect_ver,
        user_context="[Optional user instructions inserted here]",
        analysis_mode="[Selected analysis mode]",
        diagnostics_summary="[Automated image/text/PDF quality diagnostics]",
        ocr_excerpt="[Optional Tesseract OCR excerpt]",
    )
    st.code(rendered_preview, language="markdown")

    st.divider()
    st.subheader("Run Preset V1, V2, and V3 Side-by-Side on Sample or Uploaded Input")
    payload_for_lab: Any = None
    source_name = ""

    if lab_modality == "image":
        src_choice = st.radio(
            "Comparison Input",
            options=["Sample Clear Notice Photo", "Sample Blurry Receipt", "Upload Custom Image"],
            horizontal=True,
            key="lab_img_src",
        )
        if src_choice == "Sample Clear Notice Photo":
            p = Path("sample_inputs/images/test1_clear_notice_photo.png")
            payload_for_lab = process_image_file(p)
            source_name = p.name
            render_inline_image(str(p), width=420)
        elif src_choice == "Sample Blurry Receipt":
            p = Path("sample_inputs/images/test2_receipt_blurry.jpg")
            payload_for_lab = process_image_file(p)
            source_name = p.name
            render_inline_image(str(p), width=360)
        else:
            up = ws_file_uploader(
                "Upload image for 3-version comparison",
                type=list(SUPPORTED_IMAGE_EXTENSIONS),
                key="lab_img_up",
                max_size_mb=get_settings().max_file_size_mb,
            )
            if up:
                try:
                    payload_for_lab = process_image_bytes(up.getvalue(), up.name)
                    source_name = up.name
                    render_inline_image(up.getvalue(), width=400)
                except ImageValidationError as exc:
                    st.error(str(exc))
    elif lab_modality == "text":
        src_choice = st.radio(
            "Comparison Input",
            options=["Sample Project Memo", "Custom Text"],
            horizontal=True,
            key="lab_txt_src",
        )
        if src_choice == "Sample Project Memo":
            p = Path("sample_inputs/text/test3_project_memo.txt")
            payload_for_lab = process_text_file(p)
            source_name = p.name
            st.text_area("Sample Text", value=payload_for_lab.raw_text, height=140, disabled=True)
        else:
            custom_txt = st.text_area("Enter text to test across V1, V2, and V3", height=140, key="lab_txt_custom")
            if custom_txt.strip():
                payload_for_lab = process_text_input(custom_txt, file_name="prompt_lab_text.txt")
                source_name = "prompt_lab_text.txt"
    else:
        src_choice = st.radio(
            "Comparison Input",
            options=["Sample Digital PDF", "Sample Scanned PDF", "Upload Custom PDF"],
            horizontal=True,
            key="lab_doc_src",
        )
        if src_choice == "Sample Digital PDF":
            p = Path("sample_inputs/documents/test4_academic_schedule.pdf")
            payload_for_lab = process_pdf_file(p)
            source_name = p.name
        elif src_choice == "Sample Scanned PDF":
            p = Path("sample_inputs/documents/test5_scanned_invoice.pdf")
            payload_for_lab = process_pdf_file(p)
            source_name = p.name
        else:
            up = ws_file_uploader(
                "Upload PDF for 3-version comparison",
                type=["pdf"],
                key="lab_doc_up",
                max_size_mb=get_settings().max_file_size_mb,
            )
            if up:
                try:
                    payload_for_lab = process_pdf_bytes(up.getvalue(), up.name)
                    source_name = up.name
                except DocumentValidationError as exc:
                    st.error(str(exc))

    lab_instructions = st.text_input(
        "Optional Shared Context for All 3 Prompts",
        placeholder="e.g., Extract dates, amounts, and flag unreadable regions.",
        key="lab_shared_ctx",
    )

    if st.button("Run Same Input Through V1, V2, and V3", type="primary", width="stretch"):
        if payload_for_lab is None:
            st.warning("Provide or select a valid input before running the 3-prompt comparison.")
            return

        entries: List[PromptComparisonEntry] = []
        progress = st.progress(0.0, text="Starting prompt comparison...")
        failed = False

        for idx, ver in enumerate(PROMPT_VERSION_ORDER, start=1):
            spec = get_prompt_spec(lab_modality, ver)  # type: ignore[arg-type]
            progress.progress((idx - 1) / 3, text=f"Executing {spec['label']}...")
            try:
                res = process_input(
                    input_type=lab_modality,  # type: ignore[arg-type]
                    payload=payload_for_lab,
                    prompt_version=ver,
                    analysis_mode="Prompt Lab Comparison",
                    user_context=lab_instructions,
                    model_name=model_name,
                    api_key=api_key,
                )
                hm.save_analysis(res)
                rendered_p = build_prompt(
                    input_type=lab_modality,  # type: ignore[arg-type]
                    version=ver,
                    user_context=lab_instructions,
                    analysis_mode="Prompt Lab Comparison",
                )
                entries.append(
                    PromptComparisonEntry(
                        prompt_version=ver,
                        prompt_label=spec["label"],
                        model_used=res.model_used,
                        processing_time_ms=res.processing_time_ms,
                        prompt_text=rendered_p,
                        result=res,
                    )
                )
            except (GeminiClientError, OutputValidationError) as exc:
                st.error(f"{spec['label']} failed: {exc}")
                failed = True
                break

        progress.progress(1.0, text="Comparison finished.")
        if not failed and entries:
            hm.save_prompt_comparison(
                input_type=lab_modality,
                source_name=source_name,
                model_used=entries[0].model_used,
                entries=entries,
            )
            st.session_state["last_comparison"] = entries
            st.success("Executed all 3 prompt versions and stored results in SQLite.")

    active_entries: Optional[List[PromptComparisonEntry]] = st.session_state.get("last_comparison")
    saved_comparisons = hm.list_prompt_comparisons(limit=10)
    if saved_comparisons:
        comp_options = {
            f"{c['created_at']} | {c['input_type'].upper()} | {c['source_name']} ({c['model_used']})": c["entries"]
            for c in saved_comparisons
        }
        chosen_comp = st.selectbox("Saved Live Prompt Comparisons", options=list(comp_options.keys()))
        active_entries = comp_options[chosen_comp]

    if active_entries:
        st.subheader("Actual Executed Prompt Comparison Metrics")
        summary_rows = []
        for entry in active_entries:
            r = entry.result
            refs_populated = sum(
                1 for k in r.key_information if k.source_reference and k.source_reference.lower() != "unspecified"
            )
            summary_rows.append(
                {
                    "Prompt Version": entry.prompt_label,
                    "Model": entry.model_used,
                    "Latency (ms)": entry.processing_time_ms,
                    "Key Info Items": len(r.key_information),
                    "Items With Source Ref": refs_populated,
                    "Explicit Facts": len(r.explicit_facts),
                    "AI Interpretations": len(r.ai_interpretations),
                    "Inconsistencies": len(r.potential_inconsistencies),
                    "Uncertainties": len(r.uncertainties),
                    "Limitations": len(r.limitations),
                    "Qual. Confidence": r.overall_confidence,
                }
            )
        render_styled_table(pd.DataFrame(summary_rows))


def render_prompt_lab_page(
    hm: HistoryManager,
    api_key: str,
    model_name: str,
) -> None:
    """Render the complete Advanced Prompt Engineering Lab."""
    _init_lab_state()

    render_page_header(
        "Advanced Prompt Engineering Laboratory",
        "Upload actual inputs, diagnose prompt weaknesses with Gemini, unlock Manual (9 techniques) or Quick Mode (28 suggestions), customize, run, and compare.",
        badges=["Input-Grounded Audit", "Manual Mode (9 Techniques)", "Quick Mode (28 Suggestions)", "Live Execution Diff"],
    )
    render_privacy_banner()

    tab_opt, tab_presets = st.tabs(
        ["Interactive Prompt Optimisation Lab", "Preset V1 / V2 / V3 Templates & Matrix"]
    )

    with tab_opt:
        modality, payload, _source_name = _render_input_loader()
        st.divider()

        st.subheader("Step 2 · Current Prompt Editor & Input Analysis")
        col_ed, col_help = st.columns([2, 1])
        with col_ed:
            current_prompt = st.text_area(
                "Original / Current Prompt",
                height=165,
                key="plab_current_editor",
                help="Edit your initial prompt before analyzing, or keep the default starter prompt.",
            )
            st.session_state["plab_original_prompt"] = current_prompt
        with col_help:
            st.markdown(
                """
                <div class="ms-section-box">
                    <strong>Optimisation Workflow:</strong><br/>
                    1. Upload or select an input.<br/>
                    2. Inspect/edit your current prompt.<br/>
                    3. Click <em>Analyse Input &amp; Suggest Improvements</em>.<br/>
                    4. Choose <strong>Manual Suggestion Mode</strong> or <strong>Quick Mode</strong>.<br/>
                    5. Customize, run, and compare outputs.
                </div>
                """,
                unsafe_allow_html=True,
            )

        audit: Optional[InputPromptAudit] = st.session_state.get("plab_audit")
        unlocked = audit is not None

        b1, b2, b3, b4 = st.columns([1.45, 1.15, 1.3, 0.9])
        if b1.button("Analyse Input & Suggest Improvements", type="primary", width="stretch", key="btn_analyse_prompt_input"):
            if payload is None:
                st.warning("Upload an image/PDF or enter/select text in Step 1 before analyzing.")
            elif not str(current_prompt).strip():
                st.warning("Your current prompt is empty. Enter an initial prompt in Step 2 first.")
            else:
                st.markdown('<span class="ms-ai-pulse">Auditing uploaded content & current prompt with Gemini...</span>', unsafe_allow_html=True)
                with st.spinner(f"Running input-grounded prompt audit with {model_name}..."):
                    try:
                        new_audit = analyze_input_and_prompt(
                            input_type=modality,
                            processed_payload=payload,
                            current_prompt=str(current_prompt),
                            model_name=model_name,
                            api_key=api_key,
                        )
                        st.session_state["plab_audit"] = new_audit
                        st.rerun()
                    except (PromptOptimizationError, GeminiClientError, OutputValidationError) as exc:
                        st.error(f"Input & prompt analysis failed: {exc}")

        if b2.button(
            "Manual Suggestion Mode",
            width="stretch",
            key="btn_unlock_manual",
            disabled=not unlocked,
            help="Unlocked after analysing the uploaded input." if not unlocked else "Pick from 9 prompting techniques.",
        ):
            st.session_state["plab_mode"] = "manual_suggestions"
            st.rerun()

        if b3.button(
            "Quick Mode – AI Prompt Optimisation",
            width="stretch",
            key="btn_unlock_quick",
            disabled=not unlocked,
            help="Unlocked after analysing the uploaded input." if not unlocked else "Generate 28 suggestions across 7 techniques.",
        ):
            st.session_state["plab_mode"] = "quick_mode"
            st.rerun()

        with b4:
            if st.button("Clear / Reset", width="stretch", key="btn_plab_reset_trigger"):
                st.session_state["plab_confirm_reset"] = not st.session_state.get("plab_confirm_reset", False)

        if st.session_state.get("plab_confirm_reset"):
            rc1, rc2 = st.columns([2, 1])
            rc1.warning("Confirm reset? This clears the audit, suggestions, and prompt edits back to defaults.")
            rc2.button(
                "Confirm Full Reset",
                type="primary",
                width="stretch",
                key="btn_plab_reset_confirm",
                on_click=_reset_optimization_state,
                kwargs={"keep_prompts": False},
            )

        if not unlocked:
            st.caption("Run **Analyse Input & Suggest Improvements** to unlock **Manual Suggestion Mode** and **Quick Mode – AI Prompt Optimisation**.")
        else:
            _render_audit_summary(audit)

        active_mode = st.session_state.get("plab_mode", "workspace")
        if unlocked and active_mode == "manual_suggestions":
            st.divider()
            _render_manual_suggestion_workspace(modality, payload, audit, api_key, model_name)
        elif unlocked and active_mode == "quick_mode":
            st.divider()
            _render_quick_mode_workspace(modality, payload, audit, api_key, model_name)
        elif active_mode == "manual_editor":
            st.info("Returned to direct manual prompt editing. Your original prompt and uploaded input were preserved, and no suggestions were auto-applied.")

        _render_prompt_editors_and_comparison(modality, payload, hm, api_key, model_name)

    with tab_presets:
        _render_preset_v1_v2_v3_tab(hm, api_key, model_name)
