"""Tests for Gemini client orchestration, mocked API errors, and API key redaction."""

from __future__ import annotations

import json
from pathlib import Path
from types import SimpleNamespace

import pytest
from google.genai import errors as genai_errors

from config.settings import mask_api_key, sanitize_error_message
from modules.gemini_client import (
    InvalidAPIKeyError,
    MissingAPIKeyError,
    ModelConfigurationError,
    QuotaExceededError,
    RequestTimeoutError,
    analyze_document,
    analyze_image,
    analyze_text,
    process_input,
)


def _mock_json_payload(doc_type: str = "notice") -> str:
    return json.dumps(
        {
            "document_type": doc_type,
            "summary": "Mocked structured Gemini response for unit verification.",
            "key_information": [
                {
                    "field": "Event",
                    "value": "TechNova 2026",
                    "source_reference": "Top Banner",
                    "confidence": "high",
                }
            ],
            "explicit_facts": ["TechNova 2026 appears in top banner."],
            "ai_interpretations": ["Appears to be an academic symposium notice."],
            "entities": ["Horizon Institute of Technology"],
            "dates": ["18 December 2026"],
            "numbers": ["350"],
            "keywords": ["AI", "Symposium"],
            "observations": ["Clear layout."],
            "actionable_insights": ["Verify venue availability."],
            "potential_inconsistencies": [],
            "missing_information": [],
            "uncertainties": [],
            "potential_errors": [],
            "limitations": [],
            "overall_confidence": "high",
        }
    )


def _success_client_factory(doc_type: str = "notice"):
    class FakeModels:
        def generate_content(self, **kwargs):
            return SimpleNamespace(text=_mock_json_payload(doc_type=doc_type))

    return lambda api_key, timeout: SimpleNamespace(models=FakeModels())


def test_api_key_masking_and_sanitization() -> None:
    secret = "AIzaSyExampleSecretKey998877"
    assert mask_api_key(secret) == "••••8877"
    assert mask_api_key("") == "Not configured"
    cleaned = sanitize_error_message(
        f"Failed calling https://generativelanguage.googleapis.com?key={secret} with {secret}",
        api_key=secret,
    )
    assert secret not in cleaned
    assert "[REDACTED" in cleaned


def test_missing_api_key_raises_clear_error(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    monkeypatch.setattr("config.settings.ENV_FILE", tmp_path / "nonexistent.env")
    monkeypatch.setenv("GEMINI_API_KEY", "")
    monkeypatch.setenv("GOOGLE_API_KEY", "")
    from config.settings import reload_settings

    reload_settings()
    with pytest.raises(MissingAPIKeyError, match="GEMINI_API_KEY is not configured"):
        analyze_text("Sample text content.", api_key="")
    reload_settings()


def test_reusable_pipeline_with_mocked_gemini_sdk() -> None:
    fake_key = "AIzaTestDummyKeyForUnitTestOnly1234"

    img_res = analyze_image(
        Path("sample_inputs/images/test1_clear_notice_photo.png"),
        prompt_version="v3_advanced",
        api_key=fake_key,
        client_factory=_success_client_factory("poster"),
    )
    assert img_res.input_type == "image"
    assert img_res.document_type == "poster"
    assert img_res.key_information[0].verification_status == "unverified"

    txt_res = process_input(
        "text",
        Path("sample_inputs/text/test3_project_memo.txt"),
        prompt_version="v2_improved",
        api_key=fake_key,
        client_factory=_success_client_factory("memo"),
    )
    assert txt_res.input_type == "text"
    assert txt_res.prompt_version == "v2_improved"

    doc_res = analyze_document(
        Path("sample_inputs/documents/test5_scanned_invoice.pdf"),
        prompt_version="v3_advanced",
        api_key=fake_key,
        client_factory=_success_client_factory("scanned_invoice"),
    )
    assert doc_res.input_type == "document"
    assert doc_res.extraction_status == "partial_ocr_or_vision"


def test_error_classification_and_key_protection() -> None:
    fake_key = "AIzaTestDummyKeyForUnitTestOnly9999"

    def make_failing_factory(exc: Exception):
        class FailingModels:
            def generate_content(self, **kwargs):
                raise exc

        return lambda api_key, timeout: SimpleNamespace(models=FailingModels())

    with pytest.raises(InvalidAPIKeyError) as exc_info:
        analyze_text(
            "Hello world.",
            api_key=fake_key,
            client_factory=make_failing_factory(
                genai_errors.APIError(401, {"error": {"message": f"API key not valid: {fake_key}"}})
            ),
        )
    assert fake_key not in str(exc_info.value)

    with pytest.raises(QuotaExceededError):
        analyze_text(
            "Hello world.",
            api_key=fake_key,
            client_factory=make_failing_factory(
                genai_errors.APIError(429, {"error": {"message": "Quota exceeded for billing account"}})
            ),
        )

    with pytest.raises(ModelConfigurationError):
        analyze_text(
            "Hello world.",
            api_key=fake_key,
            client_factory=make_failing_factory(
                genai_errors.APIError(404, {"error": {"message": "Model not found"}})
            ),
        )

    with pytest.raises(RequestTimeoutError):
        analyze_text(
            "Hello world.",
            api_key=fake_key,
            client_factory=make_failing_factory(TimeoutError("Read timed out")),
        )
