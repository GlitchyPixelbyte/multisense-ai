"""Cinematic Hero Dashboard, Floating Capability Deck, and Interactive Carousel."""

from __future__ import annotations

import html
from typing import Any, Callable, Dict, List, Optional

import altair as alt
import pandas as pd
import streamlit as st
import streamlit.components.v1 as components

from modules.history_manager import HistoryManager
from utils.ui_theme import render_metric_card, render_styled_table


def _build_carousel_items(stats: Dict[str, Any]) -> List[Dict[str, Any]]:
    """Build real interactive carousel cards from core tools + actual recent SQLite runs."""
    items: List[Dict[str, Any]] = [
        {
            "tag": "MODALITY 01 · VISION",
            "title": "Image Intelligence Studio",
            "desc": "Inspect PNG, JPG, JPEG & WEBP files with Pillow sharpness diagnostics, optional Tesseract OCR, and Gemini Vision.",
            "meta": f"{stats['images_processed']} image(s) processed so far",
            "cta": "Launch Image Analyzer",
            "nav_args": ("Analyze Input", "Image Analyzer", None),
        },
        {
            "tag": "MODALITY 02 · DISCOURSE",
            "title": "Text & Contradiction Auditor",
            "desc": "Tag paragraphs automatically, extract named entities, dates, and figures, and surface cross-paragraph contradictions.",
            "meta": f"{stats['text_processed']} text input(s) processed so far",
            "cta": "Launch Text Analyzer",
            "nav_args": ("Analyze Input", "Text Analyzer", None),
        },
        {
            "tag": "MODALITY 03 · HYBRID PDF",
            "title": "PDF & Scanned Document Engine",
            "desc": "Extract page-anchored text via PyMuPDF, detect scanned pages automatically, and render PNG fallbacks for Gemini Vision.",
            "meta": f"{stats['documents_processed']} document(s) processed so far",
            "cta": "Launch Document Analyzer",
            "nav_args": ("Analyze Input", "Document Analyzer", None),
        },
        {
            "tag": "WORKFLOW 04 · OPTIMISATION",
            "title": "Advanced Prompt Engineering Lab",
            "desc": "Audit real inputs with Gemini, unlock 9 Manual techniques or 28 Quick Mode suggestions, customize, and run side-by-side.",
            "meta": "Input-grounded V1 / V2 / V3 + Custom optimization",
            "cta": "Open Prompt Engineering Lab",
            "nav_args": ("Prompt Laboratory", None, None),
        },
        {
            "tag": "WORKFLOW 05 · VERIFICATION",
            "title": "Case Study 9 Validation Centre",
            "desc": "Benchmark 5 sample fixtures against ground truth and record human-verified item verdicts without auto-scoring.",
            "meta": "Human-in-the-loop audit & accuracy tracking",
            "cta": "Open Validation Centre",
            "nav_args": ("Validation & Testing", None, None),
        },
    ]

    for recent in stats.get("recent_activity", [])[:4]:
        items.append(
            {
                "tag": f"RECENT RUN · {str(recent['input_type']).upper()}",
                "title": str(recent["file_name"]),
                "desc": (
                    f"Detected type: {recent['document_type']} | "
                    f"Prompt: {recent['prompt_version']} | Model: {recent['model_used']}"
                ),
                "meta": (
                    f"Confidence (Qual.): {recent['overall_confidence']} · "
                    f"Latency: {recent['processing_time_ms']} ms"
                ),
                "cta": "Inspect Result Details",
                "nav_args": ("Results & History", None, recent["analysis_id"]),
            }
        )
    return items


def _carousel_step(delta: int, total: int) -> None:
    if total <= 0:
        st.session_state["carousel_index"] = 0
        return
    current = int(st.session_state.get("carousel_index", 0))
    st.session_state["carousel_index"] = (current + delta) % total


def _carousel_set(index: int) -> None:
    st.session_state["carousel_index"] = index


def _inject_carousel_keyboard_and_swipe_bridge() -> None:
    """Enable optional keyboard ArrowLeft/ArrowRight and swipe gestures on the carousel."""
    components.html(
        """
        <script>
        (function() {
            try {
                const doc = window.parent.document;
                if (doc.__msCarouselBound) return;
                doc.__msCarouselBound = true;

                function clickCarouselBtn(textMatch) {
                    const buttons = doc.querySelectorAll('button');
                    for (const btn of buttons) {
                        if (btn.innerText && btn.innerText.includes(textMatch) && !btn.disabled) {
                            btn.click();
                            return true;
                        }
                    }
                    return false;
                }

                doc.addEventListener('keydown', function(e) {
                    const tag = (doc.activeElement && doc.activeElement.tagName || '').toLowerCase();
                    if (tag === 'input' || tag === 'textarea' || tag === 'select' || (doc.activeElement && doc.activeElement.isContentEditable)) {
                        return;
                    }
                    if (e.key === 'ArrowLeft') {
                        clickCarouselBtn('Prev Slide');
                    } else if (e.key === 'ArrowRight') {
                        clickCarouselBtn('Next Slide');
                    }
                });

                let startX = null;
                doc.addEventListener('touchstart', function(e) {
                    if (e.touches && e.touches.length === 1) startX = e.touches[0].clientX;
                }, { passive: true });
                doc.addEventListener('touchend', function(e) {
                    if (startX === null || !e.changedTouches || !e.changedTouches.length) return;
                    const dx = e.changedTouches[0].clientX - startX;
                    startX = null;
                    if (Math.abs(dx) > 65) {
                        if (dx > 0) clickCarouselBtn('Prev Slide');
                        else clickCarouselBtn('Next Slide');
                    }
                }, { passive: true });
            } catch (err) {
                // Safe no-op if parent DOM access is restricted
            }
        })();
        </script>
        """,
        height=0,
    )


def render_dashboard_page(
    hm: HistoryManager,
    effective_model: str,
    navigate_cb: Callable[..., None],
) -> None:
    """Render the redesigned cinematic hero, floating deck, carousel, and real SQLite metrics."""
    stats = hm.get_dashboard_stats()

    # A. Cinematic Hero Banner with subtle animated mesh & architectural grid
    st.markdown(
        f"""
        <section class="ms-cinema-hero" aria-label="MultiSense AI Overview">
            <div class="ms-cinema-grid"></div>
            <div class="ms-cinema-content">
                <div class="ms-eyebrow">
                    MULTISENSE AI · MODEL: {html.escape(effective_model)} · {stats['total_analyses']} RECORDED RUNS
                </div>
                <h1 class="ms-cinema-title">
                    Multimodal Intelligence Across Images, Text &amp; Documents
                </h1>
                <p class="ms-cinema-lead">
                    Extract source-grounded structured facts, audit visual and PDF quality limitations, optimize prompts
                    with AI-guided techniques, and validate every claim against original sources.
                </p>
            </div>
        </section>
        """,
        unsafe_allow_html=True,
    )

    # Floating Overlapping Capability Cards
    st.markdown('<div class="ms-float-deck">', unsafe_allow_html=True)
    f_cols = st.columns(4)
    float_specs = [
        (
            "01 · VISION",
            "Image Analysis",
            "Sharpness & lighting checks, optional OCR, and multimodal extraction.",
            "Open Image Studio",
            ("Analyze Input", "Image Analyzer", None),
            "primary",
        ),
        (
            "02 · DISCOURSE",
            "Text Analysis",
            "Paragraph citations, entity tagging, and contradiction detection.",
            "Open Text Studio",
            ("Analyze Input", "Text Analyzer", None),
            "secondary",
        ),
        (
            "03 · DOCUMENTS",
            "Document Analysis",
            "PyMuPDF page extraction plus rendered scanned-page fallback.",
            "Open PDF Studio",
            ("Analyze Input", "Document Analyzer", None),
            "secondary",
        ),
        (
            "04 · OPTIMISATION",
            "Prompt Engineering",
            "Audit inputs, select 9 manual techniques or 28 Quick improvements.",
            "Open Prompt Lab",
            ("Prompt Laboratory", None, None),
            "secondary",
        ),
    ]
    for col, (tag, title, desc, btn_lbl, nav_args, btn_type) in zip(f_cols, float_specs):
        with col:
            st.markdown(
                f"""
                <div class="ms-float-card">
                    <div class="ms-float-tag">{html.escape(tag)}</div>
                    <div class="ms-float-title">{html.escape(title)}</div>
                    <div class="ms-float-desc">{html.escape(desc)}</div>
                </div>
                """,
                unsafe_allow_html=True,
            )
            st.button(
                btn_lbl,
                type=btn_type,  # type: ignore[arg-type]
                width="stretch",
                key=f"hero_float_{tag}",
                on_click=navigate_cb,
                args=nav_args,
            )
    st.markdown("</div>", unsafe_allow_html=True)

    st.divider()

    # B. Interactive Horizontal Carousel (Tools + Recent Analyses)
    carousel_items = _build_carousel_items(stats)
    total = len(carousel_items)
    if "carousel_index" not in st.session_state:
        st.session_state["carousel_index"] = 0
    active_idx = int(st.session_state["carousel_index"]) % total

    c_head1, c_head2 = st.columns([2.2, 1])
    with c_head1:
        st.subheader("Interactive Workspace & Recent Runs Carousel")
        st.caption("Navigate with Previous / Next controls, pagination indicators, swipe gestures, or keyboard Left / Right arrows.")
    with c_head2:
        nav_c1, nav_c2, nav_c3 = st.columns([1, 1.1, 1])
        nav_c1.button(
            "← Prev Slide",
            key="carousel_prev_btn",
            width="stretch",
            on_click=_carousel_step,
            args=(-1, total),
        )
        nav_c2.markdown(
            f"<div style='text-align:center; padding-top:0.45rem; font-weight:600;'>{active_idx + 1} / {total}</div>",
            unsafe_allow_html=True,
        )
        nav_c3.button(
            "Next Slide →",
            key="carousel_next_btn",
            width="stretch",
            on_click=_carousel_step,
            args=(1, total),
        )

    prev_idx = (active_idx - 1) % total
    next_idx = (active_idx + 1) % total
    stage_cols = st.columns([1, 1.35, 1])

    for slot_col, item_idx, is_center in (
        (stage_cols[0], prev_idx, False),
        (stage_cols[1], active_idx, True),
        (stage_cols[2], next_idx, False),
    ):
        item = carousel_items[item_idx]
        card_cls = "ms-carousel-card ms-carousel-card--active" if is_center else "ms-carousel-card ms-carousel-card--side"
        with slot_col:
            st.markdown(
                f"""
                <div class="{card_cls}">
                    <div class="ms-float-tag">{html.escape(item['tag'])}</div>
                    <div class="ms-float-title">{html.escape(item['title'])}</div>
                    <div class="ms-float-desc" style="margin-bottom:0.55rem;">{html.escape(item['desc'])}</div>
                    <div class="ms-metric-foot">{html.escape(item['meta'])}</div>
                </div>
                """,
                unsafe_allow_html=True,
            )
            st.button(
                item["cta"] if is_center else f"Select: {item['title'][:22]}",
                type="primary" if is_center else "secondary",
                width="stretch",
                key=f"car_action_{'center' if is_center else item_idx}_{item_idx}",
                on_click=navigate_cb if is_center else _carousel_set,
                args=item["nav_args"] if is_center else (item_idx,),
            )

    # Visual Dot Strip + Clickable Pagination Controls
    dots_html = "".join(
        f"<span class='ms-dot {'ms-dot--active' if i == active_idx else ''}'></span>"
        for i in range(total)
    )
    st.markdown(f"<div class='ms-dot-bar'>{dots_html}</div>", unsafe_allow_html=True)

    dot_cols = st.columns(total)
    for idx, dcol in enumerate(dot_cols):
        dcol.button(
            f"• {idx + 1}" if idx == active_idx else str(idx + 1),
            type="primary" if idx == active_idx else "secondary",
            width="stretch",
            key=f"car_dot_{idx}",
            on_click=_carousel_set,
            args=(idx,),
        )

    _inject_carousel_keyboard_and_swipe_bridge()
    st.divider()

    # C. Real Telemetry Metrics & Distribution
    m1, m2, m3, m4 = st.columns(4)
    with m1:
        render_metric_card("Total Analyses", stats["total_analyses"], "Calculated from SQLite history")
    with m2:
        render_metric_card("Images Processed", stats["images_processed"], "PNG, JPG, JPEG, WEBP")
    with m3:
        render_metric_card("Documents Processed", stats["documents_processed"], "Digital & scanned PDFs")
    with m4:
        render_metric_card("Text Inputs Processed", stats["text_processed"], "Manual text & .TXT files")

    col_left, col_right = st.columns([1.15, 1.35])
    with col_left:
        st.subheader("Input Format Distribution")
        dist = stats["input_distribution"]
        if stats["total_analyses"] == 0:
            st.info("No analyses recorded yet. Run an analysis or execute a Case Study test case to populate real statistics.")
        else:
            dist_df = pd.DataFrame(
                [
                    {"Input Type": "Image", "Count": dist["image"]},
                    {"Input Type": "Text", "Count": dist["text"]},
                    {"Input Type": "Document (PDF)", "Count": dist["document"]},
                ]
            )
            is_dark = st.session_state.get("theme_mode") == "Dark"
            axis_label_color = "#E2E8F0" if is_dark else "#0F172A"
            grid_color = "#263656" if is_dark else "#E2E8F0"
            chart = (
                alt.Chart(dist_df)
                .mark_bar(cornerRadiusTopLeft=6, cornerRadiusTopRight=6)
                .encode(
                    x=alt.X("Input Type:N", sort=None, title="Modality"),
                    y=alt.Y("Count:Q", title="Analyses Count", axis=alt.Axis(tickMinStep=1)),
                    color=alt.Color("Input Type:N", legend=None),
                    tooltip=["Input Type", "Count"],
                )
                .properties(height=250)
                .configure(background="transparent")
                .configure_view(strokeOpacity=0)
                .configure_axis(
                    labelColor=axis_label_color,
                    titleColor=axis_label_color,
                    domainColor=grid_color,
                    gridColor=grid_color,
                )
            )
            st.altair_chart(chart, width="stretch")

    with col_right:
        st.subheader("Recent Processing Activity")
        recent = stats["recent_activity"]
        if not recent:
            st.info("Recent activity log will appear here after your first analysis run.")
        else:
            recent_df = pd.DataFrame(recent)[
                [
                    "analysis_id",
                    "created_at",
                    "input_type",
                    "file_name",
                    "document_type",
                    "overall_confidence",
                    "processing_time_ms",
                ]
            ]
            recent_df.columns = [
                "ID",
                "Timestamp (UTC)",
                "Modality",
                "Source",
                "Detected Type",
                "Confidence (Qual.)",
                "Latency (ms)",
            ]
            render_styled_table(recent_df, max_height_px=270)

            pick_options = {
                f"{r['file_name']} ({r['input_type']} | {r['analysis_id']})": r["analysis_id"]
                for r in recent
            }
            chosen = st.selectbox("Open recent analysis in Results Dashboard", options=list(pick_options.keys()))
            st.button(
                "Open Selected Result",
                on_click=navigate_cb,
                args=("Results & History", None, pick_options[chosen]),
            )
