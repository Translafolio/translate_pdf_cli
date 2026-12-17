# Copyright (c) 2026 Jhonatan Nunez. All rights reserved.
import importlib
import json
import runpy
import sys
from pathlib import Path

import pytest

import translate_pdf_cli.main
from translate_pdf_cli import commands
from translate_pdf_cli.arguments.model.series_request import SeriesRequest
from translate_pdf_cli.main import main
from translate_pdf_cli.shared.errors.model.cli_error import CliError
from translate_pdf_cli.shared.errors.model.exit_code import ExitCode


def _result(capfd: pytest.CaptureFixture[str]) -> dict[str, object]:
    output: dict[str, object] = json.loads(capfd.readouterr().out)
    return output


def test_success(
    monkeypatch: pytest.MonkeyPatch, capfd: pytest.CaptureFixture[str]
) -> None:
    seen: list[SeriesRequest] = []

    def handler(request: SeriesRequest) -> dict[str, object]:
        seen.append(request)
        print("library noise")
        return {"ok": True}

    monkeypatch.setattr(commands, "save_series", handler)
    assert main(["series", "One Piece"]) == ExitCode.OK
    assert _result(capfd) == {"status": "completed", "ok": True}
    assert seen == [SeriesRequest(title="One Piece", aliases=())]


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
    def handler(request: SeriesRequest) -> dict[str, object]:
        raise error

    monkeypatch.setattr(commands, "save_series", handler)
    assert main(["series", "One Piece"]) == code
    assert _result(capfd) == {"status": "failed", "error": message}


def test_dot_env_is_not_read(capfd: pytest.CaptureFixture[str]) -> None:
    Path(".env").write_text("POSTGRES_DB=x\nAPP_USER=x\nAPP_PASSWORD=x\n")
    assert main(["series", "One Piece"]) == ExitCode.CONFIGURATION
    assert _result(capfd) == {"status": "failed", "error": "POSTGRES_DB is required"}


def test_usage_error_exits() -> None:
    with pytest.raises(SystemExit) as raised:
        main(["translate"])
    assert raised.value.code == ExitCode.USAGE


def test_rejected_input_end_to_end(capfd: pytest.CaptureFixture[str]) -> None:
    Path("bad.pdf").write_bytes(b"not a pdf")
    assert main(["translate", "--", "bad.pdf", "out.pdf", "eng", "spa"]) == 3
    assert _result(capfd) == {"status": "failed", "error": "Input is not a PDF"}


def test_library_loads_only_after_hardening(monkeypatch: pytest.MonkeyPatch) -> None:
    # Imported afresh; monkeypatch puts the loaded modules back afterwards.
    prefixes = ("translate_pdf", "litellm")
    for name in [name for name in sys.modules if name.startswith(prefixes)]:
        monkeypatch.delitem(sys.modules, name)
    importlib.import_module("translate_pdf_cli.main")
    assert not [
        name for name in sys.modules if name.startswith(("litellm", "translate_pdf."))
    ]


def test_module_entry_point(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(translate_pdf_cli.main, "main", lambda: 0)
    with pytest.raises(SystemExit) as raised:
        runpy.run_module("translate_pdf_cli", run_name="__main__")
    assert raised.value.code == 0


def test_module_import_does_not_run() -> None:
    module = importlib.import_module("translate_pdf_cli.__main__")
    assert module.main is translate_pdf_cli.main.main
