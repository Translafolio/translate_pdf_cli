# Copyright (c) 2026 Jhonatan Nunez
# SPDX-License-Identifier: AGPL-3.0-only
from importlib.metadata import version
from pathlib import Path

import pytest
from translate_pdf.sdk.v1 import GlossaryTermKind, Language, OCRDpi, OcrProviderType

from translate_pdf_cli.arguments.model.command import Command
from translate_pdf_cli.arguments.utils.parser import parse_arguments

from .conftest import (
    batch_arguments,
    glossary_arguments,
    series_arguments,
    translate_arguments,
)


def test_translate_defaults() -> None:
    arguments = translate_arguments()
    assert arguments.inputs == [Path("in.pdf")]
    assert arguments.output == Path("out.pdf")
    assert arguments.source is Language.JAPANESE
    assert arguments.target is Language.ENGLISH
    assert arguments.ocr_provider is OcrProviderType.RAPIDOCR
    assert not arguments.force
    assert not arguments.skip_translation
    assert arguments.pages is None
    assert arguments.ocr_dpi is OCRDpi.MEDIUM
    assert arguments.preserve_style


def test_translate_options() -> None:
    arguments = translate_arguments(
        "--pages=1,3-4",
        "--series=One Piece",
        "--ocr-dpi=high",
        "--ocr-provider=llm_ocr",
        "--no-preserve-style",
        "--artifacts=runs",
        "--keep-intermediate",
    )
    assert arguments.pages == (1, 3, 4)
    assert arguments.series == "One Piece"
    assert arguments.ocr_dpi is OCRDpi.HIGH
    assert arguments.ocr_provider is OcrProviderType.LLM_OCR
    assert arguments.preserve_style is False
    assert arguments.artifacts == Path("runs")
    assert arguments.keep_intermediate


def test_keep_intermediate_requires_artifacts(
    capsys: pytest.CaptureFixture[str],
) -> None:
    with pytest.raises(SystemExit) as raised:
        translate_arguments("--keep-intermediate")
    assert raised.value.code == 2
    assert "requires --artifacts" in capsys.readouterr().err


def test_env_file_options_are_gone() -> None:
    with pytest.raises(SystemExit):
        translate_arguments("--env-file=a.env")


def test_command_is_required() -> None:
    with pytest.raises(SystemExit):
        parse_arguments([])


def test_series() -> None:
    arguments = series_arguments("One Piece", "--alias", "ワンピース")
    assert arguments.title == "One Piece"
    assert arguments.aliases == ["ワンピース"]
    assert series_arguments("Naruto").aliases == []


def test_glossary() -> None:
    arguments = glossary_arguments(
        "--from=ja",
        "--to=es=Elbaf",
        "--to=en=Elbaph",
        "--kind=place",
        "--",
        "One Piece",
        "エルバフ",
    )
    assert arguments.glossary_series == "One Piece"
    assert arguments.source is Language.JAPANESE
    assert arguments.term == "エルバフ"
    assert dict(arguments.translations) == {
        Language.SPANISH: "Elbaf",
        Language.ENGLISH: "Elbaph",
    }
    assert arguments.kind is GlossaryTermKind.PLACE


def test_glossary_defaults_and_requires_translation() -> None:
    arguments = glossary_arguments("S", "T", "--from=ja", "--to=es=X")
    assert arguments.kind is GlossaryTermKind.OTHER
    with pytest.raises(SystemExit):
        glossary_arguments("S", "T", "--from=ja")


def test_version(capsys: pytest.CaptureFixture[str]) -> None:
    with pytest.raises(SystemExit) as raised:
        parse_arguments(["--version"])
    assert raised.value.code == 0
    assert f"(translate-pdf {version('translate-pdf')})" in capsys.readouterr().out


@pytest.mark.parametrize(
    ("options", "message"),
    [
        (["--output=out.pdf"], "--output takes one FILE; use --output-dir for several"),
        (["--output=out.pdf", "--output-dir=out"], "not allowed with argument"),
    ],
)
def test_output_conflicts(
    capsys: pytest.CaptureFixture[str], options: list[str], message: str
) -> None:
    with pytest.raises(SystemExit) as raised:
        batch_arguments("one.pdf", "two.pdf", *options)
    assert raised.value.code == 2
    assert message in capsys.readouterr().err


def test_several_files_with_output_dir() -> None:
    arguments = batch_arguments("one.pdf", "two.pdf", "--output-dir=out")
    assert arguments.inputs == [Path("one.pdf"), Path("two.pdf")]
    assert arguments.output is None
    assert arguments.output_dir == Path("out")


def test_list_commands() -> None:
    assert parse_arguments(["series", "list"]).command is Command.SERIES_LIST
    assert parse_arguments(["languages"]).command is Command.LANGUAGES
    arguments = parse_arguments(["glossary", "list", "OP", "--from=ja", "--to=es"])
    assert arguments.command is Command.GLOSSARY_LIST
    assert arguments.glossary_series == "OP"
    assert arguments.source is Language.JAPANESE
    assert arguments.target is Language.SPANISH
