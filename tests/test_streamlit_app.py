"""UI smoke, dark/light theme, carousel navigation, and Prompt Lab workflow tests."""

from __future__ import annotations

import json
from pathlib import Path

from streamlit.testing.v1 import AppTest

from modules.history_manager import HistoryManager
from modules.output_validator import build_analysis_result, parse_and_validate_payload
from modules.schemas import InputPromptAudit, PromptSuggestionItem, TechniqueSuggestionGroup


def _seed_test_db(db_path: Path) -> None:
    hm = HistoryManager(db_path=db_path)
    payload = parse_and_validate_payload(
        json.dumps(
            {
                "document_type": "memo",
                "summary": "Seeded record for UI smoke testing.",
                "key_information": [
                    {
                        "field": "Budget",
                        "value": "INR 12,000",
                        "source_reference": "Paragraph 2",
                        "confidence": "high",
                    }
                ],
                "entities": ["Aarav Sharma"],
                "dates": ["10 December 2026"],
                "numbers": ["12,000"],
                "keywords": ["Pilot"],
                "observations": ["Clean text memo."],
                "actionable_insights": ["Confirm deadline."],
                "potential_inconsistencies": ["22 Dec vs 19 Dec"],
                "missing_information": ["Batch C reviewer"],
                "uncertainties": [],
                "potential_errors": [],
                "limitations": [],
                "overall_confidence": "medium",
            }
        )
    )
    res = build_analysis_result(
        payload,
        file_name="test3_project_memo.txt",
        input_type="text",
        prompt_version="v3_advanced",
        prompt_label="Version 3 – Advanced",
        model_used="gemini-3.5-flash-lite",
        analysis_mode="Standard",
        user_instructions="",
        processing_time_ms=310,
    )
    hm.save_analysis(res)


def test_landing_page_routes_theme_and_all_pages(tmp_path: Path, monkeypatch) -> None:
    db_path = tmp_path / "ui_test.db"
    monkeypatch.setattr("config.settings.ENV_FILE", tmp_path / "nonexistent.env")
    monkeypatch.setenv("DATABASE_PATH", str(db_path))
    monkeypatch.setenv("GEMINI_API_KEY", "")
    from config.settings import reload_settings

    reload_settings()
    _seed_test_db(db_path)

    at = AppTest.from_file("app.py", default_timeout=15)
    at.run()
    assert not at.exception
    assert at.session_state["nav_page"] == "Home"

    # Toggle theme from Landing Page bridge button (Light -> Dark -> Light)
    theme_btn = [b for b in at.button if b.key == "land_nav_theme"][0]
    theme_btn.click().run()
    assert not at.exception
    assert at.session_state["theme_mode"] == "Dark"

    theme_btn2 = [b for b in at.button if b.key == "land_nav_theme"][0]
    theme_btn2.click().run()
    assert not at.exception
    assert at.session_state["theme_mode"] == "Light"

    # Click Landing Page bridge to Image AI -> navigates to Analyze Input / Image Analyzer
    img_btn = [b for b in at.button if b.key == "land_nav_image"][0]
    img_btn.click().run()
    assert not at.exception
    assert at.session_state["nav_page"] == "Analyze Input"
    assert at.session_state["analyze_tab"] == "Image Analyzer"

    # Return via persistent Workspace Top Bar to Home, then open Prompt Lab
    home_btn = [b for b in at.button if b.key == "top_go_home"][0]
    home_btn.click().run()
    assert not at.exception
    assert at.session_state["nav_page"] == "Home"

    plab_btn = [b for b in at.button if b.key == "land_nav_prompt_lab"][0]
    plab_btn.click().run()
    assert not at.exception
    assert at.session_state["nav_page"] == "Prompt Laboratory"

    # Switch to Dashboard and test Carousel Next / Prev / Dot navigation
    at.sidebar.radio[1].set_value("Dashboard").run()
    assert not at.exception
    assert at.session_state["carousel_index"] == 0
    next_btns = [b for b in at.button if b.key == "carousel_next_btn"]
    assert len(next_btns) == 1
    next_btns[0].click().run()
    assert not at.exception
    assert at.session_state["carousel_index"] == 1

    prev_btns = [b for b in at.button if b.key == "carousel_prev_btn"]
    prev_btns[0].click().run()
    assert not at.exception
    assert at.session_state["carousel_index"] == 0

    dot3 = [b for b in at.button if b.key == "car_dot_2"]
    dot3[0].click().run()
    assert not at.exception
    assert at.session_state["carousel_index"] == 2

    # Switch through every navigation page cleanly
    pages = [
        "Home",
        "Dashboard",
        "Analyze Input",
        "Results & History",
        "Prompt Laboratory",
        "Validation & Testing",
        "Export Center",
        "About & Limitations",
    ]
    for page in pages:
        at.sidebar.radio[1].set_value(page).run()
        assert not at.exception, f"Exception on page '{page}': {at.exception}"

    # Verify Dark theme toggle works cleanly and emits full token CSS + styled tables + reduced-motion
    at.sidebar.radio[0].set_value("Dark").run()
    assert not at.exception
    dark_css = "\n".join(m.value for m in at.markdown)
    assert "#090E1A" in dark_css
    assert "#F1F5F9" in dark_css
    assert "prefers-reduced-motion" in dark_css
    assert "@media (max-width: 900px)" in dark_css
    assert '[data-testid="stRadioGroup"]' in dark_css
    assert "textarea:disabled" in dark_css
    assert '[data-testid="stAlertContainer"]:has([data-testid="stAlertContentWarning"])' in dark_css
    assert "#2B1F0A" in dark_css
    assert "#FEF3C7" in dark_css
    assert '[data-testid="stBaseButton-primary"] [data-testid="stMarkdownContainer"] p' in dark_css

    # Switch back to Light mode and confirm Light tokens & primary button white text apply
    at.sidebar.radio[0].set_value("Light").run()
    assert not at.exception
    light_css = "\n".join(m.value for m in at.markdown)
    assert "#F4F7FB" in light_css
    assert '[data-testid="stBaseButton-primary"] [data-testid="stMarkdownContainer"] p' in light_css
    assert "#FFFFFF" in light_css
    assert "#78350F" in light_css

    # Verify Analyze Input sub-modes render without exceptions
    at.sidebar.radio[1].set_value("Analyze Input").run()
    for mode in ("Image Analyzer", "Text Analyzer", "Document Analyzer"):
        at.radio[0].set_value(mode).run()
        assert not at.exception, f"Exception on mode '{mode}': {at.exception}"


def test_prompt_lab_cancel_clears_selections_and_preserves_original(tmp_path: Path, monkeypatch) -> None:
    db_path = tmp_path / "ui_lab_test.db"
    monkeypatch.setattr("config.settings.ENV_FILE", tmp_path / "nonexistent.env")
    monkeypatch.setenv("DATABASE_PATH", str(db_path))
    monkeypatch.setenv("GEMINI_API_KEY", "")
    from config.settings import reload_settings

    reload_settings()

    at = AppTest.from_file("app.py", default_timeout=15)
    at.run()
    at.sidebar.radio[1].set_value("Prompt Laboratory").run()
    assert not at.exception

    # Initially Manual & Quick Mode buttons are locked until input analysis completes
    btn_manual = [b for b in at.button if b.key == "btn_unlock_manual"][0]
    btn_quick = [b for b in at.button if b.key == "btn_unlock_quick"][0]
    assert btn_manual.disabled is True
    assert btn_quick.disabled is True

    # Simulate unlocked state after input analysis + manual suggestions with selections
    original_prompt_text = "My preserved baseline prompt for image inspection."
    at.session_state["plab_original_prompt"] = original_prompt_text
    at.session_state["plab_current_editor"] = original_prompt_text
    at.session_state["plab_audit"] = InputPromptAudit(
        detected_input_type="notice image",
        subject_and_purpose="Campus symposium notice",
        content_highlights=["Date 18 Dec 2026"],
        current_prompt_strengths=["Readable baseline"],
        prompt_weaknesses=["Missing region citations"],
        accuracy_improvement_opportunities=["Add evidence grounding"],
    )
    at.session_state["plab_mode"] = "manual_suggestions"
    at.session_state["plab_manual_groups"] = [
        TechniqueSuggestionGroup(
            technique="Zero-Shot Prompting",
            suggestions=[
                PromptSuggestionItem(
                    suggestion_id=f"man_t1_s{i}",
                    technique="Zero-Shot Prompting",
                    title=f"Sug {i}",
                    prompt_modification=f"Mod {i}",
                    why_useful=f"Why {i}",
                    example_instruction=f"Ex {i}",
                )
                for i in range(1, 5)
            ],
        )
    ]
    at.session_state["plab_manual_selected_ids"] = {"man_t1_s1", "man_t1_s2"}
    at.session_state["plab_man_chk_man_t1_s1"] = True
    at.session_state["plab_man_chk_man_t1_s2"] = True
    at.run()
    assert not at.exception

    # Click Cancel button -> must clear selections, preserve original prompt, and enter manual_editor
    cancel_btn = [b for b in at.button if b.key == "btn_man_cancel_bottom"][0]
    cancel_btn.click().run()
    assert not at.exception
    assert at.session_state["plab_mode"] == "manual_editor"
    assert len(at.session_state["plab_manual_selected_ids"]) == 0
    assert at.session_state["plab_man_chk_man_t1_s1"] is False
    assert at.session_state["plab_man_chk_man_t1_s2"] is False
    assert at.session_state["plab_original_prompt"] == original_prompt_text
    assert at.session_state["plab_improved_prompt"] == ""


def test_ws_uploader_state_transitions_and_inline_media() -> None:
    import base64
    from utils.cloud_io import UploadedMemoryFile, apply_ws_uploader_action

    sample_b64 = base64.b64encode(b"hello-multisense").decode("ascii")
    second_b64 = base64.b64encode(b"second-file").decode("ascii")

    # Single-file set
    stored = apply_ws_uploader_action(
        [],
        {"op": "set", "items": [{"id": "f1", "name": "note.txt", "type": "text/plain", "data_b64": sample_b64}]},
        multiple=False,
    )
    assert len(stored) == 1
    assert stored[0].name == "note.txt"
    assert stored[0].getvalue() == b"hello-multisense"

    # Multi-file add, remove, clear + ignore invalid base64
    multi = apply_ws_uploader_action(
        stored,
        {
            "op": "add",
            "items": [
                {"id": "f2", "name": "img.png", "type": "image/png", "data_b64": second_b64},
                {"id": "bad", "name": "bad.bin", "data_b64": "not!!valid!!b64"},
            ],
        },
        multiple=True,
    )
    assert [f.name for f in multi] == ["note.txt", "img.png"]

    after_rm = apply_ws_uploader_action(multi, {"op": "remove", "id": "f1"}, multiple=True)
    assert [f.name for f in after_rm] == ["img.png"]

    cleared = apply_ws_uploader_action(after_rm, {"op": "clear"}, multiple=True)
    assert cleared == []
