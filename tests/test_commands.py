# Copyright (c) 2026 Jhonatan Nunez
# SPDX-License-Identifier: AGPL-3.0-only
import pytest

from translate_pdf_cli.arguments.model.arguments import Arguments
from translate_pdf_cli.arguments.utils.parser import parse_arguments
from translate_pdf_cli.catalog.utils import glossary, series
from translate_pdf_cli.catalog.utils.languages import show_languages
from translate_pdf_cli.commands import run_command
from translate_pdf_cli.shared.report.model.report import Report
from translate_pdf_cli.translation.utils import runner

from .conftest import glossary_arguments, series_arguments, translate_arguments


@pytest.mark.parametrize(
    ("module", "handler", "arguments"),
    [
        (runner, "translate_documents", translate_arguments()),
        (series, "add_series", series_arguments("One Piece")),
        (
            glossary,
            "add_glossary_term",
            glossary_arguments("S", "T", "--from=ja", "--to=es=X"),
        ),
        (
            glossary,
            "show_glossary",
            parse_arguments(["glossary", "list", "S", "--from=ja", "--to=es"]),
        ),
    ],
)
def test_runs_the_matching_handler(
    monkeypatch: pytest.MonkeyPatch, module: object, handler: str, arguments: Arguments
) -> None:
    seen: list[Arguments] = []
    report = Report({"handler": handler})

    def record(value: Arguments) -> Report:
        seen.append(value)
        return report

    monkeypatch.setattr(module, handler, record)
    assert run_command(arguments) is report
    assert seen == [arguments]


def test_lists_series(monkeypatch: pytest.MonkeyPatch) -> None:
    report = Report({"series": []})
    monkeypatch.setattr(series, "show_series", lambda: report)
    assert run_command(parse_arguments(["series", "list"])) is report


def test_lists_languages() -> None:
    assert run_command(parse_arguments(["languages"])) == show_languages()


def test_unknown_command_fails() -> None:
    # One that was added without a case must not run another command.
    with pytest.raises(AssertionError, match="future command"):
        run_command(Arguments(command="future command"))
