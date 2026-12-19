# Copyright (c) 2026 Jhonatan Nunez
# SPDX-License-Identifier: AGPL-3.0-only
from collections.abc import Callable, Mapping, Sequence
from typing import ClassVar, Self

import pytest
from translate_pdf.sdk.v1 import DatabaseConfig, GlossaryTermKind, Language, LlmConfig

from translate_pdf_cli.arguments.model.arguments import Arguments
from translate_pdf_cli.arguments.utils import value_types
from translate_pdf_cli.arguments.utils.parser import parse_arguments
from translate_pdf_cli.catalog.utils import glossary, series
from translate_pdf_cli.catalog.utils.glossary import add_glossary_term, show_glossary
from translate_pdf_cli.catalog.utils.languages import show_languages
from translate_pdf_cli.catalog.utils.series import add_series, show_series
from translate_pdf_cli.shared.errors.model.cli_error import CliError
from translate_pdf_cli.shared.errors.model.exit_code import ExitCode

from .conftest import glossary_arguments, series_arguments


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


class FakeDatabase:
    """A connection and its cursor, with the rows that each table returns."""

    def __init__(self) -> None:
        self.series: list[tuple[int, str, list[str]]] = []
        self.terms: list[tuple[str, str, str]] = []
        self.queries: list[tuple[str, tuple[object, ...]]] = []
        self.closed = False

    def __enter__(self) -> Self:
        return self

    def __exit__(self, *error: object) -> None:
        """Leave errors to the caller."""

    def cursor(self) -> Self:
        return self

    def close(self) -> None:
        self.closed = True

    def execute(self, query: str, values: tuple[object, ...] = ()) -> None:
        table = "terms" if "glossary_terms" in query else "series"
        self.queries.append((table, values))

    def fetchall(self) -> Sequence[tuple[object, ...]]:
        table, _ = self.queries[-1]
        return self.terms if table == "terms" else self.series


@pytest.fixture
def database(monkeypatch: pytest.MonkeyPatch, database_env: None) -> FakeDatabase:
    """Connect to a fake database that knows two series."""
    fake = FakeDatabase()
    fake.series = [(3, "Naruto", []), (5, "One Piece", ["OP", "ワンピース"])]

    def connect(config: DatabaseConfig) -> FakeDatabase:
        assert config.database == "translate"
        return fake

    monkeypatch.setattr(DatabaseConfig, "connect", connect)
    return fake


@pytest.fixture(autouse=True)
def fake_sdk(monkeypatch: pytest.MonkeyPatch) -> None:
    FakeSdk.calls = []
    FakeSdk.reject = None
    monkeypatch.setattr(series, "TranslationSDK", FakeSdk)
    monkeypatch.setattr(glossary, "TranslationSDK", FakeSdk)


@pytest.mark.usefixtures("database_env")
def test_save_series() -> None:
    assert add_series(series_arguments("One Piece", "--alias=OP")).data == {
        "title": "One Piece"
    }
    assert FakeSdk.calls == [("series", ("One Piece", ["OP"]))]


@pytest.mark.usefixtures("database_env")
def test_save_series_rejected() -> None:
    FakeSdk.reject = _library_rejects
    with pytest.raises(CliError, match="non-empty") as raised:
        add_series(series_arguments("One Piece"))
    assert raised.value.exit_code is ExitCode.INPUT_REJECTED


@pytest.mark.usefixtures("database_env")
def test_save_glossary_term() -> None:
    arguments = glossary_arguments(
        "One Piece", "エルバフ", "--from=ja", "--to=es=Elbaf"
    )
    assert add_glossary_term(arguments).data == {
        "series": "One Piece",
        "term": "エルバフ",
    }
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
    arguments = glossary_arguments("S", "T", "--from=ja", "--to=en=X")
    FakeSdk.reject = _library_rejects
    with pytest.raises(CliError, match="non-empty") as raised:
        add_glossary_term(arguments)
    assert raised.value.exit_code is ExitCode.INPUT_REJECTED


def test_glossary_rejects_two_translations_per_language() -> None:
    arguments = glossary_arguments("S", "T", "--from=ja", "--to=es=A", "--to=es=B")
    with pytest.raises(CliError, match="one --to per language") as raised:
        add_glossary_term(arguments)
    assert raised.value.exit_code is ExitCode.USAGE


@pytest.mark.usefixtures("database_env")
def test_other_errors_are_not_shown() -> None:
    FakeSdk.reject = _other_package_rejects
    with pytest.raises(CliError, match="^Failed: ValueError$"):
        add_glossary_term(glossary_arguments("S", "T", "--from=ja", "--to=en=X"))


def test_database_settings_required() -> None:
    with pytest.raises(CliError, match="POSTGRES_DB is required") as raised:
        add_series(series_arguments("One Piece"))
    assert raised.value.exit_code is ExitCode.CONFIGURATION


@pytest.mark.usefixtures("database_env")
def test_saved_values_are_confirmed() -> None:
    assert add_series(series_arguments("One Piece")).lines == (
        "Saved series: One Piece",
    )
    term = glossary_arguments("S", "エルバフ", "--from=ja", "--to=es=A", "--to=en=B")
    assert add_glossary_term(term).lines == ("Saved term: エルバフ (A, B)",)


def test_show_series(database: FakeDatabase) -> None:
    report = show_series()
    assert report.data == {
        "series": [
            {"title": "Naruto", "aliases": []},
            {"title": "One Piece", "aliases": ["OP", "ワンピース"]},
        ]
    }
    assert report.lines == ("Naruto", "One Piece (OP, ワンピース)")
    assert database.closed


def test_show_series_when_empty(database: FakeDatabase) -> None:
    database.series = []
    report = show_series()
    assert report.data == {"series": []}
    assert report.lines == ("No series yet; add one with 'series add'",)


def _glossary_list(series_name: str) -> Arguments:
    """Parse a glossary list command from Japanese to Spanish."""
    return parse_arguments(["glossary", "list", series_name, "--from=ja", "--to=es"])


def test_show_glossary(database: FakeDatabase) -> None:
    database.terms = [("エルバフ", "Elbaf", "PLACE"), ("ルフィ", "Luffy", "CHARACTER")]
    report = show_glossary(_glossary_list("op"))
    # The alias leads to the series, which is reported by its title.
    assert report.data == {
        "series": "One Piece",
        "terms": [
            {"term": "エルバフ", "translation": "Elbaf", "kind": "place"},
            {"term": "ルフィ", "translation": "Luffy", "kind": "character"},
        ],
    }
    assert report.lines == ("エルバフ = Elbaf (place)", "ルフィ = Luffy (character)")
    assert database.queries[-1] == ("terms", (5, Language.JAPANESE, Language.SPANISH))
    assert database.closed


@pytest.mark.usefixtures("database")
def test_show_glossary_without_terms() -> None:
    report = show_glossary(_glossary_list("Naruto"))
    assert report.data == {"series": "Naruto", "terms": []}
    assert report.lines == ("No terms translated into Spanish",)


def test_show_glossary_of_unknown_series(database: FakeDatabase) -> None:
    with pytest.raises(CliError, match="^Unknown series: Bleach$") as raised:
        show_glossary(_glossary_list("Bleach"))
    assert raised.value.exit_code is ExitCode.INPUT_REJECTED
    assert database.closed


@pytest.mark.parametrize(
    "show", [show_series, lambda: show_glossary(_glossary_list("S"))]
)
def test_lists_require_database_settings(show: Callable[[], object]) -> None:
    with pytest.raises(CliError, match="POSTGRES_DB is required") as raised:
        show()
    assert raised.value.exit_code is ExitCode.CONFIGURATION


def test_show_languages() -> None:
    report = show_languages()
    languages = report.data["languages"]
    assert isinstance(languages, list)
    assert {"code": "ja", "name": "Japanese"} in languages
    assert {"code": "pt-BR", "name": "Portuguese Brazil"} in languages
    assert "ja      Japanese" in report.lines
    assert "pt-BR   Portuguese Brazil" in report.lines
    # Every listed code can be given back to the options that take a language.
    assert [value_types.language(item["code"]) for item in languages] == list(Language)


def _library_rejects() -> object:
    """Raise a ValueError from inside translate-pdf, as the SDK does."""
    return LlmConfig(model="")


def _other_package_rejects() -> object:
    """Raise a ValueError that translate-pdf did not raise."""
    return int("x")
