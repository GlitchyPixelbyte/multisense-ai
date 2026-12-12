"""Unified Dark/Light theme tokens, interactive animations, and styled HTML components."""

from __future__ import annotations

import html
import pandas as pd
import streamlit as st


def get_theme_tokens(theme_mode: str = "Light") -> dict[str, str]:
    """Return semantic color tokens maintaining strong hierarchy and contrast."""
    if theme_mode == "Dark":
        return {
            "color_scheme": "dark",
            "bg_app": "#090E1A",
            "bg_sidebar": "#0D1526",
            "bg_surface": "#111A2E",
            "bg_surface_alt": "#16223B",
            "bg_card": "linear-gradient(150deg, #142038 0%, #0E1729 100%)",
            "bg_hero": "radial-gradient(circle at 12% 18%, rgba(56, 189, 248, 0.20), transparent 46%), radial-gradient(circle at 86% 24%, rgba(99, 102, 241, 0.22), transparent 44%), linear-gradient(135deg, #0D1628 0%, #131F38 52%, #0B1220 100%)",
            "bg_input": "#0C1322",
            "bg_disabled": "#131C30",
            "bg_popover": "#15213A",
            "bg_button": "#182642",
            "bg_button_hover": "#213358",
            "bg_primary": "#2563EB",
            "bg_primary_hover": "#1D4ED8",
            "text_on_primary": "#FFFFFF",
            "bg_selected": "rgba(56, 189, 248, 0.16)",
            "border": "#263656",
            "border_strong": "#3B527E",
            "text_primary": "#F1F5F9",
            "text_secondary": "#CBD5E1",
            "text_muted": "#A5B4CB",
            "accent": "#38BDF8",
            "accent_2": "#818CF8",
            "accent_soft": "rgba(56, 189, 248, 0.14)",
            "code_bg": "#0B1120",
            "code_text": "#E2E8F0",
            "token_key": "#7DD3FC",
            "token_str": "#86EFAC",
            "token_num": "#FDBA74",
            "token_punct": "#CBD5E1",
            "warn_bg": "#2B1F0A",
            "warn_border": "#F59E0B",
            "warn_text": "#FEF3C7",
            "alert_info_bg": "#0E223D",
            "alert_info_border": "#38BDF8",
            "alert_info_text": "#E0F2FE",
            "alert_info_icon": "#38BDF8",
            "alert_warn_bg": "#2B1F0A",
            "alert_warn_border": "#F59E0B",
            "alert_warn_text": "#FEF3C7",
            "alert_warn_icon": "#FBBF24",
            "alert_ok_bg": "#0B291D",
            "alert_ok_border": "#22C55E",
            "alert_ok_text": "#DCFCE7",
            "alert_ok_icon": "#4ADE80",
            "alert_err_bg": "#331218",
            "alert_err_border": "#EF4444",
            "alert_err_text": "#FEE2E2",
            "alert_err_icon": "#F87171",
            "table_header_bg": "#172540",
            "table_row_even": "#131E34",
            "table_row_hover": "#1B2A47",
            "shadow_card": "0 12px 30px rgba(2, 6, 23, 0.45)",
            "shadow_active": "0 18px 40px rgba(56, 189, 248, 0.16)",
        }

    return {
        "color_scheme": "light",
        "bg_app": "#F4F7FB",
        "bg_sidebar": "#FFFFFF",
        "bg_surface": "#FFFFFF",
        "bg_surface_alt": "#EEF3FA",
        "bg_card": "linear-gradient(150deg, #FFFFFF 0%, #F8FAFC 100%)",
        "bg_hero": "radial-gradient(circle at 12% 18%, rgba(37, 99, 235, 0.12), transparent 46%), radial-gradient(circle at 86% 24%, rgba(14, 165, 233, 0.13), transparent 44%), linear-gradient(135deg, #FFFFFF 0%, #EFF5FF 54%, #F8FAFC 100%)",
        "bg_input": "#FFFFFF",
        "bg_disabled": "#F1F5F9",
        "bg_popover": "#FFFFFF",
        "bg_button": "#FFFFFF",
        "bg_button_hover": "#F1F5F9",
        "bg_primary": "#1D4ED8",
        "bg_primary_hover": "#1E40AF",
        "text_on_primary": "#FFFFFF",
        "bg_selected": "rgba(29, 78, 216, 0.08)",
        "border": "#D5DFEC",
        "border_strong": "#94A3B8",
        "text_primary": "#0F172A",
        "text_secondary": "#334155",
        "text_muted": "#475569",
        "accent": "#1D4ED8",
        "accent_2": "#0284C7",
        "accent_soft": "rgba(29, 78, 216, 0.08)",
        "code_bg": "#EDF2F7",
        "code_text": "#0F172A",
        "token_key": "#0369A1",
        "token_str": "#15803D",
        "token_num": "#B45309",
        "token_punct": "#475569",
        "warn_bg": "#FFFBEB",
        "warn_border": "#F59E0B",
        "warn_text": "#78350F",
        "alert_info_bg": "#EFF6FF",
        "alert_info_border": "#93C5FD",
        "alert_info_text": "#1E3A8A",
        "alert_info_icon": "#1D4ED8",
        "alert_warn_bg": "#FFFBEB",
        "alert_warn_border": "#F59E0B",
        "alert_warn_text": "#78350F",
        "alert_warn_icon": "#D97706",
        "alert_ok_bg": "#ECFDF5",
        "alert_ok_border": "#6EE7B7",
        "alert_ok_text": "#064E3B",
        "alert_ok_icon": "#059669",
        "alert_err_bg": "#FEF2F2",
        "alert_err_border": "#FCA5A5",
        "alert_err_text": "#7F1D1D",
        "alert_err_icon": "#DC2626",
        "table_header_bg": "#E8EFF8",
        "table_row_even": "#F8FAFC",
        "table_row_hover": "#EEF4FC",
        "shadow_card": "0 8px 24px rgba(15, 23, 42, 0.06)",
        "shadow_active": "0 14px 32px rgba(29, 78, 216, 0.14)",
    }


def apply_theme(theme_mode: str = "Light") -> None:
    """Inject full Dark/Light token CSS, accessible contrast rules, and lightweight transitions."""
    t = get_theme_tokens(theme_mode)

    st.markdown(
        f"""
        <style>
        :root {{
            color-scheme: {t['color_scheme']};
            --ms-bg-app: {t['bg_app']};
            --ms-bg-surface: {t['bg_surface']};
            --ms-bg-surface-alt: {t['bg_surface_alt']};
            --ms-border: {t['border']};
            --ms-text-primary: {t['text_primary']};
            --ms-text-secondary: {t['text_secondary']};
            --ms-text-muted: {t['text_muted']};
            --ms-accent: {t['accent']};
            --ms-accent-soft: {t['accent_soft']};
        }}

        /* Animations & Reduced Motion */
        @keyframes msFadeSlideIn {{
            from {{ opacity: 0; transform: translateY(8px); }}
            to {{ opacity: 1; transform: translateY(0); }}
        }}
        @keyframes msHeroDrift {{
            0% {{ background-position: 0% 50%; }}
            50% {{ background-position: 100% 50%; }}
            100% {{ background-position: 0% 50%; }}
        }}
        @keyframes msPulseRing {{
            0% {{ box-shadow: 0 0 0 0 rgba(56, 189, 248, 0.45); }}
            70% {{ box-shadow: 0 0 0 10px rgba(56, 189, 248, 0); }}
            100% {{ box-shadow: 0 0 0 0 rgba(56, 189, 248, 0); }}
        }}
        @media (prefers-reduced-motion: reduce) {{
            *, *::before, *::after {{
                animation-duration: 0.01ms !important;
                animation-iteration-count: 1 !important;
                transition-duration: 0.01ms !important;
                scroll-behavior: auto !important;
            }}
        }}

        /* App & Layout Chrome */
        html, body, .stApp, [data-testid="stAppViewContainer"], [data-testid="stMain"] {{
            background-color: {t['bg_app']} !important;
            color: {t['text_primary']} !important;
            color-scheme: {t['color_scheme']} !important;
        }}
        [data-testid="stMainBlockContainer"] {{
            animation: msFadeSlideIn 0.28s cubic-bezier(0.16, 1, 0.3, 1);
        }}
        header[data-testid="stHeader"],
        [data-testid="stAppHeader"],
        [data-testid="stToolbar"] {{
            background-color: {t['bg_app']} !important;
            color: {t['text_primary']} !important;
        }}
        header[data-testid="stHeader"] button,
        header[data-testid="stHeader"] svg,
        [data-testid="stToolbar"] button,
        [data-testid="stToolbar"] svg,
        [data-testid="stExpandSidebarButton"] svg,
        [data-testid="stMainMenuButton"] svg {{
            color: {t['text_primary']} !important;
            fill: {t['text_primary']} !important;
        }}
        section[data-testid="stSidebar"], [data-testid="stSidebarContent"] {{
            background-color: {t['bg_sidebar']} !important;
            color: {t['text_primary']} !important;
            border-right: 1px solid {t['border']} !important;
        }}

        /* Hierarchy: Headings (Primary), Body/Descriptions (Secondary/Primary), Metadata (Muted) */
        .stApp h1, .stApp h2, .stApp h3, .stApp h4, .stApp h5, .stApp h6,
        [data-testid="stHeading"],
        [data-testid="stHeading"] *,
        [data-testid="stHeadingWithActionElements"],
        [data-testid="stHeadingWithActionElements"] *,
        section[data-testid="stSidebar"] h1,
        section[data-testid="stSidebar"] h2,
        section[data-testid="stSidebar"] h3,
        section[data-testid="stSidebar"] h4 {{
            color: {t['text_primary']} !important;
        }}
        [data-testid="stMarkdown"],
        [data-testid="stMarkdownContainer"],
        [data-testid="stMarkdownContainer"] p,
        [data-testid="stMarkdownContainer"] li,
        [data-testid="stMarkdownContainer"] span,
        [data-testid="stMarkdownContainer"] div {{
            color: {t['text_secondary']} !important;
        }}
        [data-testid="stMarkdownContainer"] strong,
        [data-testid="stMarkdownContainer"] b,
        [data-testid="stMarkdownContainer"] h1,
        [data-testid="stMarkdownContainer"] h2,
        [data-testid="stMarkdownContainer"] h3,
        [data-testid="stMarkdownContainer"] h4 {{
            color: {t['text_primary']} !important;
        }}
        [data-testid="stText"],
        [data-testid="stText"] pre {{
            color: {t['text_primary']} !important;
        }}
        [data-testid="stMarkdownContainer"] a {{
            color: {t['accent']} !important;
        }}
        [data-testid="stMarkdownContainer"] code {{
            background-color: {t['code_bg']} !important;
            color: {t['code_text']} !important;
            border: 1px solid {t['border']} !important;
            padding: 0.1rem 0.35rem;
            border-radius: 5px;
        }}
        [data-testid="stCaptionContainer"],
        [data-testid="stCaptionContainer"] *,
        [data-testid="stCaptionContainer"] [data-testid="stMarkdownContainer"],
        [data-testid="stCaptionContainer"] [data-testid="stMarkdownContainer"] p,
        [data-testid="stCaptionContainer"] [data-testid="stMarkdownContainer"] span,
        [data-testid="stImageCaption"],
        [data-testid="stImageCaption"] *,
        .stApp small {{
            color: {t['text_muted']} !important;
            opacity: 1 !important;
        }}
        hr, [data-testid="stDivider"] {{
            border-color: {t['border']} !important;
        }}

        /* Code & JSON */
        [data-testid="stCode"],
        [data-testid="stCode"] > div,
        [data-testid="stCode"] pre {{
            background-color: {t['code_bg']} !important;
            color: {t['code_text']} !important;
            border: 1px solid {t['border']} !important;
            border-radius: 10px !important;
        }}
        [data-testid="stCode"] code,
        [data-testid="stCode"] span {{
            color: {t['code_text']} !important;
            background-color: transparent !important;
        }}
        [data-testid="stCode"] .token.property,
        [data-testid="stCode"] .token.keyword,
        [data-testid="stCode"] .token.tag {{
            color: {t['token_key']} !important;
        }}
        [data-testid="stCode"] .token.string,
        [data-testid="stCode"] .token.attr-value {{
            color: {t['token_str']} !important;
        }}
        [data-testid="stCode"] .token.number,
        [data-testid="stCode"] .token.boolean {{
            color: {t['token_num']} !important;
        }}
        [data-testid="stCode"] .token.punctuation {{
            color: {t['token_punct']} !important;
        }}

        [data-testid="stJson"],
        [data-testid="stJson"] .react-json-view {{
            background-color: {t['bg_surface']} !important;
            color: {t['text_primary']} !important;
            border: 1px solid {t['border']} !important;
            border-radius: 10px !important;
            padding: 0.65rem !important;
        }}
        [data-testid="stJson"] span,
        [data-testid="stJson"] div {{
            color: {t['text_primary']} !important;
            background-color: transparent !important;
        }}
        [data-testid="stJson"] .object-key {{
            color: {t['token_key']} !important;
        }}
        [data-testid="stJson"] .string-value {{
            color: {t['token_str']} !important;
        }}
        [data-testid="stJson"] .variable-value {{
            color: {t['token_num']} !important;
        }}

        /* Labels, Radio, Checkbox & Inputs */
        [data-testid="stWidgetLabel"],
        [data-testid="stWidgetLabel"] *,
        [data-testid="stWidgetLabel"] [data-testid="stMarkdownContainer"] p,
        [data-testid="stWidgetLabel"] [data-testid="stMarkdownContainer"] span {{
            color: {t['text_primary']} !important;
            font-weight: 500;
            opacity: 1 !important;
        }}
        [data-testid="stRadio"] label,
        [data-testid="stRadio"] label *,
        [data-testid="stRadio"] label [data-testid="stMarkdownContainer"] p,
        [data-testid="stRadioGroup"],
        [data-testid="stRadioGroup"] *,
        [data-testid="stRadioGroup"] [data-testid="stMarkdownContainer"] p,
        [data-baseweb="radio"] *,
        [data-baseweb="checkbox"] *,
        [data-testid="stCheckbox"] label,
        [data-testid="stCheckbox"] label *,
        [data-testid="stCheckbox"] label [data-testid="stMarkdownContainer"] p,
        [data-testid="stCheckBox"] label,
        [data-testid="stCheckBox"] label *,
        [data-testid="stCheckBox"] label [data-testid="stMarkdownContainer"] p {{
            color: {t['text_secondary']} !important;
            opacity: 1 !important;
        }}
        [data-testid="stRadio"] label:has(input:checked) *,
        [data-testid="stRadio"] label:has(input:checked) [data-testid="stMarkdownContainer"] p,
        [data-testid="stCheckbox"] label:has(input:checked) *,
        [data-testid="stCheckbox"] label:has(input:checked) [data-testid="stMarkdownContainer"] p {{
            color: {t['text_primary']} !important;
            font-weight: 600;
        }}

        input, textarea,
        [data-baseweb="input"],
        [data-baseweb="input"] input,
        [data-baseweb="textarea"],
        [data-baseweb="textarea"] textarea,
        [data-baseweb="base-input"] {{
            background-color: {t['bg_input']} !important;
            color: {t['text_primary']} !important;
            border-color: {t['border']} !important;
            -webkit-text-fill-color: {t['text_primary']} !important;
            transition: border-color 0.18s ease, box-shadow 0.18s ease;
        }}
        input:focus, textarea:focus,
        [data-baseweb="input"]:focus-within,
        [data-baseweb="textarea"]:focus-within {{
            border-color: {t['accent']} !important;
            box-shadow: 0 0 0 2px {t['accent_soft']} !important;
        }}
        input:disabled, textarea:disabled,
        [data-baseweb="input"] input:disabled,
        [data-baseweb="textarea"] textarea:disabled {{
            background-color: {t['bg_disabled']} !important;
            color: {t['text_secondary']} !important;
            -webkit-text-fill-color: {t['text_secondary']} !important;
            opacity: 0.94 !important;
        }}
        [data-baseweb="input"] button,
        [data-baseweb="input"] svg,
        [data-testid="stNumberInput"] button,
        [data-testid="stNumberInput"] svg {{
            color: {t['text_secondary']} !important;
            fill: {t['text_secondary']} !important;
            background-color: transparent !important;
        }}
        input::placeholder, textarea::placeholder {{
            color: {t['text_muted']} !important;
            opacity: 1 !important;
            -webkit-text-fill-color: {t['text_muted']} !important;
        }}

        /* Dropdowns, Selectboxes, Popovers, Dialogs & Tooltips */
        [data-baseweb="select"] > div {{
            background-color: {t['bg_input']} !important;
            border-color: {t['border']} !important;
            color: {t['text_primary']} !important;
            transition: border-color 0.18s ease;
        }}
        [data-baseweb="select"] > div:hover {{
            border-color: {t['border_strong']} !important;
        }}
        [data-baseweb="select"] span,
        [data-baseweb="select"] div,
        [data-baseweb="select"] input {{
            color: {t['text_primary']} !important;
            -webkit-text-fill-color: {t['text_primary']} !important;
        }}
        [data-baseweb="select"] svg {{
            fill: {t['text_secondary']} !important;
            color: {t['text_secondary']} !important;
        }}
        [data-baseweb="tag"] {{
            background-color: {t['accent_soft']} !important;
            color: {t['text_primary']} !important;
            border: 1px solid {t['border']} !important;
        }}
        [data-baseweb="tag"] span, [data-baseweb="tag"] svg {{
            color: {t['text_primary']} !important;
            fill: {t['text_primary']} !important;
        }}
        [data-baseweb="popover"],
        [data-baseweb="popover"] > div,
        [data-baseweb="menu"],
        [data-testid="stPopoverBody"],
        [data-baseweb="modal"] > div,
        [data-testid="stDialog"] > div,
        [role="dialog"],
        ul[role="listbox"],
        ul[role="listbox"] li,
        [role="option"],
        [data-testid="stMainMenuList"],
        [data-testid="stTooltipContent"] {{
            background-color: {t['bg_popover']} !important;
            color: {t['text_primary']} !important;
            border-color: {t['border']} !important;
        }}
        [role="option"] *,
        [role="dialog"] *,
        [role="dialog"] [data-testid="stMarkdownContainer"] p,
        [data-testid="stPopoverBody"] *,
        [data-testid="stPopoverBody"] [data-testid="stMarkdownContainer"] p,
        [data-testid="stTooltipContent"] *,
        [data-testid="stTooltipContent"] [data-testid="stMarkdownContainer"] p,
        [data-testid="stMainMenuList"] * {{
            color: {t['text_primary']} !important;
        }}
        [role="option"]:hover,
        [role="option"][aria-selected="true"],
        ul[role="listbox"] li:hover {{
            background-color: {t['bg_surface_alt']} !important;
            color: {t['text_primary']} !important;
        }}

        /* Tabs */
        [data-testid="stTabs"] [role="tablist"] {{
            border-bottom: 1px solid {t['border']} !important;
            gap: 0.35rem;
        }}
        [data-testid="stTabs"] [role="tab"] {{
            color: {t['text_muted']} !important;
            background-color: transparent !important;
            border-radius: 8px 8px 0 0 !important;
            transition: color 0.18s ease, background-color 0.18s ease;
        }}
        [data-testid="stTabs"] [role="tab"] *,
        [data-testid="stTabs"] [role="tab"] [data-testid="stMarkdownContainer"] p,
        [data-testid="stTabs"] [role="tab"] [data-testid="stMarkdownContainer"] span {{
            color: inherit !important;
        }}
        [data-testid="stTabs"] [role="tab"]:hover {{
            color: {t['text_primary']} !important;
            background-color: {t['bg_surface_alt']} !important;
        }}
        [data-testid="stTabs"] [role="tab"][aria-selected="true"],
        [data-testid="stTabs"] [role="tab"][aria-selected="true"] [data-testid="stMarkdownContainer"] p {{
            color: {t['accent']} !important;
            background-color: {t['accent_soft']} !important;
            border-bottom: 2px solid {t['accent']} !important;
            font-weight: 600 !important;
        }}

        /* Buttons (Hover, Focus, Active, Disabled) — high specificity beats [data-testid="stMarkdownContainer"] p */
        [data-testid="stBaseButton-secondary"],
        [data-testid="stBaseButton-tertiary"],
        [data-testid="stDownloadButton"] button,
        [data-testid="stFormSubmitButton"] button:not([kind="primary"]) {{
            background-color: {t['bg_button']} !important;
            color: {t['text_primary']} !important;
            border: 1px solid {t['border']} !important;
            border-radius: 10px !important;
            transition: transform 0.16s ease, border-color 0.18s ease, background-color 0.18s ease, box-shadow 0.18s ease;
        }}
        [data-testid="stBaseButton-secondary"]:hover:not(:disabled),
        [data-testid="stBaseButton-tertiary"]:hover:not(:disabled),
        [data-testid="stDownloadButton"] button:hover:not(:disabled),
        [data-testid="stFormSubmitButton"] button:not([kind="primary"]):hover:not(:disabled) {{
            background-color: {t['bg_button_hover']} !important;
            border-color: {t['accent']} !important;
            transform: translateY(-1px);
            box-shadow: 0 4px 12px rgba(15, 23, 42, 0.12);
        }}
        [data-testid="stBaseButton-secondary"]:focus-visible,
        [data-testid="stBaseButton-primary"]:focus-visible,
        [data-testid="stDownloadButton"] button:focus-visible {{
            outline: 2px solid {t['accent']} !important;
            outline-offset: 2px;
        }}
        [data-testid="stBaseButton-secondary"] *,
        [data-testid="stBaseButton-secondary"] p,
        [data-testid="stBaseButton-secondary"] span,
        [data-testid="stBaseButton-secondary"] [data-testid="stMarkdownContainer"],
        [data-testid="stBaseButton-secondary"] [data-testid="stMarkdownContainer"] p,
        [data-testid="stBaseButton-tertiary"] *,
        [data-testid="stBaseButton-tertiary"] p,
        [data-testid="stBaseButton-tertiary"] [data-testid="stMarkdownContainer"] p,
        [data-testid="stDownloadButton"] button *,
        [data-testid="stDownloadButton"] button [data-testid="stMarkdownContainer"] p,
        [data-testid="stFormSubmitButton"] button:not([kind="primary"]) [data-testid="stMarkdownContainer"] p {{
            color: {t['text_primary']} !important;
            -webkit-text-fill-color: {t['text_primary']} !important;
        }}
        [data-testid="stBaseButton-secondary"] svg,
        [data-testid="stBaseButton-tertiary"] svg {{
            fill: {t['text_primary']} !important;
            color: {t['text_primary']} !important;
        }}
        [data-testid="stBaseButton-primary"],
        button[kind="primary"],
        [data-testid="stFormSubmitButton"] button[kind="primary"] {{
            background-color: {t['bg_primary']} !important;
            border: 1px solid {t['bg_primary']} !important;
            color: {t['text_on_primary']} !important;
            border-radius: 10px !important;
            transition: transform 0.16s ease, background-color 0.18s ease, box-shadow 0.18s ease;
        }}
        [data-testid="stBaseButton-primary"]:hover:not(:disabled),
        button[kind="primary"]:hover:not(:disabled),
        [data-testid="stFormSubmitButton"] button[kind="primary"]:hover:not(:disabled) {{
            background-color: {t['bg_primary_hover']} !important;
            border-color: {t['bg_primary_hover']} !important;
            transform: translateY(-1px);
            box-shadow: 0 6px 18px rgba(37, 99, 235, 0.30);
        }}
        [data-testid="stBaseButton-primary"] *,
        [data-testid="stBaseButton-primary"] p,
        [data-testid="stBaseButton-primary"] span,
        [data-testid="stBaseButton-primary"] div,
        [data-testid="stBaseButton-primary"] [data-testid="stMarkdownContainer"],
        [data-testid="stBaseButton-primary"] [data-testid="stMarkdownContainer"] p,
        [data-testid="stBaseButton-primary"] [data-testid="stMarkdownContainer"] span,
        button[kind="primary"] *,
        button[kind="primary"] [data-testid="stMarkdownContainer"] p,
        [data-testid="stFormSubmitButton"] button[kind="primary"] *,
        [data-testid="stFormSubmitButton"] button[kind="primary"] [data-testid="stMarkdownContainer"] p {{
            color: {t['text_on_primary']} !important;
            -webkit-text-fill-color: {t['text_on_primary']} !important;
        }}
        [data-testid="stBaseButton-primary"] svg,
        button[kind="primary"] svg {{
            fill: {t['text_on_primary']} !important;
            color: {t['text_on_primary']} !important;
        }}
        button:disabled {{
            opacity: 0.56 !important;
            cursor: not-allowed !important;
            transform: none !important;
        }}

        /* Metrics, Expanders, Forms, Spinner & File Uploader */
        div[data-testid="stMetric"] {{
            background: {t['bg_card']} !important;
            border: 1px solid {t['border']} !important;
            border-radius: 14px !important;
            padding: 0.85rem 1rem !important;
            box-shadow: {t['shadow_card']};
        }}
        [data-testid="stMetricLabel"],
        [data-testid="stMetricLabel"] *,
        [data-testid="stMetricLabel"] [data-testid="stMarkdownContainer"] p,
        [data-testid="stMetricDelta"] * {{
            color: {t['text_muted']} !important;
            opacity: 1 !important;
        }}
        [data-testid="stMetricValue"],
        [data-testid="stMetricValue"] * {{
            color: {t['text_primary']} !important;
        }}

        [data-testid="stExpander"],
        [data-testid="stExpander"] details,
        [data-testid="stExpanderDetails"] {{
            background-color: {t['bg_surface']} !important;
            border-color: {t['border']} !important;
            border-radius: 12px !important;
            color: {t['text_primary']} !important;
        }}
        [data-testid="stExpander"] summary,
        [data-testid="stExpander"] summary *,
        [data-testid="stExpander"] summary [data-testid="stMarkdownContainer"] p {{
            background-color: transparent !important;
            color: {t['text_primary']} !important;
            fill: {t['text_primary']} !important;
        }}
        [data-testid="stForm"] {{
            background-color: {t['bg_surface']} !important;
            border: 1px solid {t['border']} !important;
            border-radius: 12px !important;
            padding: 1rem !important;
        }}
        [data-testid="stProgress"] *,
        [data-testid="stProgress"] [data-testid="stMarkdownContainer"] p,
        [data-testid="stSpinner"] *,
        [data-testid="stSpinner"] [data-testid="stMarkdownContainer"] p,
        [data-testid="stToast"] *,
        [data-testid="stToast"] [data-testid="stMarkdownContainer"] p {{
            color: {t['text_primary']} !important;
        }}
        [data-testid="stToast"] {{
            background-color: {t['bg_popover']} !important;
            border: 1px solid {t['border']} !important;
        }}

        [data-testid="stFileUploader"] section,
        [data-testid="stFileUploaderDropzone"] {{
            background-color: {t['bg_input']} !important;
            border: 1.5px dashed {t['border_strong']} !important;
            border-radius: 12px !important;
            color: {t['text_primary']} !important;
            transition: border-color 0.2s ease, transform 0.18s ease, box-shadow 0.2s ease;
        }}
        [data-testid="stFileUploaderDropzone"]:hover {{
            border-color: {t['accent']} !important;
            transform: translateY(-1px);
            box-shadow: {t['shadow_card']};
        }}
        [data-testid="stFileUploader"] span,
        [data-testid="stFileUploader"] small,
        [data-testid="stFileUploader"] p,
        [data-testid="stFileUploaderFileName"],
        [data-testid="stFileChip"],
        [data-testid="stFileChip"] *,
        [data-testid="stFileChipName"],
        [data-testid="stFileChipInfo"] {{
            color: {t['text_secondary']} !important;
        }}
        [data-testid="stFileUploader"] button {{
            background-color: {t['bg_button']} !important;
            border-color: {t['border']} !important;
            color: {t['text_primary']} !important;
        }}

        /* Alerts — style outer stAlertContainer directly with solid opaque colors and beat stMarkdownContainer p */
        [data-testid="stAlert"] {{
            background-color: transparent !important;
        }}
        [data-testid="stAlertContainer"] {{
            border-radius: 10px !important;
            opacity: 1 !important;
        }}
        [data-testid="stAlertContentInfo"],
        [data-testid="stAlertContentWarning"],
        [data-testid="stAlertContentSuccess"],
        [data-testid="stAlertContentError"] {{
            background-color: transparent !important;
        }}

        [data-testid="stAlertContainer"]:has([data-testid="stAlertContentInfo"]),
        div[data-baseweb="notification"][kind="info"] {{
            background-color: {t['alert_info_bg']} !important;
            border: 1px solid {t['alert_info_border']} !important;
            color: {t['alert_info_text']} !important;
        }}
        [data-testid="stAlertContainer"]:has([data-testid="stAlertContentInfo"]) *,
        [data-testid="stAlertContainer"]:has([data-testid="stAlertContentInfo"]) [data-testid="stMarkdownContainer"],
        [data-testid="stAlertContainer"]:has([data-testid="stAlertContentInfo"]) [data-testid="stMarkdownContainer"] p,
        [data-testid="stAlertContainer"]:has([data-testid="stAlertContentInfo"]) [data-testid="stMarkdownContainer"] li,
        [data-testid="stAlertContainer"]:has([data-testid="stAlertContentInfo"]) [data-testid="stMarkdownContainer"] span,
        [data-testid="stAlertContainer"]:has([data-testid="stAlertContentInfo"]) [data-testid="stMarkdownContainer"] strong,
        [data-testid="stAlertContentInfo"] * {{
            color: {t['alert_info_text']} !important;
            opacity: 1 !important;
        }}
        [data-testid="stAlertContainer"]:has([data-testid="stAlertContentInfo"]) [data-testid="stAlertDynamicIcon"] svg {{
            color: {t['alert_info_icon']} !important;
            fill: {t['alert_info_icon']} !important;
        }}

        [data-testid="stAlertContainer"]:has([data-testid="stAlertContentWarning"]),
        div[data-baseweb="notification"][kind="warning"] {{
            background-color: {t['alert_warn_bg']} !important;
            border: 1px solid {t['alert_warn_border']} !important;
            color: {t['alert_warn_text']} !important;
        }}
        [data-testid="stAlertContainer"]:has([data-testid="stAlertContentWarning"]) *,
        [data-testid="stAlertContainer"]:has([data-testid="stAlertContentWarning"]) [data-testid="stMarkdownContainer"],
        [data-testid="stAlertContainer"]:has([data-testid="stAlertContentWarning"]) [data-testid="stMarkdownContainer"] p,
        [data-testid="stAlertContainer"]:has([data-testid="stAlertContentWarning"]) [data-testid="stMarkdownContainer"] li,
        [data-testid="stAlertContainer"]:has([data-testid="stAlertContentWarning"]) [data-testid="stMarkdownContainer"] span,
        [data-testid="stAlertContainer"]:has([data-testid="stAlertContentWarning"]) [data-testid="stMarkdownContainer"] strong,
        [data-testid="stAlertContentWarning"] * {{
            color: {t['alert_warn_text']} !important;
            opacity: 1 !important;
        }}
        [data-testid="stAlertContainer"]:has([data-testid="stAlertContentWarning"]) [data-testid="stAlertDynamicIcon"] svg {{
            color: {t['alert_warn_icon']} !important;
            fill: {t['alert_warn_icon']} !important;
        }}

        [data-testid="stAlertContainer"]:has([data-testid="stAlertContentSuccess"]),
        div[data-baseweb="notification"][kind="positive"] {{
            background-color: {t['alert_ok_bg']} !important;
            border: 1px solid {t['alert_ok_border']} !important;
            color: {t['alert_ok_text']} !important;
        }}
        [data-testid="stAlertContainer"]:has([data-testid="stAlertContentSuccess"]) *,
        [data-testid="stAlertContainer"]:has([data-testid="stAlertContentSuccess"]) [data-testid="stMarkdownContainer"],
        [data-testid="stAlertContainer"]:has([data-testid="stAlertContentSuccess"]) [data-testid="stMarkdownContainer"] p,
        [data-testid="stAlertContainer"]:has([data-testid="stAlertContentSuccess"]) [data-testid="stMarkdownContainer"] li,
        [data-testid="stAlertContainer"]:has([data-testid="stAlertContentSuccess"]) [data-testid="stMarkdownContainer"] span,
        [data-testid="stAlertContainer"]:has([data-testid="stAlertContentSuccess"]) [data-testid="stMarkdownContainer"] strong,
        [data-testid="stAlertContentSuccess"] * {{
            color: {t['alert_ok_text']} !important;
            opacity: 1 !important;
        }}
        [data-testid="stAlertContainer"]:has([data-testid="stAlertContentSuccess"]) [data-testid="stAlertDynamicIcon"] svg {{
            color: {t['alert_ok_icon']} !important;
            fill: {t['alert_ok_icon']} !important;
        }}

        [data-testid="stAlertContainer"]:has([data-testid="stAlertContentError"]),
        div[data-baseweb="notification"][kind="negative"] {{
            background-color: {t['alert_err_bg']} !important;
            border: 1px solid {t['alert_err_border']} !important;
            color: {t['alert_err_text']} !important;
        }}
        [data-testid="stAlertContainer"]:has([data-testid="stAlertContentError"]) *,
        [data-testid="stAlertContainer"]:has([data-testid="stAlertContentError"]) [data-testid="stMarkdownContainer"],
        [data-testid="stAlertContainer"]:has([data-testid="stAlertContentError"]) [data-testid="stMarkdownContainer"] p,
        [data-testid="stAlertContainer"]:has([data-testid="stAlertContentError"]) [data-testid="stMarkdownContainer"] li,
        [data-testid="stAlertContainer"]:has([data-testid="stAlertContentError"]) [data-testid="stMarkdownContainer"] span,
        [data-testid="stAlertContainer"]:has([data-testid="stAlertContentError"]) [data-testid="stMarkdownContainer"] strong,
        [data-testid="stAlertContentError"] * {{
            color: {t['alert_err_text']} !important;
            opacity: 1 !important;
        }}
        [data-testid="stAlertContainer"]:has([data-testid="stAlertContentError"]) [data-testid="stAlertDynamicIcon"] svg {{
            color: {t['alert_err_icon']} !important;
            fill: {t['alert_err_icon']} !important;
        }}

        [data-testid="stAlertContainer"] [data-testid="stMarkdownContainer"] code {{
            background-color: {t['code_bg']} !important;
            color: {t['code_text']} !important;
            border: 1px solid {t['border']} !important;
        }}

        /* Custom Theme-Aware Data Tables */
        .ms-table-wrap {{
            width: 100%;
            overflow-x: auto;
            overflow-y: auto;
            border: 1px solid {t['border']};
            border-radius: 12px;
            background: {t['bg_surface']};
            box-shadow: {t['shadow_card']};
            margin-bottom: 0.75rem;
        }}
        table.ms-table {{
            width: 100%;
            border-collapse: collapse;
            font-size: 0.87rem;
            text-align: left;
            color: {t['text_secondary']};
        }}
        table.ms-table thead th {{
            position: sticky;
            top: 0;
            background: {t['table_header_bg']};
            color: {t['text_primary']};
            font-weight: 600;
            font-size: 0.8rem;
            letter-spacing: 0.02em;
            text-transform: uppercase;
            padding: 0.7rem 0.85rem;
            border-bottom: 1px solid {t['border']};
            white-space: nowrap;
        }}
        table.ms-table tbody td {{
            padding: 0.65rem 0.85rem;
            border-bottom: 1px solid {t['border']};
            vertical-align: top;
            color: {t['text_secondary']};
            line-height: 1.45;
        }}
        table.ms-table tbody tr:nth-child(even) {{
            background: {t['table_row_even']};
        }}
        table.ms-table tbody tr:hover {{
            background: {t['table_row_hover']};
        }}

        /* Cinematic Hero, Floating Depth Cards & Carousel Stage */
        .ms-cinema-hero {{
            position: relative;
            overflow: hidden;
            background: {t['bg_hero']};
            background-size: 200% 200%;
            animation: msHeroDrift 16s ease infinite;
            border: 1px solid {t['border']};
            border-radius: 22px;
            padding: 2rem 2.1rem 2.6rem 2.1rem;
            box-shadow: {t['shadow_card']};
            margin-bottom: -1.4rem;
        }}
        .ms-cinema-grid {{
            position: absolute;
            inset: 0;
            background-image: linear-gradient(to right, {t['border']} 1px, transparent 1px),
                              linear-gradient(to bottom, {t['border']} 1px, transparent 1px);
            background-size: 42px 42px;
            opacity: 0.20;
            pointer-events: none;
        }}
        .ms-cinema-content {{
            position: relative;
            z-index: 2;
            max-width: 820px;
        }}
        .ms-eyebrow {{
            display: inline-flex;
            align-items: center;
            gap: 0.45rem;
            padding: 0.25rem 0.75rem;
            border-radius: 999px;
            background: {t['accent_soft']};
            border: 1px solid {t['border']};
            color: {t['accent']};
            font-size: 0.76rem;
            font-weight: 700;
            letter-spacing: 0.06em;
            text-transform: uppercase;
            margin-bottom: 0.75rem;
        }}
        .ms-cinema-title {{
            font-size: clamp(1.65rem, 3vw, 2.35rem);
            font-weight: 800;
            letter-spacing: -0.03em;
            line-height: 1.15;
            color: {t['text_primary']};
            margin: 0 0 0.55rem 0;
        }}
        .ms-cinema-lead {{
            font-size: 1rem;
            line-height: 1.55;
            color: {t['text_secondary']};
            margin: 0;
        }}

        /* Floating Overlapping Capability Deck */
        .ms-float-deck {{
            position: relative;
            z-index: 4;
            padding: 0 1.25rem;
            margin-bottom: 1.1rem;
        }}
        .ms-float-card {{
            background: {t['bg_card']};
            border: 1px solid {t['border']};
            border-radius: 16px;
            padding: 1.1rem 1.15rem;
            box-shadow: {t['shadow_card']};
            transition: transform 0.24s cubic-bezier(0.16, 1, 0.3, 1), border-color 0.2s ease, box-shadow 0.24s ease;
            height: 100%;
        }}
        .ms-float-card:hover {{
            transform: translateY(-5px);
            border-color: {t['accent']};
            box-shadow: {t['shadow_active']};
        }}
        .ms-float-tag {{
            font-size: 0.72rem;
            font-weight: 700;
            letter-spacing: 0.06em;
            text-transform: uppercase;
            color: {t['accent']};
            margin-bottom: 0.35rem;
        }}
        .ms-float-title {{
            font-size: 1.04rem;
            font-weight: 700;
            color: {t['text_primary']};
            margin-bottom: 0.3rem;
        }}
        .ms-float-desc {{
            font-size: 0.85rem;
            line-height: 1.45;
            color: {t['text_muted']};
        }}

        /* Interactive Carousel Cards */
        .ms-carousel-card {{
            background: {t['bg_card']};
            border: 1px solid {t['border']};
            border-radius: 16px;
            padding: 1.15rem 1.25rem;
            transition: transform 0.28s cubic-bezier(0.16, 1, 0.3, 1), opacity 0.24s ease, border-color 0.22s ease, box-shadow 0.28s ease;
            min-height: 185px;
        }}
        .ms-carousel-card--side {{
            transform: scale(0.95);
            opacity: 0.76;
            box-shadow: {t['shadow_card']};
        }}
        .ms-carousel-card--side:hover {{
            opacity: 0.96;
            transform: scale(0.97) translateY(-2px);
            border-color: {t['border_strong']};
        }}
        .ms-carousel-card--active {{
            transform: scale(1.01) translateY(-4px);
            opacity: 1;
            border: 1.5px solid {t['accent']};
            box-shadow: {t['shadow_active']};
        }}
        .ms-dot-bar {{
            display: flex;
            align-items: center;
            justify-content: center;
            gap: 0.45rem;
            padding: 0.45rem 0;
        }}
        .ms-dot {{
            width: 8px;
            height: 8px;
            border-radius: 999px;
            background: {t['border_strong']};
            transition: width 0.2s ease, background 0.2s ease;
        }}
        .ms-dot--active {{
            width: 24px;
            background: {t['accent']};
        }}

        /* Suggestion & Prompt Cards */
        .ms-sug-card {{
            background: {t['bg_surface']};
            border: 1px solid {t['border']};
            border-radius: 14px;
            padding: 0.95rem 1.05rem;
            margin-bottom: 0.65rem;
            transition: transform 0.18s ease, border-color 0.18s ease, box-shadow 0.18s ease, background 0.18s ease;
        }}
        .ms-sug-card:hover {{
            transform: translateY(-2px);
            border-color: {t['border_strong']};
            box-shadow: {t['shadow_card']};
        }}
        .ms-sug-card--selected {{
            background: {t['bg_selected']};
            border: 1.5px solid {t['accent']};
            box-shadow: {t['shadow_active']};
        }}
        .ms-sug-title {{
            font-size: 0.96rem;
            font-weight: 700;
            color: {t['text_primary']};
            margin-bottom: 0.3rem;
        }}
        .ms-sug-mod {{
            font-size: 0.87rem;
            color: {t['text_secondary']};
            margin-bottom: 0.35rem;
            line-height: 1.45;
        }}
        .ms-sug-meta {{
            font-size: 0.8rem;
            color: {t['text_muted']};
            line-height: 1.4;
        }}
        .ms-ai-pulse {{
            display: inline-flex;
            align-items: center;
            gap: 0.5rem;
            padding: 0.35rem 0.85rem;
            border-radius: 999px;
            background: {t['accent_soft']};
            border: 1px solid {t['accent']};
            color: {t['text_primary']};
            font-size: 0.82rem;
            font-weight: 600;
            animation: msPulseRing 1.8s infinite;
        }}

        /* Standard Page Header, Cards & Banners */
        .ms-hero {{
            background: {t['bg_card']};
            border: 1px solid {t['border']};
            border-radius: 16px;
            padding: 1.25rem 1.5rem;
            margin-bottom: 1.1rem;
            box-shadow: {t['shadow_card']};
        }}
        .ms-hero-title {{
            font-size: 1.5rem;
            font-weight: 700;
            letter-spacing: -0.02em;
            color: {t['text_primary']};
            margin: 0 0 0.25rem 0;
        }}
        .ms-hero-sub {{
            font-size: 0.94rem;
            color: {t['text_secondary']};
            margin: 0;
        }}
        .ms-card {{
            background: {t['bg_card']};
            border: 1px solid {t['border']};
            border-radius: 14px;
            padding: 1.05rem 1.2rem;
            margin-bottom: 0.85rem;
            box-shadow: {t['shadow_card']};
            transition: transform 0.2s ease, border-color 0.2s ease;
        }}
        .ms-card:hover {{
            transform: translateY(-2px);
            border-color: {t['accent']};
        }}
        .ms-metric-label {{
            font-size: 0.76rem;
            text-transform: uppercase;
            letter-spacing: 0.05em;
            color: {t['text_muted']};
            margin-bottom: 0.25rem;
            font-weight: 600;
        }}
        .ms-metric-val {{
            font-size: 1.7rem;
            font-weight: 700;
            color: {t['text_primary']};
            line-height: 1.15;
        }}
        .ms-metric-foot {{
            font-size: 0.8rem;
            color: {t['text_muted']};
            margin-top: 0.35rem;
        }}
        .ms-badge {{
            display: inline-block;
            padding: 0.18rem 0.6rem;
            border-radius: 999px;
            font-size: 0.75rem;
            font-weight: 600;
            background: {t['accent_soft']};
            color: {t['accent']};
            border: 1px solid {t['border']};
            margin-right: 0.35rem;
            margin-bottom: 0.25rem;
        }}
        .ms-warn-banner {{
            background: {t['warn_bg']};
            border-left: 4px solid {t['warn_border']};
            border-radius: 10px;
            padding: 0.85rem 1rem;
            color: {t['warn_text']};
            font-size: 0.88rem;
            margin-bottom: 1rem;
        }}
        .ms-warn-banner strong {{
            color: {t['warn_text']};
        }}
        .ms-section-box {{
            background: {t['bg_surface_alt']};
            border: 1px solid {t['border']};
            border-radius: 12px;
            padding: 0.95rem 1.05rem;
            margin-bottom: 0.75rem;
            color: {t['text_primary']};
            line-height: 1.55;
        }}

        @media (max-width: 900px) {{
            .ms-cinema-hero {{
                padding: 1.35rem 1.25rem 1.75rem 1.25rem;
                margin-bottom: 0.75rem;
            }}
            .ms-float-deck {{
                padding: 0;
            }}
        }}
        </style>
        """,
        unsafe_allow_html=True,
    )


def render_page_header(title: str, subtitle: str, badges: list[str] | None = None) -> None:
    """Render a consistent top SaaS card header."""
    badge_html = ""
    if badges:
        badge_html = "<div style='margin-top:0.65rem;'>" + "".join(
            f"<span class='ms-badge'>{html.escape(b)}</span>" for b in badges
        ) + "</div>"

    st.markdown(
        f"""
        <div class="ms-hero">
            <div class="ms-hero-title">{html.escape(title)}</div>
            <p class="ms-hero-sub">{html.escape(subtitle)}</p>
            {badge_html}
        </div>
        """,
        unsafe_allow_html=True,
    )


def render_metric_card(label: str, value: str | int, footnote: str = "") -> None:
    """Render a styled metric card with clear typographic hierarchy."""
    foot_html = f"<div class='ms-metric-foot'>{html.escape(footnote)}</div>" if footnote else ""
    st.markdown(
        f"""
        <div class="ms-card">
            <div class="ms-metric-label">{html.escape(label)}</div>
            <div class="ms-metric-val">{html.escape(str(value))}</div>
            {foot_html}
        </div>
        """,
        unsafe_allow_html=True,
    )


def render_privacy_banner() -> None:
    """Display pre-upload privacy and verification warning."""
    st.markdown(
        """
        <div class="ms-warn-banner">
            <strong>Privacy &amp; Data Transmission Notice:</strong> Uploaded images, text, and PDFs are sent to
            Google's Gemini API for processing and may be handled under Google's applicable API terms and retention
            policies. <strong>Do not upload confidential personal, banking, medical, or unauthorized sensitive records.</strong>
            All AI outputs require human verification before academic or operational use.
        </div>
        """,
        unsafe_allow_html=True,
    )


def render_styled_table(df: pd.DataFrame, max_height_px: int = 380) -> None:
    """Render an accessible, theme-aware HTML table with crisp Dark and Light contrast."""
    if df is None or df.empty:
        st.caption("No rows to display.")
        return

    headers_html = "".join(f"<th>{html.escape(str(col))}</th>" for col in df.columns)
    rows_html_parts: list[str] = []
    for _, row in df.iterrows():
        cells = "".join(f"<td>{html.escape('' if pd.isna(val) else str(val))}</td>" for val in row.tolist())
        rows_html_parts.append(f"<tr>{cells}</tr>")

    st.markdown(
        f"""
        <div class="ms-table-wrap" style="max-height:{max_height_px}px;">
            <table class="ms-table">
                <thead><tr>{headers_html}</tr></thead>
                <tbody>{''.join(rows_html_parts)}</tbody>
            </table>
        </div>
        """,
        unsafe_allow_html=True,
    )
