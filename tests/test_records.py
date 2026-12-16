# Copyright (c) 2026 Jhonatan Nunez. All rights reserved.
from collections.abc import Mapping, Sequence
from typing import ClassVar

import pytest
from translate_pdf.sdk.v1 import DatabaseConfig, GlossaryTermKind, Language

from translate_pdf_cli.arguments.utils.parser import parse_arguments
from translate_pdf_cli.catalog.utils import records
from translate_pdf_cli.catalog.utils.records import save_glossary_term, save_series
from translate_pdf_cli.shared.errors.model.cli_error import CliError
from translate_pdf_cli.shared.errors.model.exit_code import ExitCode


class FakeSdk:
    """Records the calls the CLI makes, in place of the real SDK."""

    calls: ClassVar[list[tuple[str, tuple[object, ...]]]] = []
    error: ClassVar[Exception | None] = None

    def __init__(self, database: DatabaseConfig) -> None:
        assert database.database == "translate"

    def save_series(self, title: str, aliases: Sequence[str]) -> None:
        self._record("series", title, list(aliases))

    def save_glossary_term(
        self,
        series: str,
        source_language: Language,
        source_term: str,
        translations: Mapping[Language, str],
        kind: GlossaryTermKind,
    ) -> None:
        self._record(
            "glossary", series, source_language, source_term, translations, kind
        )

    def _record(self, name: str, *values: object) -> None:
        FakeSdk.calls.append((name, values))
        if FakeSdk.error is not None:
            raise FakeSdk.error


@pytest.fixture(autouse=True)
def fake_sdk(monkeypatch: pytest.MonkeyPatch) -> None:
    FakeSdk.calls = []
    FakeSdk.error = None
    monkeypatch.setattr(records, "TranslationSDK", FakeSdk)


@pytest.mark.usefixtures("database_env")
def test_save_series() -> None:
    assert save_series(parse_arguments(["series", "One Piece", "--alias=OP"])) == {}
    assert FakeSdk.calls == [("series", ("One Piece", ["OP"]))]


@pytest.mark.usefixtures("database_env")
def test_save_series_rejected() -> None:
    FakeSdk.error = ValueError("title must not be blank")
    with pytest.raises(CliError, match="blank") as raised:
        save_series(parse_arguments(["series", " "]))
    assert raised.value.exit_code is ExitCode.INPUT_REJECTED


@pytest.mark.usefixtures("database_env")
def test_save_glossary_term() -> None:
    arguments = parse_arguments(
        ["glossary", "One Piece", "jpn", "エルバフ", "--translation=spa=Elbaf"]
    )
    assert save_glossary_term(arguments) == {}
    assert FakeSdk.calls == [
        (
            "glossary",
            (
                "One Piece",
                Language.JAPANESE,
                "エルバフ",
                {Language.SPANISH: "Elbaf"},
                GlossaryTermKind.OTHER,
            ),
        )
    ]


@pytest.mark.usefixtures("database_env")
def test_save_glossary_term_rejected() -> None:
    duplicate = parse_arguments(
        ["glossary", "S", "jpn", "T", "--translation=spa=A", "--translation=spa=B"]
    )
    with pytest.raises(CliError, match="One --translation per language"):
        save_glossary_term(duplicate)
    FakeSdk.error = ValueError("eng is not registered")
    with pytest.raises(CliError, match="not registered") as raised:
        save_glossary_term(
            parse_arguments(["glossary", "S", "jpn", "T", "--translation=eng=X"])
        )
    assert raised.value.exit_code is ExitCode.INPUT_REJECTED


def test_database_settings_required() -> None:
    with pytest.raises(CliError, match="POSTGRES_DB is required") as raised:
        save_series(parse_arguments(["series", "One Piece"]))
    assert raised.value.exit_code is ExitCode.CONFIGURATION
