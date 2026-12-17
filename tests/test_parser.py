# Copyright (c) 2026 Jhonatan Nunez. All rights reserved.
from pathlib import Path

import pytest
from translate_pdf.sdk.v1 import GlossaryTermKind, Language, OCRDpi, OcrProviderType

from translate_pdf_cli.arguments.utils.parser import parse_arguments

from .conftest import glossary_request, series_request, translate_request


def test_translate_defaults() -> None:
    request = translate_request()
    assert request.input == Path("in.pdf")
    assert request.output == Path("out.pdf")
    assert request.source is Language.JAPANESE
    assert request.target is Language.ENGLISH
    assert request.ocr_provider is OcrProviderType.RAPIDOCR
    assert not request.force
    assert not request.skip_translation
    assert request.pages is None
    assert request.ocr_dpi is None
    assert request.preserve_style is None


def test_translate_options() -> None:
    request = translate_request(
        "--pages=1,3-4",
        "--series=One Piece",
        "--ocr-dpi=high",
        "--ocr-provider=llm_ocr",
        "--no-preserve-style",
        "--artifacts=runs",
        "--keep-intermediate",
    )
    assert request.pages == (1, 3, 4)
    assert request.series == "One Piece"
    assert request.ocr_dpi is OCRDpi.HIGH
    assert request.ocr_provider is OcrProviderType.LLM_OCR
    assert request.preserve_style is False
    assert request.artifacts == Path("runs")
    assert request.keep_intermediate


def test_keep_intermediate_requires_artifacts(
    capsys: pytest.CaptureFixture[str],
) -> None:
    with pytest.raises(SystemExit) as raised:
        translate_request("--keep-intermediate")
    assert raised.value.code == 2
    assert "requires --artifacts" in capsys.readouterr().err


def test_env_file_options_are_gone() -> None:
    with pytest.raises(SystemExit):
        translate_request("--env-file=a.env")


def test_command_is_required() -> None:
    with pytest.raises(SystemExit):
        parse_arguments([])


def test_series() -> None:
    request = series_request("One Piece", "--alias", "ワンピース")
    assert request.title == "One Piece"
    assert request.aliases == ("ワンピース",)
    assert series_request("Naruto").aliases == ()


def test_glossary() -> None:
    request = glossary_request(
        "--translation=spa=Elbaf",
        "--translation=eng=Elbaph",
        "--kind=place",
        "--",
        "One Piece",
        "jpn",
        "エルバフ",
    )
    assert request.series == "One Piece"
    assert request.source is Language.JAPANESE
    assert request.term == "エルバフ"
    assert request.translations == {
        Language.SPANISH: "Elbaf",
        Language.ENGLISH: "Elbaph",
    }
    assert request.kind is GlossaryTermKind.PLACE


def test_glossary_defaults_and_requires_translation() -> None:
    request = glossary_request("S", "jpn", "T", "--translation=spa=X")
    assert request.kind is GlossaryTermKind.OTHER
    with pytest.raises(SystemExit):
        glossary_request("S", "jpn", "T")


def test_glossary_rejects_two_translations_per_language(
    capsys: pytest.CaptureFixture[str],
) -> None:
    with pytest.raises(SystemExit) as raised:
        glossary_request("S", "jpn", "T", "--translation=spa=A", "--translation=spa=B")
    assert raised.value.code == 2
    assert "one --translation per language" in capsys.readouterr().err


def test_version(capsys: pytest.CaptureFixture[str]) -> None:
    with pytest.raises(SystemExit) as raised:
        parse_arguments(["--version"])
    assert raised.value.code == 0
    assert "(translate-pdf 1.2.4)" in capsys.readouterr().out
