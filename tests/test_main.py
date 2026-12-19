# Copyright (c) 2026 Jhonatan Nunez
# SPDX-License-Identifier: AGPL-3.0-only
import importlib
import json
import logging
import runpy
import sys
from pathlib import Path

import pytest

import translate_pdf_cli.main
from translate_pdf_cli.arguments.model.arguments import Arguments
from translate_pdf_cli.catalog.utils import series
from translate_pdf_cli.main import main
from translate_pdf_cli.shared.errors.model.cli_error import CliError
from translate_pdf_cli.shared.errors.model.exit_code import ExitCode
from translate_pdf_cli.shared.report.model.report import Report


def _result(capfd: pytest.CaptureFixture[str]) -> dict[str, object]:
    output: dict[str, object] = json.loads(capfd.readouterr().out)
    return output


def test_success(
    monkeypatch: pytest.MonkeyPatch, capfd: pytest.CaptureFixture[str]
) -> None:
    seen: list[str] = []

    def handler(arguments: Arguments) -> Report:
        seen.append(arguments.title)
        print("library noise")
        return Report({"ok": True})

    monkeypatch.setattr(series, "add_series", handler)
    assert main(["series", "add", "One Piece", "--json"]) == ExitCode.OK
    assert _result(capfd) == {"status": "completed", "ok": True}
    assert seen == ["One Piece"]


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
    def handler(arguments: Arguments) -> Report:
        raise error

    monkeypatch.setattr(series, "add_series", handler)
    assert main(["series", "add", "One Piece", "--json"]) == code
    assert _result(capfd) == {"status": "failed", "error": message}


def test_dot_env_is_not_read(capfd: pytest.CaptureFixture[str]) -> None:
    Path(".env").write_text("POSTGRES_DB=x\nAPP_USER=x\nAPP_PASSWORD=x\n")
    assert main(["series", "add", "One Piece", "--json"]) == ExitCode.CONFIGURATION
    assert _result(capfd) == {"status": "failed", "error": "POSTGRES_DB is required"}


def test_usage_error_exits() -> None:
    with pytest.raises(SystemExit) as raised:
        main(["translate"])
    assert raised.value.code == ExitCode.USAGE


def test_rejected_input_end_to_end(capfd: pytest.CaptureFixture[str]) -> None:
    Path("bad.pdf").write_bytes(b"not a pdf")
    assert main(["translate", "bad.pdf", "--from=en", "--to=es", "--json"]) == 3
    error = "Input file has an invalid PDF signature"
    assert _result(capfd) == {
        "status": "failed",
        "documents": [{"status": "failed", "input": "bad.pdf", "error": error}],
    }


def test_failure_as_text(capfd: pytest.CaptureFixture[str]) -> None:
    Path("bad.pdf").write_bytes(b"not a pdf")
    assert main(["translate", "bad.pdf", "--from=en", "--to=es"]) == 3
    captured = capfd.readouterr()
    assert captured.out == ""
    assert captured.err == "error: bad.pdf: Input file has an invalid PDF signature\n"


def test_languages_need_no_settings(capfd: pytest.CaptureFixture[str]) -> None:
    assert main(["languages"]) == ExitCode.OK
    captured = capfd.readouterr()
    assert "ja      Japanese\n" in captured.out
    assert captured.err == ""


@pytest.mark.parametrize(
    ("options", "diagnostics"),
    [
        ([], "1 warning(s); see them with -v\n"),
        (["-v"], "WARNING translate_pdf.ocr: Low contrast\nlibrary noise\n"),
    ],
)
def test_diagnostics_stay_off_standard_output(
    monkeypatch: pytest.MonkeyPatch,
    capfd: pytest.CaptureFixture[str],
    options: list[str],
    diagnostics: str,
) -> None:
    def handler(arguments: Arguments) -> Report:
        logging.getLogger("translate_pdf.ocr").warning("Low contrast")
        print("library noise")
        return Report({}, ("Saved",))

    monkeypatch.setattr(series, "add_series", handler)
    assert main(["series", "add", "One Piece", *options]) == ExitCode.OK
    captured = capfd.readouterr()
    assert captured.out == "Saved\n"
    assert captured.err == diagnostics


def test_library_loads_only_after_hardening(monkeypatch: pytest.MonkeyPatch) -> None:
    # Imported afresh; monkeypatch puts the loaded modules back afterwards.
    prefixes = ("translate_pdf", "litellm")
    for name in [name for name in sys.modules if name.startswith(prefixes)]:
        monkeypatch.delitem(sys.modules, name)
    importlib.import_module("translate_pdf_cli.main")
    assert not [name for name in sys.modules if name.startswith("litellm")]


def test_module_entry_point(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(translate_pdf_cli.main, "main", lambda: 0)
    with pytest.raises(SystemExit) as raised:
        runpy.run_module("translate_pdf_cli", run_name="__main__")
    assert raised.value.code == 0


def test_module_import_does_not_run() -> None:
    module = importlib.import_module("translate_pdf_cli.__main__")
    assert module.main is translate_pdf_cli.main.main
