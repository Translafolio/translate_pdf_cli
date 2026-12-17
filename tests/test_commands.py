# Copyright (c) 2026 Jhonatan Nunez. All rights reserved.
import pytest

from translate_pdf_cli import commands
from translate_pdf_cli.arguments.model.request import Request
from translate_pdf_cli.commands import run_command

from .conftest import glossary_request, series_request, translate_request


@pytest.mark.parametrize(
    ("handler", "request_value"),
    [
        ("run_translation", translate_request()),
        ("save_series", series_request("One Piece")),
        (
            "save_glossary_term",
            glossary_request("S", "jpn", "T", "--translation=spa=X"),
        ),
    ],
)
def test_runs_the_matching_handler(
    monkeypatch: pytest.MonkeyPatch, handler: str, request_value: Request
) -> None:
    seen: list[Request] = []

    def record(request: Request) -> dict[str, object]:
        seen.append(request)
        return {"handler": handler}

    monkeypatch.setattr(commands, handler, record)
    assert run_command(request_value) == {"handler": handler}
    assert seen == [request_value]
