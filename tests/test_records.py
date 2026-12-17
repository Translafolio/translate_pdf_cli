# Copyright (c) 2026 Jhonatan Nunez. All rights reserved.
from collections.abc import Callable, Mapping, Sequence
from typing import ClassVar

import pytest
from translate_pdf.sdk.v1 import DatabaseConfig, GlossaryTermKind, Language, LlmConfig

from translate_pdf_cli.catalog.utils import records
from translate_pdf_cli.catalog.utils.records import save_glossary_term, save_series
from translate_pdf_cli.shared.errors.model.cli_error import CliError
from translate_pdf_cli.shared.errors.model.exit_code import ExitCode

from .conftest import glossary_request, series_request


class FakeSdk:
    """Records the calls the CLI makes, in place of the real SDK."""

    calls: ClassVar[list[tuple[str, tuple[object, ...]]]] = []
    # Called after recording, to raise as the real SDK would.
    reject: ClassVar[Callable[[], object] | None] = None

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
        if FakeSdk.reject is not None:
            FakeSdk.reject()


@pytest.fixture(autouse=True)
def fake_sdk(monkeypatch: pytest.MonkeyPatch) -> None:
    FakeSdk.calls = []
    FakeSdk.reject = None
    monkeypatch.setattr(records, "TranslationSDK", FakeSdk)


@pytest.mark.usefixtures("database_env")
def test_save_series() -> None:
    assert save_series(series_request("One Piece", "--alias=OP")) == {}
    assert FakeSdk.calls == [("series", ("One Piece", ["OP"]))]


@pytest.mark.usefixtures("database_env")
def test_save_series_rejected() -> None:
    FakeSdk.reject = _library_rejects
    with pytest.raises(CliError, match="non-empty") as raised:
        save_series(series_request("One Piece"))
    assert raised.value.exit_code is ExitCode.INPUT_REJECTED


@pytest.mark.usefixtures("database_env")
def test_save_glossary_term() -> None:
    request = glossary_request(
        "One Piece", "jpn", "エルバフ", "--translation=spa=Elbaf"
    )
    assert save_glossary_term(request) == {}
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
    request = glossary_request("S", "jpn", "T", "--translation=eng=X")
    FakeSdk.reject = _library_rejects
    with pytest.raises(CliError, match="non-empty") as raised:
        save_glossary_term(request)
    assert raised.value.exit_code is ExitCode.INPUT_REJECTED


@pytest.mark.usefixtures("database_env")
def test_other_errors_are_not_shown() -> None:
    FakeSdk.reject = _other_package_rejects
    with pytest.raises(ValueError, match="invalid literal"):
        save_glossary_term(glossary_request("S", "jpn", "T", "--translation=eng=X"))


def test_database_settings_required() -> None:
    with pytest.raises(CliError, match="POSTGRES_DB is required") as raised:
        save_series(series_request("One Piece"))
    assert raised.value.exit_code is ExitCode.CONFIGURATION


def _library_rejects() -> object:
    """Raise a ValueError from inside translate-pdf, as the SDK does."""
    return LlmConfig(model="")


def _other_package_rejects() -> object:
    """Raise a ValueError that translate-pdf did not raise."""
    return int("x")
