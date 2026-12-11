"""Cinematic Landing Page for MultiSense AI inspired by the reference visual & video."""

from __future__ import annotations

import base64
import html
import json
from pathlib import Path
from typing import Callable, Optional

import streamlit as st
import streamlit.components.v1 as components

from config.settings import BASE_DIR

ASSETS_DIR = BASE_DIR / "assets"


@st.cache_data(show_spinner=False)
def _load_asset_data_uri(filename: str) -> str:
    """Load an image asset as a compact base64 data URI with safe fallback."""
    path = ASSETS_DIR / filename
    if not path.exists():
        return ""
    ext = path.suffix.lower().lstrip(".")
    mime = "image/jpeg" if ext in ("jpg", "jpeg") else f"image/{ext or 'png'}"
    encoded = base64.b64encode(path.read_bytes()).decode("ascii")
    return f"data:{mime};base64,{encoded}"


def _render_navigation_bridge(navigate_cb: Callable[..., None], toggle_theme_cb: Callable[[], None]) -> None:
    """Render visually hidden real Streamlit buttons clicked by Landing Page CTAs & navbar."""
    st.markdown('<div class="ms-sr-bridge" aria-hidden="true">', unsafe_allow_html=True)
    cols = st.columns(10)
    cols[0].button("ms_bridge_home", key="land_nav_home", on_click=navigate_cb, args=("Home", None, None))
    cols[1].button("ms_bridge_dashboard", key="land_nav_dashboard", on_click=navigate_cb, args=("Dashboard", None, None))
    cols[2].button("ms_bridge_image", key="land_nav_image", on_click=navigate_cb, args=("Analyze Input", "Image Analyzer", None))
    cols[3].button("ms_bridge_text", key="land_nav_text", on_click=navigate_cb, args=("Analyze Input", "Text Analyzer", None))
    cols[4].button("ms_bridge_document", key="land_nav_document", on_click=navigate_cb, args=("Analyze Input", "Document Analyzer", None))
    cols[5].button("ms_bridge_prompt_lab", key="land_nav_prompt_lab", on_click=navigate_cb, args=("Prompt Laboratory", None, None))
    cols[6].button("ms_bridge_validation", key="land_nav_validation", on_click=navigate_cb, args=("Validation & Testing", None, None))
    cols[7].button("ms_bridge_export", key="land_nav_export", on_click=navigate_cb, args=("Export Center", None, None))
    cols[8].button("ms_bridge_about", key="land_nav_about", on_click=navigate_cb, args=("About & Limitations", None, None))
    cols[9].button("ms_bridge_theme", key="land_nav_theme", on_click=toggle_theme_cb)
    st.markdown("</div>", unsafe_allow_html=True)


def render_landing_page(
    *,
    theme_mode: str,
    effective_model: str,
    navigate_cb: Callable[..., None],
    toggle_theme_cb: Callable[[], None],
) -> None:
    """Render the full-viewport cinematic landing page within Streamlit."""
    is_dark = theme_mode == "Dark"
    hero_uri = _load_asset_data_uri("hero_bg_dark.jpg" if is_dark else "hero_bg_light.jpg")
    vision_uri = _load_asset_data_uri("card_vision.jpg") or hero_uri
    discourse_uri = _load_asset_data_uri("card_discourse.jpg") or hero_uri
    docs_uri = _load_asset_data_uri("card_documents.jpg") or hero_uri
    prompt_uri = _load_asset_data_uri("card_prompt.jpg") or hero_uri

    # Render real Streamlit routing trigger buttons in DOM
    _render_navigation_bridge(navigate_cb, toggle_theme_cb)

    if is_dark:
        page_bg = "#080C16"
        section_bg = "#0C1220"
        section_alt = "#10182B"
        hero_text = "#F8FAFC"
        hero_sub = "#CBD5E1"
        hero_muted = "#94A3B8"
        nav_scrolled_bg = "rgba(8, 12, 22, 0.78)"
        nav_text = "#F1F5F9"
        nav_pill_bg = "#F8FAFC"
        nav_pill_fg = "#0F172A"
        glass_bg = "linear-gradient(155deg, rgba(255,255,255,0.12) 0%, rgba(148,163,184,0.05) 100%)"
        glass_border = "rgba(226, 232, 240, 0.24)"
        glass_text = "#F8FAFC"
        glass_sub = "#CBD5E1"
        card_surface = "rgba(17, 25, 43, 0.85)"
        card_border = "rgba(148, 163, 184, 0.22)"
        body_text = "#F1F5F9"
        body_sub = "#CBD5E1"
        accent = "#F59E0B"
        accent_cool = "#38BDF8"
        sky_overlay = "linear-gradient(180deg, rgba(6,10,20,0.68) 0%, rgba(6,10,20,0.18) 38%, rgba(6,10,20,0.08) 62%, rgba(5,8,15,0.88) 100%)"
        theme_icon = "☀️ Light"
        secondary_btn_bg = "rgba(15, 23, 42, 0.55)"
        secondary_btn_fg = "#F8FAFC"
        secondary_btn_border = "rgba(248, 250, 252, 0.34)"
        drawer_bg = "rgba(10, 15, 28, 0.96)"
    else:
        page_bg = "#F5F3EE"
        section_bg = "#FAF9F6"
        section_alt = "#F0EDE6"
        hero_text = "#111827"
        hero_sub = "#334155"
        hero_muted = "#475569"
        nav_scrolled_bg = "rgba(250, 249, 246, 0.84)"
        nav_text = "#111827"
        nav_pill_bg = "#141A24"
        nav_pill_fg = "#FFFFFF"
        glass_bg = "linear-gradient(155deg, rgba(255,255,255,0.52) 0%, rgba(255,255,255,0.18) 100%)"
        glass_border = "rgba(255, 255, 255, 0.68)"
        glass_text = "#0F172A"
        glass_sub = "#1E293B"
        card_surface = "#FFFFFF"
        card_border = "rgba(15, 23, 42, 0.12)"
        body_text = "#111827"
        body_sub = "#475569"
        accent = "#B45309"
        accent_cool = "#1D4ED8"
        sky_overlay = "linear-gradient(180deg, rgba(246,245,240,0.62) 0%, rgba(246,245,240,0.16) 38%, rgba(15,23,42,0.05) 64%, rgba(10,14,22,0.84) 100%)"
        theme_icon = "🌙 Dark"
        secondary_btn_bg = "rgba(255, 255, 255, 0.72)"
        secondary_btn_fg = "#111827"
        secondary_btn_border = "rgba(17, 24, 39, 0.25)"
        drawer_bg = "rgba(255, 255, 255, 0.97)"

    landing_markup = f"""
    <link rel="preconnect" href="https://fonts.googleapis.com">
    <link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
    <link href="https://fonts.googleapis.com/css2?family=Cormorant+Garamond:ital,wght@0,500;0,600;0,700;1,500&family=Plus+Jakarta+Sans:wght@400;500;600;700&display=swap" rel="stylesheet">

    <style>
    /* Full-bleed viewport framing on Landing Home without altering internal pages */
    header[data-testid="stHeader"] {{
        background: transparent !important;
        height: 0 !important;
        min-height: 0 !important;
        overflow: visible !important;
    }}
    [data-testid="stToolbar"],
    [data-testid="stDecoration"] {{
        display: none !important;
    }}
    [data-testid="stMainBlockContainer"] {{
        padding: 0 !important;
        max-width: 100% !important;
        margin: 0 !important;
    }}
    [data-testid="stVerticalBlock"] {{
        gap: 0 !important;
    }}
    [data-testid="stHorizontalBlock"]:has(.st-key-land_nav_home) {{
        position: fixed !important;
        top: -9999px !important;
        left: -9999px !important;
        width: 1px !important;
        height: 1px !important;
        overflow: hidden !important;
        opacity: 0 !important;
        pointer-events: none !important;
        margin: 0 !important;
        padding: 0 !important;
    }}

    /* Scoped Landing Root */
    .ms-land-root {{
        font-family: 'Plus Jakarta Sans', -apple-system, BlinkMacSystemFont, sans-serif;
        background: {page_bg};
        color: {body_text};
        width: 100%;
        overflow-x: hidden;
    }}
    .ms-serif {{
        font-family: 'Cormorant Garamond', Georgia, 'Times New Roman', serif;
    }}

    /* Animations & Reduced Motion */
    @keyframes msBgZoom {{
        0% {{ transform: scale(1.00); }}
        100% {{ transform: scale(1.07); }}
    }}
    @keyframes msFloatSlowA {{
        0%, 100% {{ transform: perspective(1300px) rotateY(24deg) translate3d(var(--px, 0px), calc(var(--py, 0px) + 0px), 0px); }}
        50% {{ transform: perspective(1300px) rotateY(24deg) translate3d(var(--px, 0px), calc(var(--py, 0px) - 8px), 0px); }}
    }}
    @keyframes msFloatSlowB {{
        0%, 100% {{ transform: perspective(1300px) rotateY(17deg) scale(0.90) translate3d(var(--px, 0px), calc(var(--py, 0px) + 0px), -40px); }}
        50% {{ transform: perspective(1300px) rotateY(17deg) scale(0.90) translate3d(var(--px, 0px), calc(var(--py, 0px) + 7px), -40px); }}
    }}
    @keyframes msFloatSlowC {{
        0%, 100% {{ transform: perspective(1300px) rotateY(-17deg) scale(0.90) translate3d(var(--px, 0px), calc(var(--py, 0px) + 0px), -40px); }}
        50% {{ transform: perspective(1300px) rotateY(-17deg) scale(0.90) translate3d(var(--px, 0px), calc(var(--py, 0px) - 7px), -40px); }}
    }}
    @keyframes msFloatSlowD {{
        0%, 100% {{ transform: perspective(1300px) rotateY(-24deg) translate3d(var(--px, 0px), calc(var(--py, 0px) + 0px), 0px); }}
        50% {{ transform: perspective(1300px) rotateY(-24deg) translate3d(var(--px, 0px), calc(var(--py, 0px) + 8px), 0px); }}
    }}
    @keyframes msStaggerUp {{
        from {{ opacity: 0; transform: translateY(18px); }}
        to {{ opacity: 1; transform: translateY(0); }}
    }}
    @keyframes msScrollBounce {{
        0%, 100% {{ transform: translateY(0); }}
        50% {{ transform: translateY(5px); }}
    }}
    @media (prefers-reduced-motion: reduce) {{
        .ms-land-root *, .ms-land-root *::before, .ms-land-root *::after {{
            animation: none !important;
            transition-duration: 0.01ms !important;
            scroll-behavior: auto !important;
        }}
    }}

    /* 5. Top Navigation Bar */
    .ms-nav {{
        position: fixed;
        top: 0;
        left: 0;
        right: 0;
        z-index: 999;
        display: flex;
        align-items: center;
        justify-content: space-between;
        padding: 1rem 2.4rem;
        transition: background-color 0.28s ease, backdrop-filter 0.28s ease, border-color 0.28s ease, padding 0.24s ease;
        border-bottom: 1px solid transparent;
    }}
    .ms-nav--scrolled {{
        background: {nav_scrolled_bg};
        backdrop-filter: blur(18px);
        -webkit-backdrop-filter: blur(18px);
        border-bottom: 1px solid {card_border};
        padding: 0.72rem 2.4rem;
    }}
    .ms-nav-brand {{
        display: flex;
        flex-direction: column;
        cursor: pointer;
    }}
    .ms-nav-logo {{
        font-size: 1.28rem;
        font-weight: 700;
        letter-spacing: -0.02em;
        color: {nav_text};
        line-height: 1.1;
    }}
    .ms-nav-tag {{
        font-size: 0.68rem;
        letter-spacing: 0.08em;
        color: {hero_muted};
        margin-top: 0.12rem;
    }}
    .ms-nav-links {{
        display: flex;
        align-items: center;
        gap: 1.85rem;
    }}
    .ms-nav-link {{
        background: none;
        border: none;
        padding: 0.35rem 0.15rem;
        font-size: 0.88rem;
        font-weight: 500;
        color: {nav_text};
        cursor: pointer;
        position: relative;
        transition: opacity 0.18s ease, transform 0.18s ease;
    }}
    .ms-nav-link::after {{
        content: '';
        position: absolute;
        left: 0;
        right: 0;
        bottom: 0;
        height: 1.5px;
        background: {accent};
        transform: scaleX(0);
        transform-origin: center;
        transition: transform 0.22s ease;
    }}
    .ms-nav-link:hover::after {{
        transform: scaleX(1);
    }}
    .ms-nav-actions {{
        display: flex;
        align-items: center;
        gap: 0.7rem;
    }}
    .ms-theme-btn {{
        background: {secondary_btn_bg};
        color: {secondary_btn_fg};
        border: 1px solid {secondary_btn_border};
        border-radius: 999px;
        padding: 0.42rem 0.85rem;
        font-size: 0.8rem;
        font-weight: 600;
        cursor: pointer;
        backdrop-filter: blur(8px);
        transition: transform 0.18s ease, border-color 0.18s ease;
    }}
    .ms-theme-btn:hover {{
        transform: translateY(-1px);
        border-color: {accent};
    }}
    .ms-nav-cta {{
        background: {nav_pill_bg};
        color: {nav_pill_fg};
        border: none;
        border-radius: 999px;
        padding: 0.52rem 1.2rem;
        font-size: 0.84rem;
        font-weight: 600;
        cursor: pointer;
        transition: transform 0.18s ease, box-shadow 0.2s ease;
    }}
    .ms-nav-cta:hover {{
        transform: translateY(-1px);
        box-shadow: 0 8px 20px rgba(0, 0, 0, 0.22);
    }}
    .ms-hamburger {{
        background: {secondary_btn_bg};
        color: {nav_text};
        border: 1px solid {secondary_btn_border};
        border-radius: 10px;
        width: 38px;
        height: 38px;
        display: inline-flex;
        align-items: center;
        justify-content: center;
        font-size: 1.15rem;
        cursor: pointer;
        transition: background 0.18s ease;
    }}
    .ms-drawer {{
        position: fixed;
        top: 66px;
        right: 1.5rem;
        width: min(320px, calc(100vw - 3rem));
        background: {drawer_bg};
        backdrop-filter: blur(22px);
        border: 1px solid {card_border};
        border-radius: 18px;
        padding: 1rem;
        z-index: 1000;
        box-shadow: 0 22px 48px rgba(0, 0, 0, 0.28);
        display: none;
        flex-direction: column;
        gap: 0.35rem;
    }}
    .ms-drawer.is-open {{
        display: flex;
    }}
    .ms-drawer-item {{
        background: transparent;
        border: 1px solid transparent;
        border-radius: 10px;
        padding: 0.62rem 0.85rem;
        text-align: left;
        font-size: 0.88rem;
        font-weight: 500;
        color: {body_text};
        cursor: pointer;
        transition: background 0.16s ease, border-color 0.16s ease;
    }}
    .ms-drawer-item:hover {{
        background: rgba(148, 163, 184, 0.14);
        border-color: {card_border};
    }}

    /* 2. Full-Viewport Hero Stage */
    .ms-hero-stage {{
        position: relative;
        width: 100%;
        height: 100vh;
        height: 100svh;
        min-height: 700px;
        max-height: 1020px;
        display: flex;
        flex-direction: column;
        justify-content: space-between;
        overflow: hidden;
        padding: 4.35rem 2.3rem 1.1rem 2.3rem;
        box-sizing: border-box;
    }}
    .ms-hero-bg-img {{
        position: absolute;
        inset: -2%;
        width: 104%;
        height: 104%;
        object-fit: cover;
        object-position: center;
        z-index: 0;
        animation: msBgZoom 26s ease-in-out infinite alternate;
        will-change: transform;
    }}
    .ms-hero-overlay {{
        position: absolute;
        inset: 0;
        z-index: 1;
        background: {sky_overlay};
        pointer-events: none;
    }}

    /* Upper micro badges */
    .ms-hero-corners {{
        position: relative;
        z-index: 4;
        display: flex;
        justify-content: space-between;
        align-items: flex-start;
        padding: 0 0.8rem;
        pointer-events: none;
    }}
    .ms-corner-badge {{
        display: inline-flex;
        align-items: center;
        gap: 0.55rem;
        font-size: 0.78rem;
        font-weight: 600;
        color: {hero_text};
        opacity: 0.86;
    }}
    .ms-corner-sub {{
        display: block;
        font-size: 0.7rem;
        font-weight: 500;
        color: {hero_muted};
    }}

    /* 4. Central Editorial Hero Typography */
    .ms-hero-center {{
        position: relative;
        z-index: 5;
        text-align: center;
        max-width: 960px;
        margin: 0 auto;
    }}
    .ms-hero-eyebrow {{
        display: inline-flex;
        align-items: center;
        gap: 0.75rem;
        font-size: 0.72rem;
        font-weight: 700;
        letter-spacing: 0.24em;
        text-transform: uppercase;
        color: {hero_muted};
        margin-bottom: 0.45rem;
        animation: msStaggerUp 0.65s ease both;
    }}
    .ms-hero-eyebrow::before,
    .ms-hero-eyebrow::after {{
        content: '';
        width: 24px;
        height: 1px;
        background: {hero_muted};
        opacity: 0.55;
    }}
    .ms-hero-headline,
    .stApp .ms-hero-headline {{
        font-family: 'Cormorant Garamond', Georgia, serif;
        font-size: clamp(2.5rem, 4.55vw, 4.25rem);
        font-weight: 600;
        line-height: 0.96;
        letter-spacing: -0.025em;
        color: {hero_text} !important;
        margin: 0 0 0.65rem 0;
        animation: msStaggerUp 0.78s 0.08s ease both;
    }}
    .ms-hero-subtitle {{
        font-size: clamp(0.9rem, 1.15vw, 1.02rem);
        line-height: 1.5;
        color: {hero_sub};
        max-width: 560px;
        margin: 0 auto 1rem auto;
        animation: msStaggerUp 0.88s 0.16s ease both;
    }}
    .ms-hero-ctas {{
        display: flex;
        align-items: center;
        justify-content: center;
        gap: 0.9rem;
        flex-wrap: wrap;
        animation: msStaggerUp 0.95s 0.24s ease both;
    }}
    .ms-cta-primary {{
        background: {nav_pill_bg};
        color: {nav_pill_fg};
        border: none;
        border-radius: 999px;
        padding: 0.8rem 1.7rem;
        font-size: 0.92rem;
        font-weight: 600;
        cursor: pointer;
        box-shadow: 0 10px 26px rgba(0, 0, 0, 0.24);
        transition: transform 0.2s ease, box-shadow 0.2s ease;
    }}
    .ms-cta-primary:hover {{
        transform: translateY(-2px);
        box-shadow: 0 14px 32px rgba(0, 0, 0, 0.32);
    }}
    .ms-cta-secondary {{
        background: {secondary_btn_bg};
        color: {secondary_btn_fg};
        border: 1px solid {secondary_btn_border};
        border-radius: 999px;
        padding: 0.78rem 1.5rem;
        font-size: 0.9rem;
        font-weight: 600;
        cursor: pointer;
        backdrop-filter: blur(10px);
        transition: transform 0.2s ease, border-color 0.2s ease;
    }}
    .ms-cta-secondary:hover {{
        transform: translateY(-2px);
        border-color: {accent};
    }}

    /* 3 & 6. Symmetrical Glass Monolith Panels + Side Information */
    .ms-hero-architecture {{
        position: relative;
        z-index: 4;
        display: grid;
        grid-template-columns: 118px 1fr 118px;
        align-items: center;
        gap: 0.85rem;
        width: 100%;
        max-width: 1360px;
        margin: 0.35rem auto;
    }}
    .ms-side-note {{
        font-family: 'Cormorant Garamond', Georgia, serif;
        font-style: italic;
        font-size: 1.1rem;
        line-height: 1.35;
        color: {hero_text};
        opacity: 0.84;
    }}
    .ms-side-note--right {{
        text-align: right;
    }}
    .ms-side-rule {{
        width: 28px;
        height: 1px;
        background: {hero_muted};
        margin-top: 0.5rem;
        opacity: 0.55;
    }}
    .ms-side-note--right .ms-side-rule {{
        margin-left: auto;
    }}

    .ms-panels-arena {{
        display: grid;
        grid-template-columns: 1fr 0.88fr 180px 0.88fr 1fr;
        align-items: end;
        gap: 1rem;
        perspective: 1400px;
        padding: 0.5rem 0;
    }}
    .ms-glass-panel {{
        position: relative;
        overflow: hidden;
        background: {glass_bg};
        border: 1px solid {glass_border};
        border-radius: 16px;
        backdrop-filter: blur(14px);
        -webkit-backdrop-filter: blur(14px);
        padding: 1.05rem 1rem;
        min-height: 185px;
        display: flex;
        flex-direction: column;
        justify-content: space-between;
        box-shadow: 0 22px 46px rgba(0, 0, 0, 0.24), inset 0 1px 0 rgba(255, 255, 255, 0.32);
        cursor: pointer;
        transition: border-color 0.24s ease, box-shadow 0.24s ease;
    }}
    .ms-glass-panel::before {{
        content: '';
        position: absolute;
        top: -40%;
        left: -120%;
        width: 85%;
        height: 180%;
        background: linear-gradient(110deg, transparent 20%, rgba(255,255,255,0.28) 50%, transparent 80%);
        transform: skewX(-18deg);
        transition: left 0.65s ease;
        pointer-events: none;
    }}
    .ms-glass-panel:hover::before {{
        left: 145%;
    }}
    .ms-glass-panel:hover {{
        border-color: {accent};
        box-shadow: 0 26px 56px rgba(0, 0, 0, 0.32), inset 0 1px 0 rgba(255, 255, 255, 0.5);
    }}
    .ms-gp-1 {{ min-height: 215px; animation: msFloatSlowA 7.2s ease-in-out infinite; }}
    .ms-gp-2 {{ min-height: 175px; animation: msFloatSlowB 8.1s ease-in-out infinite; }}
    .ms-gp-3 {{ min-height: 175px; animation: msFloatSlowC 7.8s ease-in-out infinite; }}
    .ms-gp-4 {{ min-height: 215px; animation: msFloatSlowD 7.4s ease-in-out infinite; }}
    .ms-pathway-spacer {{
        min-height: 120px;
    }}
    .ms-gp-index {{
        font-size: 0.68rem;
        font-weight: 700;
        letter-spacing: 0.16em;
        color: {accent};
    }}
    .ms-gp-title {{
        font-size: 0.92rem;
        font-weight: 700;
        letter-spacing: 0.06em;
        color: {glass_text};
        margin: 0.35rem 0 0.65rem 0;
    }}
    .ms-gp-list {{
        list-style: none;
        padding: 0;
        margin: 0;
        font-size: 0.79rem;
        line-height: 1.55;
        color: {glass_sub};
    }}
    .ms-gp-link {{
        margin-top: 0.85rem;
        font-size: 0.74rem;
        font-weight: 700;
        letter-spacing: 0.04em;
        color: {glass_text};
        opacity: 0.9;
    }}

    /* 7. Bottom Statistics Bar & Scroll Indicator */
    .ms-hero-bottom {{
        position: relative;
        z-index: 5;
        display: grid;
        grid-template-columns: 1fr auto 1fr;
        align-items: center;
        gap: 1.5rem;
        max-width: 1320px;
        width: 100%;
        margin: 0 auto;
        padding-top: 0.75rem;
        color: #F8FAFC;
    }}
    .ms-stats-cluster {{
        display: flex;
        align-items: center;
        gap: 1.75rem;
    }}
    .ms-stats-cluster--right {{
        justify-content: flex-end;
    }}
    .ms-stat-item {{
        display: flex;
        flex-direction: column;
    }}
    .ms-stat-num {{
        font-size: 1.45rem;
        font-weight: 700;
        line-height: 1.1;
        color: #F8FAFC;
    }}
    .ms-stat-lbl {{
        font-size: 0.74rem;
        color: rgba(241, 245, 249, 0.78);
        margin-top: 0.15rem;
    }}
    .ms-stat-div {{
        width: 1px;
        height: 30px;
        background: rgba(248, 250, 252, 0.25);
    }}
    .ms-scroll-btn {{
        display: flex;
        flex-direction: column;
        align-items: center;
        gap: 0.25rem;
        background: transparent;
        border: none;
        color: #F8FAFC;
        cursor: pointer;
    }}
    .ms-scroll-circle {{
        width: 38px;
        height: 38px;
        border-radius: 999px;
        border: 1.5px solid rgba(248, 250, 252, 0.55);
        display: flex;
        align-items: center;
        justify-content: center;
        font-size: 1rem;
        animation: msScrollBounce 2.2s ease-in-out infinite;
        transition: border-color 0.2s ease, background 0.2s ease;
    }}
    .ms-scroll-btn:hover .ms-scroll-circle {{
        border-color: #FFFFFF;
        background: rgba(255, 255, 255, 0.14);
    }}
    .ms-scroll-txt {{
        font-size: 0.7rem;
        letter-spacing: 0.12em;
        text-transform: uppercase;
        color: rgba(248, 250, 252, 0.85);
    }}

    /* Below-the-Fold Sections */
    .ms-section {{
        padding: 5.2rem 2.5rem;
        background: {section_bg};
    }}
    .ms-section--alt {{
        background: {section_alt};
    }}
    .ms-container {{
        max-width: 1260px;
        margin: 0 auto;
    }}
    .ms-sec-head {{
        text-align: center;
        max-width: 700px;
        margin: 0 auto 2.8rem auto;
    }}
    .ms-sec-kicker {{
        font-size: 0.74rem;
        font-weight: 700;
        letter-spacing: 0.2em;
        text-transform: uppercase;
        color: {accent};
        margin-bottom: 0.55rem;
    }}
    .ms-sec-title,
    .stApp .ms-sec-title {{
        font-family: 'Cormorant Garamond', Georgia, serif;
        font-size: clamp(2.1rem, 3.8vw, 3.3rem);
        font-weight: 600;
        line-height: 1.08;
        color: {body_text} !important;
        margin: 0 0 0.75rem 0;
    }}
    .ms-sec-desc {{
        font-size: 0.98rem;
        line-height: 1.6;
        color: {body_sub};
        margin: 0;
    }}

    /* Scroll Reveal */
    .ms-reveal {{
        opacity: 0;
        transform: translateY(22px);
        transition: opacity 0.65s ease, transform 0.65s cubic-bezier(0.16, 1, 0.3, 1);
    }}
    .ms-reveal.is-visible {{
        opacity: 1;
        transform: translateY(0);
    }}

    /* Section A: Video-Inspired Interactive Showcase */
    .ms-showcase {{
        position: relative;
        border-radius: 24px;
        overflow: hidden;
        min-height: 520px;
        border: 1px solid {card_border};
        box-shadow: 0 24px 56px rgba(0, 0, 0, 0.24);
        display: grid;
        grid-template-columns: 1fr 1.25fr;
        align-items: center;
        gap: 2rem;
        padding: 3rem 2.6rem 3.4rem 2.6rem;
        background: #0B1220;
        color: #F8FAFC;
        margin-bottom: 2rem;
    }}
    .ms-showcase-bg {{
        position: absolute;
        inset: 0;
        width: 100%;
        height: 100%;
        object-fit: cover;
        transition: opacity 0.55s ease, transform 0.8s ease;
        z-index: 0;
        transform: scale(1.03);
    }}
    .ms-showcase-scrim {{
        position: absolute;
        inset: 0;
        z-index: 1;
        background: linear-gradient(95deg, rgba(8,12,22,0.88) 0%, rgba(8,12,22,0.58) 52%, rgba(8,12,22,0.34) 100%);
    }}
    .ms-showcase-topbar {{
        position: absolute;
        top: 0;
        left: 0;
        height: 4px;
        background: linear-gradient(90deg, #F59E0B, #38BDF8);
        z-index: 4;
        transition: width 0.45s cubic-bezier(0.16, 1, 0.3, 1);
    }}
    .ms-showcase-left {{
        position: relative;
        z-index: 3;
    }}
    .ms-sc-kicker {{
        font-size: 0.78rem;
        font-weight: 700;
        letter-spacing: 0.16em;
        text-transform: uppercase;
        color: #FBBF24 !important;
        margin-bottom: 0.5rem;
    }}
    .ms-sc-title,
    .stApp .ms-showcase h3,
    .stApp .ms-showcase .ms-sc-title {{
        font-family: 'Cormorant Garamond', Georgia, serif;
        font-size: clamp(2.2rem, 3.6vw, 3.4rem);
        font-weight: 700;
        line-height: 1.0;
        color: #FFFFFF !important;
        margin: 0 0 0.85rem 0;
    }}
    .ms-sc-desc,
    .stApp .ms-showcase .ms-sc-desc {{
        font-size: 0.96rem;
        line-height: 1.6;
        color: #E2E8F0 !important;
        margin-bottom: 1.35rem;
        max-width: 440px;
    }}
    .ms-sc-pills {{
        display: flex;
        flex-wrap: wrap;
        gap: 0.45rem;
        margin-bottom: 1.5rem;
    }}
    .ms-sc-pill {{
        padding: 0.28rem 0.7rem;
        border-radius: 999px;
        font-size: 0.74rem;
        font-weight: 600;
        background: rgba(255, 255, 255, 0.14);
        border: 1px solid rgba(255, 255, 255, 0.24);
        color: #F8FAFC;
    }}
    .ms-sc-btn {{
        background: #FFFFFF;
        color: #0F172A;
        border: none;
        border-radius: 999px;
        padding: 0.72rem 1.55rem;
        font-size: 0.86rem;
        font-weight: 700;
        cursor: pointer;
        transition: transform 0.18s ease, box-shadow 0.2s ease;
    }}
    .ms-sc-btn:hover {{
        transform: translateY(-2px);
        box-shadow: 0 10px 24px rgba(0, 0, 0, 0.35);
    }}
    .ms-showcase-right {{
        position: relative;
        z-index: 3;
        display: flex;
        flex-direction: column;
        gap: 1.2rem;
    }}
    .ms-sc-cards {{
        display: grid;
        grid-template-columns: repeat(3, 1fr);
        gap: 1rem;
    }}
    .ms-sc-card {{
        position: relative;
        height: 280px;
        border-radius: 18px;
        overflow: hidden;
        cursor: pointer;
        border: 1.5px solid rgba(255, 255, 255, 0.22);
        transition: transform 0.32s cubic-bezier(0.16, 1, 0.3, 1), border-color 0.24s ease, box-shadow 0.32s ease;
        display: flex;
        flex-direction: column;
        justify-content: flex-end;
        padding: 1.1rem;
        box-sizing: border-box;
    }}
    .ms-sc-card img {{
        position: absolute;
        inset: 0;
        width: 100%;
        height: 100%;
        object-fit: cover;
        transition: transform 0.45s ease;
    }}
    .ms-sc-card::after {{
        content: '';
        position: absolute;
        inset: 0;
        background: linear-gradient(180deg, rgba(8,12,22,0.12) 0%, rgba(8,12,22,0.86) 100%);
    }}
    .ms-sc-card:hover {{
        transform: translateY(-6px);
        border-color: rgba(251, 191, 36, 0.75);
    }}
    .ms-sc-card:hover img {{
        transform: scale(1.06);
    }}
    .ms-sc-card.is-active {{
        transform: translateY(-8px) scale(1.03);
        border-color: #FBBF24;
        box-shadow: 0 18px 40px rgba(0, 0, 0, 0.48);
    }}
    .ms-sc-card-inner {{
        position: relative;
        z-index: 2;
    }}
    .ms-sc-card-num {{
        font-size: 0.72rem;
        font-weight: 700;
        letter-spacing: 0.14em;
        color: #FBBF24;
    }}
    .ms-sc-card-title {{
        font-size: 0.96rem;
        font-weight: 700;
        letter-spacing: 0.04em;
        color: #FFFFFF;
        margin-top: 0.2rem;
    }}
    .ms-sc-controls {{
        display: flex;
        align-items: center;
        gap: 0.85rem;
    }}
    .ms-sc-arrow {{
        width: 42px;
        height: 42px;
        border-radius: 999px;
        background: rgba(255, 255, 255, 0.10);
        border: 1px solid rgba(255, 255, 255, 0.35);
        color: #FFFFFF;
        font-size: 1.05rem;
        cursor: pointer;
        display: inline-flex;
        align-items: center;
        justify-content: center;
        transition: background 0.18s ease, transform 0.18s ease;
    }}
    .ms-sc-arrow:hover {{
        background: rgba(255, 255, 255, 0.24);
        transform: scale(1.06);
    }}
    .ms-sc-track {{
        flex: 1;
        height: 2px;
        background: rgba(255, 255, 255, 0.24);
        position: relative;
        overflow: hidden;
    }}
    .ms-sc-track-fill {{
        height: 100%;
        background: #FBBF24;
        transition: width 0.38s ease;
    }}
    .ms-sc-counter {{
        font-family: 'Cormorant Garamond', Georgia, serif;
        font-size: 2.1rem;
        font-weight: 700;
        color: #FFFFFF;
        line-height: 1;
    }}

    /* Three Ways Explicit Card Strip */
    .ms-three-grid {{
        display: grid;
        grid-template-columns: repeat(3, 1fr);
        gap: 1.4rem;
    }}
    .ms-way-card {{
        background: {card_surface};
        border: 1px solid {card_border};
        border-radius: 20px;
        overflow: hidden;
        transition: transform 0.24s ease, border-color 0.24s ease, box-shadow 0.24s ease;
        display: flex;
        flex-direction: column;
    }}
    .ms-way-card:hover {{
        transform: translateY(-6px);
        border-color: {accent};
        box-shadow: 0 20px 44px rgba(0, 0, 0, 0.14);
    }}
    .ms-way-media {{
        height: 180px;
        width: 100%;
        object-fit: cover;
    }}
    .ms-way-body {{
        padding: 1.35rem;
        display: flex;
        flex-direction: column;
        flex: 1;
        justify-content: space-between;
    }}
    .ms-way-title {{
        font-size: 1.06rem;
        font-weight: 700;
        letter-spacing: 0.04em;
        color: {body_text};
        margin-bottom: 0.45rem;
    }}
    .ms-way-desc {{
        font-size: 0.88rem;
        line-height: 1.55;
        color: {body_sub};
        margin-bottom: 1.1rem;
    }}
    .ms-way-btn {{
        align-self: flex-start;
        background: transparent;
        border: 1px solid {card_border};
        border-radius: 999px;
        padding: 0.48rem 1.1rem;
        font-size: 0.82rem;
        font-weight: 600;
        color: {body_text};
        cursor: pointer;
        transition: background 0.18s ease, border-color 0.18s ease;
    }}
    .ms-way-btn:hover {{
        background: {nav_pill_bg};
        color: {nav_pill_fg};
        border-color: {nav_pill_bg};
    }}

    /* Section B: Horizontal -> Vertical How It Works Timeline */
    .ms-timeline {{
        position: relative;
        display: grid;
        grid-template-columns: repeat(5, 1fr);
        gap: 1.1rem;
        padding-top: 1.2rem;
    }}
    .ms-timeline::before {{
        content: '';
        position: absolute;
        top: 2.35rem;
        left: 8%;
        right: 8%;
        height: 2px;
        background: linear-gradient(90deg, {accent}, {accent_cool});
        opacity: 0.45;
    }}
    .ms-step {{
        position: relative;
        background: {card_surface};
        border: 1px solid {card_border};
        border-radius: 18px;
        padding: 1.35rem 1.1rem;
        transition: transform 0.22s ease, border-color 0.22s ease;
    }}
    .ms-step:hover {{
        transform: translateY(-4px);
        border-color: {accent};
    }}
    .ms-step-num {{
        width: 38px;
        height: 38px;
        border-radius: 999px;
        background: {nav_pill_bg};
        color: {nav_pill_fg};
        display: flex;
        align-items: center;
        justify-content: center;
        font-size: 0.82rem;
        font-weight: 700;
        margin-bottom: 0.9rem;
        position: relative;
        z-index: 2;
    }}
    .ms-step-title {{
        font-size: 0.96rem;
        font-weight: 700;
        color: {body_text};
        margin-bottom: 0.4rem;
    }}
    .ms-step-desc {{
        font-size: 0.84rem;
        line-height: 1.5;
        color: {body_sub};
    }}

    /* Section C: Prompt Engineering Spotlight */
    .ms-prompt-grid {{
        display: grid;
        grid-template-columns: 1.05fr 1.2fr;
        gap: 2.2rem;
        align-items: center;
    }}
    .ms-prompt-visual {{
        position: relative;
        border-radius: 22px;
        overflow: hidden;
        min-height: 370px;
        border: 1px solid {card_border};
        box-shadow: 0 22px 48px rgba(0, 0, 0, 0.18);
    }}
    .ms-prompt-visual img {{
        position: absolute;
        inset: 0;
        width: 100%;
        height: 100%;
        object-fit: cover;
    }}
    .ms-prompt-visual-overlay {{
        position: relative;
        z-index: 2;
        padding: 2rem;
        min-height: 370px;
        display: flex;
        flex-direction: column;
        justify-content: flex-end;
        background: linear-gradient(180deg, rgba(8,12,22,0.18) 0%, rgba(8,12,22,0.88) 100%);
        color: #FFFFFF;
    }}
    .stApp .ms-prompt-visual-overlay h3 {{
        color: #FFFFFF !important;
    }}
    .stApp .ms-prompt-visual-overlay p {{
        color: #E2E8F0 !important;
    }}
    .ms-tech-grid {{
        display: grid;
        grid-template-columns: repeat(2, 1fr);
        gap: 0.85rem;
        margin: 1.4rem 0 1.7rem 0;
    }}
    .ms-tech-pill {{
        background: {card_surface};
        border: 1px solid {card_border};
        border-radius: 14px;
        padding: 0.9rem 1rem;
        transition: border-color 0.2s ease, transform 0.2s ease;
    }}
    .ms-tech-pill:hover {{
        border-color: {accent};
        transform: translateY(-2px);
    }}
    .ms-tech-pill strong {{
        display: block;
        font-size: 0.88rem;
        color: {body_text};
        margin-bottom: 0.2rem;
    }}
    .ms-tech-pill span {{
        font-size: 0.8rem;
        color: {body_sub};
        line-height: 1.4;
    }}

    /* Section D: Final CTA */
    .ms-final-cta {{
        text-align: center;
        padding: 5.5rem 2rem;
        background: {section_bg};
        border-top: 1px solid {card_border};
    }}
    .ms-final-box {{
        max-width: 760px;
        margin: 0 auto;
    }}

    /* Responsive Breakpoints (Tablet & Mobile) */
    @media (max-width: 1100px) {{
        .ms-hero-stage {{
            height: auto;
            max-height: none;
            min-height: 100vh;
        }}
        .ms-nav-links {{
            display: none;
        }}
        .ms-hero-architecture {{
            grid-template-columns: 1fr;
        }}
        .ms-side-note {{
            display: none;
        }}
        .ms-panels-arena {{
            grid-template-columns: repeat(2, 1fr);
            gap: 0.9rem;
        }}
        .ms-pathway-spacer {{
            display: none;
        }}
        .ms-gp-1, .ms-gp-2, .ms-gp-3, .ms-gp-4 {{
            min-height: 195px;
            animation: none !important;
            transform: none !important;
        }}
        .ms-showcase {{
            grid-template-columns: 1fr;
            padding: 2rem 1.5rem;
        }}
        .ms-timeline {{
            grid-template-columns: 1fr;
        }}
        .ms-timeline::before {{
            top: 2rem;
            bottom: 2rem;
            left: 1.75rem;
            right: auto;
            width: 2px;
            height: auto;
        }}
        .ms-prompt-grid {{
            grid-template-columns: 1fr;
        }}
        .ms-three-grid {{
            grid-template-columns: 1fr;
        }}
    }}

    @media (max-width: 700px) {{
        .ms-nav {{
            padding: 0.8rem 1rem;
        }}
        .ms-nav-cta {{
            display: none;
        }}
        .ms-hero-stage {{
            padding: 4.8rem 1rem 1.5rem 1rem;
        }}
        .ms-panels-arena {{
            grid-template-columns: 1fr;
        }}
        .ms-gp-2, .ms-gp-3 {{
            display: none;
        }}
        .ms-hero-bottom {{
            grid-template-columns: 1fr;
            text-align: center;
            gap: 0.9rem;
        }}
        .ms-stats-cluster, .ms-stats-cluster--right {{
            justify-content: center;
        }}
        .ms-sc-cards {{
            grid-template-columns: 1fr;
        }}
        .ms-sc-card:not(.is-active) {{
            display: none;
        }}
        .ms-tech-grid {{
            grid-template-columns: 1fr;
        }}
        .ms-section {{
            padding: 3.4rem 1.1rem;
        }}
    }}
    </style>

    <div class="ms-land-root" id="ms-top">

        <!-- 5. Transparent Sticky Top Navigation Bar -->
        <nav class="ms-nav" id="ms-navbar" aria-label="Primary Navigation">
            <div class="ms-nav-brand js-route-home" role="button" tabindex="0">
                <span class="ms-nav-logo">MultiSense AI</span>
                <span class="ms-nav-tag">See Beyond Information</span>
            </div>
            <div class="ms-nav-links">
                <button type="button" class="ms-nav-link js-route-image">Image AI</button>
                <button type="button" class="ms-nav-link js-route-text">Text AI</button>
                <button type="button" class="ms-nav-link js-route-document">Document AI</button>
                <button type="button" class="ms-nav-link js-route-prompt-lab">Prompt Lab</button>
                <button type="button" class="ms-nav-link js-scroll-how">How It Works</button>
            </div>
            <div class="ms-nav-actions">
                <button type="button" class="ms-theme-btn js-route-theme" aria-label="Toggle Light or Dark Theme">{theme_icon}</button>
                <button type="button" class="ms-nav-cta js-route-image">Get Started →</button>
                <button type="button" class="ms-hamburger js-drawer-toggle" id="ms-hamburger-btn" aria-label="Open Navigation Menu">☰</button>
            </div>
        </nav>

        <!-- Responsive Hamburger Menu Drawer -->
        <div class="ms-drawer" id="ms-nav-drawer" aria-label="Full Menu">
            <button type="button" class="ms-drawer-item js-route-dashboard">Workspace Dashboard</button>
            <button type="button" class="ms-drawer-item js-route-image">Image AI Analyzer</button>
            <button type="button" class="ms-drawer-item js-route-text">Text AI Analyzer</button>
            <button type="button" class="ms-drawer-item js-route-document">Document AI Analyzer (PDF)</button>
            <button type="button" class="ms-drawer-item js-route-prompt-lab">Prompt Engineering Lab</button>
            <button type="button" class="ms-drawer-item js-scroll-how js-drawer-close">How It Works</button>
            <button type="button" class="ms-drawer-item js-route-validation">Validation &amp; Testing</button>
            <button type="button" class="ms-drawer-item js-route-export">Export Center</button>
            <button type="button" class="ms-drawer-item js-route-about">About &amp; Limitations</button>
            <button type="button" class="ms-drawer-item js-route-theme">Switch Theme ({theme_icon})</button>
        </div>

        <!-- 2. Full-Viewport Hero Section -->
        <section class="ms-hero-stage" id="ms-hero-stage">
            <img class="ms-hero-bg-img" src="{hero_uri}" alt="Cinematic futuristic horizon architecture" />
            <div class="ms-hero-overlay"></div>

            <!-- Upper Minimal Corner Info -->
            <div class="ms-hero-corners">
                <div class="ms-corner-badge">
                    <svg width="26" height="26" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.6"><circle cx="12" cy="12" r="9"/><path d="M12 3v18M3 12h18"/></svg>
                    <div>
                        Multimodal AI Platform
                        <span class="ms-corner-sub">Case Study 9 · Images, Text &amp; PDFs</span>
                    </div>
                </div>
                <div class="ms-corner-badge" style="text-align:right;">
                    <div>
                        {html.escape(effective_model)}
                        <span class="ms-corner-sub">Google GenAI SDK Active</span>
                    </div>
                </div>
            </div>

            <!-- 4. Central Editorial Hero Typography -->
            <div class="ms-hero-center">
                <div class="ms-hero-eyebrow">INTELLIGENCE BEYOND FORMATS</div>
                <h1 class="ms-hero-headline">Understand More.<br/>Discover Everything.</h1>
                <p class="ms-hero-subtitle">
                    Transform images, documents and text into meaningful insights with the power of multimodal artificial intelligence.
                </p>
                <div class="ms-hero-ctas">
                    <button type="button" class="ms-cta-primary js-route-image">Start Analysing →</button>
                    <button type="button" class="ms-cta-secondary js-scroll-how">▶ Explore How It Works</button>
                </div>
            </div>

            <!-- 3 & 6. Symmetrical 3D Translucent Glass Panels + Side Whispers -->
            <div class="ms-hero-architecture">
                <div class="ms-side-note">
                    Every Format.<br/>One Intelligence.
                    <div class="ms-side-rule"></div>
                </div>

                <div class="ms-panels-arena" id="ms-parallax-arena">
                    <div class="ms-glass-panel ms-gp-1 js-route-image" data-depth="1.15" role="button" tabindex="0">
                        <div>
                            <div class="ms-gp-index">01 · VISION</div>
                            <div class="ms-gp-title">IMAGE UNDERSTANDING</div>
                            <ul class="ms-gp-list">
                                <li>• Image recognition</li>
                                <li>• Visual text extraction</li>
                                <li>• Object identification</li>
                            </ul>
                        </div>
                        <div class="ms-gp-link">Open Image AI →</div>
                    </div>

                    <div class="ms-glass-panel ms-gp-2 js-route-text" data-depth="0.75" role="button" tabindex="0">
                        <div>
                            <div class="ms-gp-index">02 · DISCOURSE</div>
                            <div class="ms-gp-title">TEXT INTELLIGENCE</div>
                            <ul class="ms-gp-list">
                                <li>• Text summarisation</li>
                                <li>• Key information extraction</li>
                                <li>• Insight generation</li>
                            </ul>
                        </div>
                        <div class="ms-gp-link">Open Text AI →</div>
                    </div>

                    <div class="ms-pathway-spacer"></div>

                    <div class="ms-glass-panel ms-gp-3 js-route-document" data-depth="0.75" role="button" tabindex="0">
                        <div>
                            <div class="ms-gp-index">03 · DOCUMENTS</div>
                            <div class="ms-gp-title">DOCUMENT ANALYSIS</div>
                            <ul class="ms-gp-list">
                                <li>• PDF processing</li>
                                <li>• OCR fallback</li>
                                <li>• Document summarisation</li>
                            </ul>
                        </div>
                        <div class="ms-gp-link">Open Document AI →</div>
                    </div>

                    <div class="ms-glass-panel ms-gp-4 js-route-prompt-lab" data-depth="1.15" role="button" tabindex="0">
                        <div>
                            <div class="ms-gp-index">04 · OPTIMISATION</div>
                            <div class="ms-gp-title">PROMPT ENGINEERING</div>
                            <ul class="ms-gp-list">
                                <li>• Prompt optimisation</li>
                                <li>• Zero-shot prompting</li>
                                <li>• Few-shot prompting</li>
                                <li>• Context-aware prompting</li>
                            </ul>
                        </div>
                        <div class="ms-gp-link">Open Prompt Lab →</div>
                    </div>
                </div>

                <div class="ms-side-note ms-side-note--right">
                    Upload.<br/>Understand.<br/>Transform.
                    <div class="ms-side-rule"></div>
                </div>
            </div>

            <!-- 7. Bottom Statistics & Animated Scroll Indicator -->
            <div class="ms-hero-bottom">
                <div class="ms-stats-cluster">
                    <div class="ms-stat-item">
                        <span class="ms-stat-num" data-target="3" data-suffix="">3</span>
                        <span class="ms-stat-lbl">Input Formats</span>
                    </div>
                    <div class="ms-stat-div"></div>
                    <div class="ms-stat-item">
                        <span class="ms-stat-num" data-target="7" data-suffix="+">7+</span>
                        <span class="ms-stat-lbl">Prompting Techniques</span>
                    </div>
                </div>

                <button type="button" class="ms-scroll-btn js-scroll-three-ways" aria-label="Scroll down to explore modalities">
                    <span class="ms-scroll-circle">↓</span>
                    <span class="ms-scroll-txt">Scroll</span>
                </button>

                <div class="ms-stats-cluster ms-stats-cluster--right">
                    <div class="ms-stat-item">
                        <span class="ms-stat-num" data-target="28" data-suffix="">28</span>
                        <span class="ms-stat-lbl">Quick Mode Suggestions</span>
                    </div>
                    <div class="ms-stat-div"></div>
                    <div class="ms-stat-item">
                        <span class="ms-stat-num" data-target="1" data-suffix="">1</span>
                        <span class="ms-stat-lbl">Unified Intelligence Platform</span>
                    </div>
                </div>
            </div>
        </section>

        <!-- 9A. Three Ways to Understand (Video-Style Interactive Morphing Stage + 3 Cards) -->
        <section class="ms-section" id="ms-three-ways">
            <div class="ms-container">
                <div class="ms-sec-head ms-reveal">
                    <div class="ms-sec-kicker">THREE WAYS TO UNDERSTAND</div>
                    <h2 class="ms-sec-title">One Unified Pipeline for Every Medium</h2>
                    <p class="ms-sec-desc">
                        Select any modality below or cycle with the directional arrows to preview how MultiSense AI extracts structured facts, flags uncertainty, and preserves provenance.
                    </p>
                </div>

                <!-- Interactive Video-Inspired Showcase Stage -->
                <div class="ms-showcase ms-reveal" id="ms-showcase-stage" tabindex="0" aria-label="Modality Showcase Carousel">
                    <div class="ms-showcase-topbar" id="ms-sc-topbar" style="width:33.3%;"></div>
                    <img class="ms-showcase-bg" id="ms-sc-bg" src="{vision_uri}" alt="Active capability visual" />
                    <div class="ms-showcase-scrim"></div>

                    <div class="ms-showcase-left" id="ms-sc-left">
                        <div class="ms-sc-kicker" id="ms-sc-kicker">01 · VISION UNDERSTANDING</div>
                        <h3 class="ms-sc-title" id="ms-sc-title">IMAGE INTELLIGENCE</h3>
                        <p class="ms-sc-desc" id="ms-sc-desc">
                            Inspect photographs, thermal receipts, and visual notices with automated sharpness &amp; lighting diagnostics, optional OCR fallback, and region-cited Gemini Vision extraction.
                        </p>
                        <div class="ms-sc-pills" id="ms-sc-pills">
                            <span class="ms-sc-pill">PNG / JPG / WEBP</span>
                            <span class="ms-sc-pill">Sharpness Audit</span>
                            <span class="ms-sc-pill">OCR Fallback</span>
                        </div>
                        <button type="button" class="ms-sc-btn" id="ms-sc-cta">Explore Image Intelligence →</button>
                    </div>

                    <div class="ms-showcase-right">
                        <div class="ms-sc-cards">
                            <div class="ms-sc-card is-active js-slide-0" role="button" tabindex="0">
                                <img src="{vision_uri}" alt="Image Intelligence" />
                                <div class="ms-sc-card-inner">
                                    <div class="ms-sc-card-num">01 · VISION</div>
                                    <div class="ms-sc-card-title">IMAGE INTELLIGENCE</div>
                                </div>
                            </div>
                            <div class="ms-sc-card js-slide-1" role="button" tabindex="0">
                                <img src="{discourse_uri}" alt="Text Intelligence" />
                                <div class="ms-sc-card-inner">
                                    <div class="ms-sc-card-num">02 · DISCOURSE</div>
                                    <div class="ms-sc-card-title">TEXT INTELLIGENCE</div>
                                </div>
                            </div>
                            <div class="ms-sc-card js-slide-2" role="button" tabindex="0">
                                <img src="{docs_uri}" alt="Document Intelligence" />
                                <div class="ms-sc-card-inner">
                                    <div class="ms-sc-card-num">03 · DOCUMENTS</div>
                                    <div class="ms-sc-card-title">DOCUMENT INTELLIGENCE</div>
                                </div>
                            </div>
                        </div>

                        <div class="ms-sc-controls">
                            <button type="button" class="ms-sc-arrow js-slide-prev" aria-label="Previous modality">‹</button>
                            <button type="button" class="ms-sc-arrow js-slide-next" aria-label="Next modality">›</button>
                            <div class="ms-sc-track">
                                <div class="ms-sc-track-fill" id="ms-sc-track-fill" style="width:33.3%;"></div>
                            </div>
                            <div class="ms-sc-counter" id="ms-sc-counter">01</div>
                        </div>
                    </div>
                </div>

                <!-- Three Interactive Capability Cards -->
                <div class="ms-three-grid ms-reveal">
                    <div class="ms-way-card">
                        <img class="ms-way-media" src="{vision_uri}" alt="Image Intelligence Card" />
                        <div class="ms-way-body">
                            <div>
                                <div class="ms-way-title">IMAGE INTELLIGENCE</div>
                                <p class="ms-way-desc">Analyse photos, signs, diagrams, and receipts with visual quality checks, legible text transcription, and uncertainty flagging.</p>
                            </div>
                            <button type="button" class="ms-way-btn js-route-image">Explore Image AI →</button>
                        </div>
                    </div>
                    <div class="ms-way-card">
                        <img class="ms-way-media" src="{discourse_uri}" alt="Text Intelligence Card" />
                        <div class="ms-way-body">
                            <div>
                                <div class="ms-way-title">TEXT INTELLIGENCE</div>
                                <p class="ms-way-desc">Segment paragraphs cleanly, extract named entities, dates, and budgets, and uncover cross-paragraph contradictions.</p>
                            </div>
                            <button type="button" class="ms-way-btn js-route-text">Explore Text AI →</button>
                        </div>
                    </div>
                    <div class="ms-way-card">
                        <img class="ms-way-media" src="{docs_uri}" alt="Document Intelligence Card" />
                        <div class="ms-way-body">
                            <div>
                                <div class="ms-way-title">DOCUMENT INTELLIGENCE</div>
                                <p class="ms-way-desc">Parse multi-page PDFs with PyMuPDF, preserve exact page citations, and render scanned pages automatically for Gemini Vision.</p>
                            </div>
                            <button type="button" class="ms-way-btn js-route-document">Explore Document AI →</button>
                        </div>
                    </div>
                </div>
            </div>
        </section>

        <!-- 9B. How It Works Timeline -->
        <section class="ms-section ms-section--alt" id="ms-how-it-works">
            <div class="ms-container">
                <div class="ms-sec-head ms-reveal">
                    <div class="ms-sec-kicker">UNIFIED WORKFLOW</div>
                    <h2 class="ms-sec-title">How It Works</h2>
                    <p class="ms-sec-desc">
                        Every uploaded image, text passage, or PDF flows through one reproducible pipeline with strict schema validation and export readiness.
                    </p>
                </div>
                <div class="ms-timeline ms-reveal">
                    <div class="ms-step">
                        <div class="ms-step-num">01</div>
                        <div class="ms-step-title">Upload Information</div>
                        <div class="ms-step-desc">Drop PNG/JPG/WEBP images, TXT or pasted text, or digital and scanned PDF documents.</div>
                    </div>
                    <div class="ms-step">
                        <div class="ms-step-num">02</div>
                        <div class="ms-step-title">AI Understanding</div>
                        <div class="ms-step-desc">Preprocessors check image sharpness, segment paragraphs, render scanned PDFs, and query Gemini.</div>
                    </div>
                    <div class="ms-step">
                        <div class="ms-step-num">03</div>
                        <div class="ms-step-title">Information Extraction</div>
                        <div class="ms-step-desc">Pydantic schemas enforce structured JSON with source references and explicit null-safety.</div>
                    </div>
                    <div class="ms-step">
                        <div class="ms-step-num">04</div>
                        <div class="ms-step-title">Intelligent Insights</div>
                        <div class="ms-step-desc">Separates observed facts from AI interpretations, flags inconsistencies, and discloses limits.</div>
                    </div>
                    <div class="ms-step">
                        <div class="ms-step-num">05</div>
                        <div class="ms-step-title">Export Results</div>
                        <div class="ms-step-desc">Verify manually against original sources and export to JSON, CSV, 5-sheet Excel, or PDF.</div>
                    </div>
                </div>
            </div>
        </section>

        <!-- 9C. Prompt Engineering Feature Section -->
        <section class="ms-section" id="ms-prompt-spotlight">
            <div class="ms-container">
                <div class="ms-prompt-grid ms-reveal">
                    <div class="ms-prompt-visual">
                        <img src="{prompt_uri}" alt="Prompt Engineering Optics" />
                        <div class="ms-prompt-visual-overlay">
                            <div class="ms-sc-kicker">INTERACTIVE OPTIMISATION WORKSPACE</div>
                            <h3 class="ms-serif" style="font-size:2.1rem; line-height:1.05; margin:0 0 0.5rem 0; color:#FFFFFF;">Audit. Refine. Compare Live.</h3>
                            <p style="font-size:0.88rem; color:#E2E8F0; margin:0;">
                                Diagnose weaknesses against your actual uploaded input before running Original, Improved, and Custom prompts side by side.
                            </p>
                        </div>
                    </div>
                    <div>
                        <div class="ms-sec-kicker">PROMPT ENGINEERING LABORATORY</div>
                        <h2 class="ms-sec-title" style="margin-bottom:0.8rem;">Better Prompts. Deeper Intelligence.</h2>
                        <p class="ms-sec-desc" style="margin-bottom:0.5rem;">
                            Move beyond trial-and-error prompting. Let Gemini inspect your actual image, text, or PDF alongside your prompt and unlock tailored optimisations.
                        </p>
                        <div class="ms-tech-grid">
                            <div class="ms-tech-pill">
                                <strong>Manual Suggestion Mode</strong>
                                <span>Choose from 9 techniques + custom techniques with 4 input-grounded ideas each.</span>
                            </div>
                            <div class="ms-tech-pill">
                                <strong>Quick Mode (28 Suggestions)</strong>
                                <span>Automatically generate 4 actionable upgrades across all 7 core categories.</span>
                            </div>
                            <div class="ms-tech-pill">
                                <strong>Zero-Shot &amp; Few-Shot</strong>
                                <span>Sharpen task boundaries or anchor edge-case formatting with concrete examples.</span>
                            </div>
                            <div class="ms-tech-pill">
                                <strong>Contextual &amp; Evidence-Grounded</strong>
                                <span>Inject capture diagnostics and require page, paragraph, or visual region citations.</span>
                            </div>
                        </div>
                        <button type="button" class="ms-cta-primary js-route-prompt-lab">Open Prompt Engineering Lab →</button>
                    </div>
                </div>
            </div>
        </section>

        <!-- 9D. Final CTA -->
        <section class="ms-final-cta">
            <div class="ms-final-box ms-reveal">
                <div class="ms-sec-kicker">READY FOR REAL ANALYSIS</div>
                <h2 class="ms-sec-title">Your Information Has More to Reveal.</h2>
                <p class="ms-sec-desc" style="margin:0 auto 1.8rem auto;">
                    Bring your images, documents and ideas together. Let MultiSense AI uncover what matters.
                </p>
                <div class="ms-hero-ctas">
                    <button type="button" class="ms-cta-primary js-route-image">Start Your Analysis →</button>
                    <button type="button" class="ms-cta-secondary js-route-dashboard">Open Workspace Dashboard</button>
                </div>
            </div>
        </section>

    </div>
    """

    st.html(landing_markup)

    slides_json = json.dumps(
        [
            {
                "kicker": "01 · VISION UNDERSTANDING",
                "title": "IMAGE INTELLIGENCE",
                "desc": "Inspect photographs, thermal receipts, and visual notices with automated sharpness & lighting diagnostics, optional OCR fallback, and region-cited Gemini Vision extraction.",
                "pills": ["PNG / JPG / WEBP", "Sharpness Audit", "OCR Fallback"],
                "ctaText": "Explore Image Intelligence →",
                "bridge": "ms_bridge_image",
                "bg": vision_uri,
            },
            {
                "kicker": "02 · DISCOURSE UNDERSTANDING",
                "title": "TEXT INTELLIGENCE",
                "desc": "Segment unstructured memos and .TXT files into numbered paragraphs, extract entities, dates, and financial figures, and catch internal timeline contradictions.",
                "pills": ["Manual & .TXT", "Paragraph Grounding", "Contradiction Audit"],
                "ctaText": "Explore Text Intelligence →",
                "bridge": "ms_bridge_text",
                "bg": discourse_uri,
            },
            {
                "kicker": "03 · DOCUMENT UNDERSTANDING",
                "title": "DOCUMENT INTELLIGENCE",
                "desc": "Extract multi-page PDF text and metadata via PyMuPDF, detect scanned image-only pages automatically, and render high-DPI page views for multimodal Gemini comprehension.",
                "pills": ["Digital & Scanned PDF", "Page Provenance", "Table Extraction"],
                "ctaText": "Explore Document Intelligence →",
                "bridge": "ms_bridge_document",
                "bg": docs_uri,
            },
        ]
    )

    controller_html = f"""
    <script>
    (function() {{
        try {{
            const parentWin = window.parent;
            const doc = parentWin.document;

            // Collapse zero-height component host wrapper cleanly
            if (window.frameElement && window.frameElement.parentElement) {{
                window.frameElement.parentElement.style.cssText = 'height:0;min-height:0;margin:0;padding:0;overflow:hidden;';
            }}

            function initLandingController() {{
                const heroStage = doc.getElementById('ms-hero-stage');
                if (!heroStage) return false;

                // 0. Ensure hidden Streamlit bridge block is offscreen
                doc.querySelectorAll('[data-testid="stHorizontalBlock"]').forEach(function(blk) {{
                    if ((blk.innerText || '').includes('ms_bridge_home')) {{
                        blk.style.cssText = 'position:fixed;top:-9999px;left:-9999px;width:1px;height:1px;overflow:hidden;opacity:0;pointer-events:none;margin:0;padding:0;';
                    }}
                }});

                // 1. Real Streamlit Button Bridge Routing
                function triggerRoute(bridgeLabel) {{
                    const buttons = doc.querySelectorAll('button');
                    for (const btn of buttons) {{
                        if ((btn.innerText || '').trim() === bridgeLabel) {{
                            btn.click();
                            return true;
                        }}
                    }}
                    return false;
                }}

                function scrollToSection(id) {{
                    const target = doc.getElementById(id);
                    if (target) {{
                        target.scrollIntoView({{ behavior: 'smooth', block: 'start' }});
                    }}
                }}

                function toggleDrawer(forceState) {{
                    const drawer = doc.getElementById('ms-nav-drawer');
                    if (!drawer) return;
                    if (typeof forceState === 'boolean') {{
                        drawer.classList.toggle('is-open', forceState);
                    }} else {{
                        drawer.classList.toggle('is-open');
                    }}
                }}

                const routeMap = [
                    ['.js-route-home', 'ms_bridge_home'],
                    ['.js-route-dashboard', 'ms_bridge_dashboard'],
                    ['.js-route-image', 'ms_bridge_image'],
                    ['.js-route-text', 'ms_bridge_text'],
                    ['.js-route-document', 'ms_bridge_document'],
                    ['.js-route-prompt-lab', 'ms_bridge_prompt_lab'],
                    ['.js-route-validation', 'ms_bridge_validation'],
                    ['.js-route-export', 'ms_bridge_export'],
                    ['.js-route-about', 'ms_bridge_about'],
                    ['.js-route-theme', 'ms_bridge_theme']
                ];
                routeMap.forEach(function(pair) {{
                    doc.querySelectorAll(pair[0]).forEach(function(el) {{
                        el.onclick = function() {{ triggerRoute(pair[1]); }};
                    }});
                }});

                doc.querySelectorAll('.js-scroll-how').forEach(function(el) {{
                    el.onclick = function() {{
                        scrollToSection('ms-how-it-works');
                        toggleDrawer(false);
                    }};
                }});
                doc.querySelectorAll('.js-scroll-three-ways').forEach(function(el) {{
                    el.onclick = function() {{ scrollToSection('ms-three-ways'); }};
                }});
                doc.querySelectorAll('.js-drawer-toggle').forEach(function(el) {{
                    el.onclick = function() {{ toggleDrawer(); }};
                }});

                // 2. Sticky Navbar Scroll Blur
                function updateNavbarScroll() {{
                    const nav = doc.getElementById('ms-navbar');
                    const stMain = doc.querySelector('[data-testid="stMain"]');
                    const scrollTop = Math.max(parentWin.scrollY || 0, stMain ? stMain.scrollTop : 0);
                    if (nav) {{
                        nav.classList.toggle('ms-nav--scrolled', scrollTop > 32);
                    }}
                }}
                parentWin.addEventListener('scroll', updateNavbarScroll, {{ passive: true }});
                const stMainEl = doc.querySelector('[data-testid="stMain"]');
                if (stMainEl) stMainEl.addEventListener('scroll', updateNavbarScroll, {{ passive: true }});
                updateNavbarScroll();

                // 3. Mouse Parallax on Floating Glass Monoliths
                const panels = doc.querySelectorAll('.ms-glass-panel');
                const reducedMotion = parentWin.matchMedia && parentWin.matchMedia('(prefers-reduced-motion: reduce)').matches;
                if (panels.length && !reducedMotion) {{
                    heroStage.onmousemove = function(e) {{
                        const rect = heroStage.getBoundingClientRect();
                        const nx = ((e.clientX - rect.left) / Math.max(1, rect.width) - 0.5) * 2;
                        const ny = ((e.clientY - rect.top) / Math.max(1, rect.height) - 0.5) * 2;
                        parentWin.requestAnimationFrame(function() {{
                            panels.forEach(function(p) {{
                                const depth = parseFloat(p.getAttribute('data-depth') || '1');
                                p.style.setProperty('--px', (nx * 10 * depth).toFixed(1) + 'px');
                                p.style.setProperty('--py', (ny * 7 * depth).toFixed(1) + 'px');
                            }});
                        }});
                    }};
                    heroStage.onmouseleave = function() {{
                        panels.forEach(function(p) {{
                            p.style.setProperty('--px', '0px');
                            p.style.setProperty('--py', '0px');
                        }});
                    }};
                }}

                // 4. Scroll-Triggered Reveals & Animated Counters
                const revealEls = doc.querySelectorAll('.ms-reveal');
                if ('IntersectionObserver' in parentWin) {{
                    const io = new parentWin.IntersectionObserver(function(entries) {{
                        entries.forEach(function(entry) {{
                            if (entry.isIntersecting) {{
                                entry.target.classList.add('is-visible');
                                io.unobserve(entry.target);
                            }}
                        }});
                    }}, {{ threshold: 0.12 }});
                    revealEls.forEach(function(el) {{ io.observe(el); }});
                }} else {{
                    revealEls.forEach(function(el) {{ el.classList.add('is-visible'); }});
                }}

                if (!reducedMotion && !heroStage.dataset.counted) {{
                    heroStage.dataset.counted = '1';
                    doc.querySelectorAll('.ms-stat-num[data-target]').forEach(function(el) {{
                        const target = parseInt(el.getAttribute('data-target') || '0', 10);
                        const suffix = el.getAttribute('data-suffix') || '';
                        const steps = 16;
                        let step = 0;
                        const timer = setInterval(function() {{
                            step += 1;
                            el.textContent = String(Math.round((target * step) / steps)) + suffix;
                            if (step >= steps) {{
                                el.textContent = String(target) + suffix;
                                clearInterval(timer);
                            }}
                        }}, 28);
                    }});
                }}

                // 5. Video-Inspired Interactive Modality Showcase Slider
                const slides = {slides_json};
                parentWin._msSlide = parentWin._msSlide || 0;

                function setSlide(idx) {{
                    const n = slides.length;
                    const active = ((idx % n) + n) % n;
                    parentWin._msSlide = active;
                    const s = slides[active];

                    const bg = doc.getElementById('ms-sc-bg');
                    const kicker = doc.getElementById('ms-sc-kicker');
                    const title = doc.getElementById('ms-sc-title');
                    const desc = doc.getElementById('ms-sc-desc');
                    const pills = doc.getElementById('ms-sc-pills');
                    const cta = doc.getElementById('ms-sc-cta');
                    const topbar = doc.getElementById('ms-sc-topbar');
                    const track = doc.getElementById('ms-sc-track-fill');
                    const counter = doc.getElementById('ms-sc-counter');

                    if (bg) {{
                        bg.style.opacity = '0.35';
                        setTimeout(function() {{
                            bg.src = s.bg;
                            bg.style.opacity = '1';
                        }}, 110);
                    }}
                    if (kicker) kicker.textContent = s.kicker;
                    if (title) title.textContent = s.title;
                    if (desc) desc.textContent = s.desc;
                    if (pills) {{
                        pills.innerHTML = s.pills.map(function(p) {{
                            return '<span class="ms-sc-pill">' + p + '</span>';
                        }}).join('');
                    }}
                    if (cta) {{
                        cta.textContent = s.ctaText;
                        cta.onclick = function() {{ triggerRoute(s.bridge); }};
                    }}
                    const pct = (((active + 1) / n) * 100).toFixed(1) + '%';
                    if (topbar) topbar.style.width = pct;
                    if (track) track.style.width = pct;
                    if (counter) counter.textContent = '0' + String(active + 1);

                    doc.querySelectorAll('.ms-sc-card').forEach(function(card, cIdx) {{
                        card.classList.toggle('is-active', cIdx === active);
                    }});
                }}

                parentWin.msSetSlide = setSlide;
                parentWin.msNav = triggerRoute;
                parentWin.msScrollTo = scrollToSection;
                parentWin.msToggleDrawer = toggleDrawer;

                doc.querySelectorAll('.js-slide-0').forEach(function(el) {{ el.onclick = function() {{ setSlide(0); }}; }});
                doc.querySelectorAll('.js-slide-1').forEach(function(el) {{ el.onclick = function() {{ setSlide(1); }}; }});
                doc.querySelectorAll('.js-slide-2').forEach(function(el) {{ el.onclick = function() {{ setSlide(2); }}; }});
                doc.querySelectorAll('.js-slide-prev').forEach(function(el) {{ el.onclick = function() {{ setSlide((parentWin._msSlide || 0) - 1); }}; }});
                doc.querySelectorAll('.js-slide-next').forEach(function(el) {{ el.onclick = function() {{ setSlide((parentWin._msSlide || 0) + 1); }}; }});
                const ctaBtn = doc.getElementById('ms-sc-cta');
                if (ctaBtn) {{
                    ctaBtn.onclick = function() {{ triggerRoute(slides[parentWin._msSlide || 0].bridge); }};
                }}

                const stage = doc.getElementById('ms-showcase-stage');
                if (stage) {{
                    stage.onkeydown = function(e) {{
                        if (e.key === 'ArrowLeft') setSlide((parentWin._msSlide || 0) - 1);
                        if (e.key === 'ArrowRight') setSlide((parentWin._msSlide || 0) + 1);
                    }};
                    let sx = null;
                    stage.onpointerdown = function(e) {{ sx = e.clientX; }};
                    stage.onpointerup = function(e) {{
                        if (sx === null) return;
                        const dx = e.clientX - sx;
                        sx = null;
                        if (Math.abs(dx) > 55) {{
                            setSlide((parentWin._msSlide || 0) + (dx > 0 ? -1 : 1));
                        }}
                    }};
                }}
                return true;
            }}

            if (!initLandingController()) {{
                let tries = 0;
                const poller = setInterval(function() {{
                    tries += 1;
                    if (initLandingController() || tries > 30) {{
                        clearInterval(poller);
                    }}
                }}, 80);
            }}
        }} catch (err) {{
            console.error('MultiSense Landing controller error:', err);
        }}
    }})();
    </script>
    """
    components.html(controller_html, height=0)

