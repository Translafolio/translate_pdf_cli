# Copyright (c) 2026 Jhonatan Nunez. All rights reserved.
import json
import runpy
from pathlib import Path

import pytest

import translate_pdf_cli.main
from translate_pdf_cli import commands
from translate_pdf_cli.arguments.model.arguments import Arguments
from translate_pdf_cli.arguments.model.command import Command
from translate_pdf_cli.main import main
from translate_pdf_cli.shared.errors.model.cli_error import CliError
from translate_pdf_cli.shared.errors.model.exit_code import ExitCode


def _result(capfd: pytest.CaptureFixture[str]) -> dict[str, object]:
    output: dict[str, object] = json.loads(capfd.readouterr().out)
    return output


def _handle_with(monkeypatch: pytest.MonkeyPatch, handler: object) -> None:
    monkeypatch.setitem(commands.HANDLERS, Command.SERIES, handler)


def test_success(
    monkeypatch: pytest.MonkeyPatch, capfd: pytest.CaptureFixture[str]
) -> None:
    Path(".env").write_text("APP_USER=from_file\n")
    seen: list[Arguments] = []

    def handler(arguments: Arguments) -> dict[str, object]:
        import os

        seen.append(arguments)
        print("library noise")
        return {"user": os.environ["APP_USER"]}

    _handle_with(monkeypatch, handler)
    assert main(["series", "One Piece"]) == ExitCode.OK
    assert _result(capfd) == {"status": "completed", "user": "from_file"}
    assert seen[0].title == "One Piece"


@pytest.mark.parametrize(
    ("error", "code", "message"),
    [
        (
            CliError(ExitCode.INPUT_REJECTED, "Input is not a PDF"),
            3,
            "Input is not a PDF",
        ),
        (KeyboardInterrupt(), 130, "Interrupted"),
        (RuntimeError("document text"), 1, "Failed: RuntimeError"),
    ],
)
def test_failures(
    monkeypatch: pytest.MonkeyPatch,
    capfd: pytest.CaptureFixture[str],
    error: BaseException,
    code: int,
    message: str,
) -> None:
    def handler(arguments: Arguments) -> dict[str, object]:
        raise error

    _handle_with(monkeypatch, handler)
    assert main(["series", "--no-env-file", "One Piece"]) == code
    assert _result(capfd) == {"status": "failed", "error": message}


def test_missing_env_file(capfd: pytest.CaptureFixture[str]) -> None:
    assert main(["series", "--env-file=missing.env", "S"]) == ExitCode.CONFIGURATION
    assert _result(capfd) == {"status": "failed", "error": "Env file not found"}


def test_usage_error_exits() -> None:
    with pytest.raises(SystemExit) as raised:
        main(["translate"])
    assert raised.value.code == ExitCode.USAGE


def test_rejected_input_end_to_end(capfd: pytest.CaptureFixture[str]) -> None:
    Path("bad.pdf").write_bytes(b"not a pdf")
    assert main(["translate", "--", "bad.pdf", "out.pdf", "eng", "spa"]) == 3
    assert _result(capfd) == {"status": "failed", "error": "Input is not a PDF"}


def test_module_entry_point(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(translate_pdf_cli.main, "main", lambda: 0)
    with pytest.raises(SystemExit) as raised:
        runpy.run_module("translate_pdf_cli", run_name="__main__")
    assert raised.value.code == 0


def test_module_import_does_not_run() -> None:
    import importlib

    module = importlib.import_module("translate_pdf_cli.__main__")
    assert module.main is translate_pdf_cli.main.main
