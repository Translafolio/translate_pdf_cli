# Copyright (c) 2026 Jhonatan Nunez. All rights reserved.
from pathlib import Path

import pytest
from translate_pdf.sdk.v1 import Language, OCRDpi, OcrProviderType

from translate_pdf_cli.shared.errors.model.cli_error import CliError
from translate_pdf_cli.shared.errors.model.exit_code import ExitCode
from translate_pdf_cli.translation.model.model_role import ModelRole
from translate_pdf_cli.translation.utils.model_settings import (
    configured_model,
    model_settings,
    role_variable,
)
from translate_pdf_cli.translation.utils.settings import (
    build_sdk_config,
    fonts_directory,
)

from .conftest import translate_arguments


def test_role_variable() -> None:
    assert (
        role_variable(ModelRole.FONT_SELECTION, "MODEL")
        == "TRANSLATE_PDF_FONT_SELECTION_MODEL"
    )


def test_model_settings_empty() -> None:
    assert model_settings(ModelRole.OCR) == {}
    assert configured_model(ModelRole.OCR) is None


def test_model_settings_shared(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("TRANSLATE_PDF_API_BASE", "http://localhost:11434")
    monkeypatch.setenv("API_KEY_LLM", "shared-key")
    monkeypatch.setenv("TRANSLATE_PDF_OCR_API_BASE", "")
    assert model_settings(ModelRole.OCR) == {
        "api_base": "http://localhost:11434",
        "api_key": "shared-key",
    }


def test_model_settings_per_role(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("TRANSLATE_PDF_API_BASE", "http://localhost:11434")
    monkeypatch.setenv("TRANSLATE_PDF_LAYOUT_MODEL", "openai/gpt-4o-mini")
    monkeypatch.setenv("TRANSLATE_PDF_LAYOUT_API_BASE", "https://api.example.com")
    monkeypatch.setenv("TRANSLATE_PDF_LAYOUT_API_KEY", "role-key")
    monkeypatch.setenv("TRANSLATE_PDF_LAYOUT_CONTEXT_WINDOW_TOKENS", "8000")
    monkeypatch.setenv("TRANSLATE_PDF_LAYOUT_MAX_OUTPUT_TOKENS", "1000")
    assert model_settings(ModelRole.LAYOUT) == {
        "model": "openai/gpt-4o-mini",
        "api_base": "https://api.example.com",
        "api_key": "role-key",
        "context_window_tokens": 8000,
        "max_output_tokens": 1000,
    }


def test_model_settings_bad_integer(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("TRANSLATE_PDF_OCR_MAX_OUTPUT_TOKENS", "lots")
    with pytest.raises(CliError, match="TRANSLATE_PDF_OCR_MAX_OUTPUT_TOKENS"):
        model_settings(ModelRole.OCR)


def test_fonts_directory(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    assert fonts_directory().name == "fonts"
    monkeypatch.setenv("TRANSLATE_PDF_FONTS_DIRECTORY", str(tmp_path))
    assert fonts_directory() == tmp_path.resolve()
    monkeypatch.setenv("TRANSLATE_PDF_FONTS_DIRECTORY", str(tmp_path / "missing"))
    with pytest.raises(CliError, match="not a directory") as raised:
        fonts_directory()
    assert raised.value.exit_code is ExitCode.CONFIGURATION


def test_build_sdk_config_defaults() -> None:
    config = build_sdk_config(translate_arguments())
    assert config.ocr_provider is OcrProviderType.RAPIDOCR
    assert config.ocr.ocr_language is Language.JAPANESE
    assert config.ocr.ocr_dpi is OCRDpi.MEDIUM
    assert config.source_language is Language.JAPANESE
    assert config.target_language is Language.ENGLISH
    assert config.text2pdf.llm is None
    assert config.text2pdf.layout is None
    assert config.text2pdf.font_selection is None
    assert config.text2pdf.preserve_style
    assert config.text2pdf.fonts_directory.name == "fonts"
    assert config.pages is None
    assert config.series is None


def test_build_sdk_config_options(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("TRANSLATE_PDF_TRANSLATION_MODEL", "deepseek/deepseek-chat")
    monkeypatch.setenv("TRANSLATE_PDF_LETTERING_MODEL", "ollama_chat/gemma4:12b")
    arguments = translate_arguments(
        "--no-cache",
        "--pages=2,4",
        "--series=One Piece",
        "--skip-translation",
        "--ocr-provider=llm_ocr",
        "--ocr-dpi=low",
        "--ocr-workers=4",
        "--min-text-length=10",
        "--min-drawings=50",
        "--min-image-coverage=0.25",
        "--background-color=#ffffff",
        "--background-opacity=0.5",
        "--text-color=#000000",
        "--font-family=Anime Ace",
        "--font-size=11.5",
        "--box-padding=0",
        "--no-preserve-style",
        "--translate-artwork-lettering",
        "--debug-overlay",
    )
    config = build_sdk_config(arguments)
    assert config.no_cache
    assert config.skip_translation
    assert config.pages == (2, 4)
    assert config.series == "One Piece"
    assert config.ocr_provider is OcrProviderType.LLM_OCR
    assert config.ocr.ocr_dpi is OCRDpi.LOW
    assert config.ocr.max_workers == 4
    assert config.ocr.minimum_extracted_text_length == 10
    assert config.ocr.minimum_drawing_count_for_ocr == 50
    assert config.ocr.minimum_image_coverage_for_ocr == 0.25
    assert config.translation.model == "deepseek/deepseek-chat"
    text2pdf = config.text2pdf
    assert text2pdf.llm is not None
    assert text2pdf.llm.model == "ollama_chat/gemma4:12b"
    assert text2pdf.background_color == "#ffffff"
    assert text2pdf.background_opacity == 0.5
    assert text2pdf.text_color == "#000000"
    assert text2pdf.font_family == "Anime Ace"
    assert text2pdf.font_size == 11.5
    assert text2pdf.box_padding_rem == 0
    assert not text2pdf.preserve_style
    assert text2pdf.translate_artwork_lettering
    assert text2pdf.debug_mode


def test_build_sdk_config_names_rejected_role(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("TRANSLATE_PDF_FONT_SELECTION_MODEL", "openai/gpt-4o-mini")
    monkeypatch.setenv("TRANSLATE_PDF_FONT_SELECTION_API_BASE", "http://example.com")
    with pytest.raises(CliError, match="TRANSLATE_PDF_FONT_SELECTION_") as raised:
        build_sdk_config(translate_arguments())
    assert raised.value.exit_code is ExitCode.CONFIGURATION


def test_build_sdk_config_library_rejects_value() -> None:
    with pytest.raises(ValueError, match="background_color"):
        build_sdk_config(translate_arguments("--background-color=red"))
