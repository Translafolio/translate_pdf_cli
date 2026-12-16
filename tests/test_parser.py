# Copyright (c) 2026 Jhonatan Nunez. All rights reserved.
from pathlib import Path

import pytest
from translate_pdf.sdk.v1 import GlossaryTermKind, Language, OCRDpi, OcrProviderType

from translate_pdf_cli.arguments.model.command import Command
from translate_pdf_cli.arguments.utils.parser import parse_arguments

from .conftest import translate_arguments


def test_translate_defaults() -> None:
    arguments = translate_arguments()
    assert arguments.command is Command.TRANSLATE
    assert arguments.input == Path("in.pdf")
    assert arguments.output == Path("out.pdf")
    assert arguments.source is Language.JAPANESE
    assert arguments.target is Language.ENGLISH
    assert arguments.ocr_provider is OcrProviderType.RAPIDOCR
    assert arguments.env_file is None
    assert not arguments.no_env_file
    assert not arguments.force
    assert not arguments.skip_translation
    assert arguments.pages is None
    assert arguments.ocr_dpi is None
    assert arguments.preserve_style is None


def test_translate_options() -> None:
    arguments = translate_arguments(
        "--env-file=prod.env",
        "--pages=1,3-4",
        "--series=One Piece",
        "--ocr-dpi=high",
        "--ocr-provider=llm_ocr",
        "--no-preserve-style",
        "--artifacts=runs",
        "--keep-intermediate",
    )
    assert arguments.env_file == Path("prod.env")
    assert arguments.pages == (1, 3, 4)
    assert arguments.series == "One Piece"
    assert arguments.ocr_dpi is OCRDpi.HIGH
    assert arguments.ocr_provider is OcrProviderType.LLM_OCR
    assert arguments.preserve_style is False
    assert arguments.keep_intermediate


def test_keep_intermediate_requires_artifacts(
    capsys: pytest.CaptureFixture[str],
) -> None:
    with pytest.raises(SystemExit) as raised:
        translate_arguments("--keep-intermediate")
    assert raised.value.code == 2
    assert "requires --artifacts" in capsys.readouterr().err


def test_env_options_are_exclusive() -> None:
    with pytest.raises(SystemExit):
        translate_arguments("--env-file=a.env", "--no-env-file")


def test_command_is_required() -> None:
    with pytest.raises(SystemExit):
        parse_arguments([])


def test_series() -> None:
    arguments = parse_arguments(["series", "One Piece", "--alias", "ワンピース"])
    assert arguments.command is Command.SERIES
    assert arguments.title == "One Piece"
    assert arguments.aliases == ["ワンピース"]
    assert parse_arguments(["series", "Naruto"]).aliases == []


def test_glossary() -> None:
    arguments = parse_arguments(
        [
            "glossary",
            "--translation=spa=Elbaf",
            "--translation=eng=Elbaph",
            "--kind=place",
            "--",
            "One Piece",
            "jpn",
            "エルバフ",
        ]
    )
    assert arguments.command is Command.GLOSSARY
    assert arguments.glossary_series == "One Piece"
    assert arguments.source is Language.JAPANESE
    assert arguments.term == "エルバフ"
    assert arguments.translations == [
        (Language.SPANISH, "Elbaf"),
        (Language.ENGLISH, "Elbaph"),
    ]
    assert arguments.kind is GlossaryTermKind.PLACE


def test_glossary_defaults_and_requires_translation() -> None:
    arguments = parse_arguments(["glossary", "S", "jpn", "T", "--translation=spa=X"])
    assert arguments.kind is GlossaryTermKind.OTHER
    with pytest.raises(SystemExit):
        parse_arguments(["glossary", "S", "jpn", "T"])


def test_version(capsys: pytest.CaptureFixture[str]) -> None:
    with pytest.raises(SystemExit) as raised:
        parse_arguments(["--version"])
    assert raised.value.code == 0
    assert "(translate-pdf 1.2.4)" in capsys.readouterr().out
