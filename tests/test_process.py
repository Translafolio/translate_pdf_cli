# Copyright (c) 2026 Jhonatan Nunez
# SPDX-License-Identifier: AGPL-3.0-only
import io
import logging
import os
import signal
import sys

import pytest

from translate_pdf_cli.process.model.console_handler import ConsoleHandler
from translate_pdf_cli.process.model.constant import SILENCED_LOGGERS
from translate_pdf_cli.process.model.redacting_formatter import RedactingFormatter
from translate_pdf_cli.process.utils.environment import harden_environment
from translate_pdf_cli.process.utils.logging_config import configure_logging
from translate_pdf_cli.process.utils.signals import interrupt_on_termination
from translate_pdf_cli.process.utils.streams import allow_any_text, captured_stdout
from translate_pdf_cli.process.utils.text_width import fit_width, text_width


class Terminal(io.StringIO):
    """Standard error of an interactive session."""

    def isatty(self) -> bool:
        return True

    @property
    def screen(self) -> list[str]:
        """The lines a person sees: a carriage return overwrites the line."""
        lines = []
        for line in self.getvalue().split("\n"):
            shown = ""
            for part in line.split("\r"):
                shown = part + shown[len(part) :]
            lines.append(shown.rstrip())
        return lines


def _use_terminal(monkeypatch: pytest.MonkeyPatch, columns: int = 80) -> Terminal:
    """Replace standard error; a fixture cannot, as pytest replaces it later."""
    stream = Terminal()
    monkeypatch.setattr(sys, "stderr", stream)
    monkeypatch.setenv("COLUMNS", str(columns))
    return stream


LIBRARY = logging.getLogger("translate_pdf.step")


def _start_document(*, verbose: bool = False) -> ConsoleHandler:
    """Configure logging and report the start of a document."""
    console = configure_logging(verbose=verbose)
    logging.getLogger("translate_pdf_cli.runner").info(
        "Document started: %s (%s of %s)", "in.pdf", 1, 2
    )
    return console


def test_harden_environment() -> None:
    harden_environment()
    assert os.environ["LITELLM_MODE"] == "PRODUCTION"
    assert os.environ["LITELLM_LOCAL_MODEL_COST_MAP"] == "True"
    assert os.environ["LITELLM_LOG"] == "ERROR"


def test_configure_logging_silences_litellm() -> None:
    configure_logging(verbose=False)
    assert logging.getLogger().level == logging.WARNING
    assert all(logging.getLogger(name).disabled for name in SILENCED_LOGGERS)


def test_redacting_formatter_drops_tracebacks() -> None:
    formatter = RedactingFormatter("%(message)s")
    try:
        raise ValueError("document text")
    except ValueError:
        record = logging.LogRecord(
            "x", logging.ERROR, __file__, 1, "failed", None, sys.exc_info()
        )
    formatted = formatter.format(record)
    assert "document text" not in formatted
    assert formatted.endswith("(details redacted)")


def test_sigterm_interrupts() -> None:
    interrupt_on_termination()
    assert signal.getsignal(signal.SIGTERM) is signal.default_int_handler


def test_stdout_goes_to_stderr(capfd: pytest.CaptureFixture[str]) -> None:
    with captured_stdout(show=True):
        print("noise")
        os.write(1, b"native\n")
    print("result")
    captured = capfd.readouterr()
    assert captured.out == "result\n"
    assert "noise" in captured.err
    assert "native" in captured.err


def test_stdout_without_original_stream(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(sys, "__stdout__", None)
    with captured_stdout(show=True):
        pass


def test_any_text_can_be_printed(monkeypatch: pytest.MonkeyPatch) -> None:
    output = io.BytesIO()
    errors = io.StringIO()
    monkeypatch.setattr(sys, "stdout", io.TextIOWrapper(output, encoding="ascii"))
    # A replaced stream without an encoding of its own is left alone.
    monkeypatch.setattr(sys, "stderr", errors)
    allow_any_text()
    print("Elbaf エルバフ", flush=True)
    print("エルバフ", file=sys.stderr)
    assert output.getvalue().split() == [b"Elbaf", b"????"]
    assert errors.getvalue() == "エルバフ\n"


@pytest.mark.parametrize(
    ("message", "status"),
    [
        ("PDF text extraction started input: in.pdf", "reading pages"),
        ("PDF page extracted page: 9 progress: 3/12", "reading pages 3/12"),
        ("Translation started provider: litellm", "translating pages"),
        ("Translation page reused page: 1 progress: 1/12", "translating pages 1/12"),
        ("Translation page completed page: 2 progress: 2/12", "translating pages 2/12"),
        ("Translation completed pages: 12", "rendering"),
        ("Some other step", "starting"),
    ],
)
def test_status_follows_the_steps(
    monkeypatch: pytest.MonkeyPatch, message: str, status: str
) -> None:
    terminal = _use_terminal(monkeypatch)
    console = _start_document()
    assert terminal.screen == ["in.pdf (1 of 2): starting"]
    LIBRARY.info(message)
    assert terminal.screen == [f"in.pdf (1 of 2): {status}"]
    console.finish()
    assert terminal.screen == [""]


def test_status_fits_in_the_terminal(monkeypatch: pytest.MonkeyPatch) -> None:
    terminal = _use_terminal(monkeypatch, columns=20)
    console = _start_document()
    assert terminal.screen == ["in.pdf (1 of 2): st"]
    console.finish()
    assert terminal.screen == [""]


@pytest.mark.parametrize(
    ("text", "width", "fitted"),
    [
        ("chapter", 7, "chap"),
        ("ワンピース", 10, "ワン"),
        ("aワンピ", 7, "aワ"),
        # A letter followed by a mark that is drawn over it.
        ("e\u0301tude", 5, "e\u0301tud"),
    ],
)
def test_text_width(text: str, width: int, fitted: str) -> None:
    assert text_width(text) == width
    assert fit_width(text, width) == text
    assert fit_width(text, 4) == fitted


def test_status_with_wide_characters(monkeypatch: pytest.MonkeyPatch) -> None:
    terminal = _use_terminal(monkeypatch, columns=20)
    console = configure_logging(verbose=False)
    logging.getLogger("translate_pdf_cli.runner").info(
        "Document started: %s (%s of %s)", "ワンピース第一巻の翻訳.pdf", 1, 1
    )
    assert terminal.getvalue() == "ワンピース第一巻の"
    console.finish()
    assert terminal.getvalue().endswith(f"\r{' ' * 18}\r")


def test_file_names_cannot_control_the_terminal(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    terminal = _use_terminal(monkeypatch)
    console = configure_logging(verbose=False)
    logging.getLogger("translate_pdf_cli.runner").info(
        "Document started: %s (%s of %s)", "\x1b[2Jin.pdf", 1, 1
    )
    LIBRARY.error("Cannot read %s", "\x1b[2Jin.pdf")
    console.finish()
    assert "\x1b" not in terminal.getvalue()
    assert terminal.screen == [
        "ERROR translate_pdf.step: Cannot read \ufffd[2Jin.pdf",
        "",
    ]


@pytest.mark.parametrize("verbose", [False, True])
def test_logs_drop_the_provider_message(
    monkeypatch: pytest.MonkeyPatch, verbose: bool
) -> None:
    terminal = _use_terminal(monkeypatch)
    configure_logging(verbose=verbose)
    LIBRARY.error(
        "%s",
        RuntimeError("Translation request failed page=3 provider_message=SECRET TEXT"),
    )
    assert terminal.getvalue() == (
        "ERROR translate_pdf.step: Translation request failed page=3\n"
    )


def test_errors_replace_the_status(monkeypatch: pytest.MonkeyPatch) -> None:
    terminal = _use_terminal(monkeypatch)
    console = _start_document()
    try:
        raise ValueError("document text")
    except ValueError:
        LIBRARY.exception("Step failed")
    console.finish()
    assert terminal.screen == [
        "ERROR translate_pdf.step: Step failed",
        "(details redacted)",
        "",
    ]


def test_no_status_outside_a_terminal(capsys: pytest.CaptureFixture[str]) -> None:
    console = _start_document()
    LIBRARY.warning("PDF page extracted page: 1 progress: 1/2")
    LIBRARY.error("Step failed")
    console.finish()
    assert capsys.readouterr().err == "ERROR translate_pdf.step: Step failed\n"


def test_hidden_warnings_are_counted_once(monkeypatch: pytest.MonkeyPatch) -> None:
    terminal = _use_terminal(monkeypatch)
    console = _start_document()
    LIBRARY.warning("Low contrast")
    LIBRARY.warning("Small text")
    # The library reports the progress of OCR as warnings.
    LIBRARY.warning("PDF page extracted page: 1 progress: 1/2")
    console.finish()
    console.finish()
    assert terminal.screen == ["2 warning(s); see them with -v", ""]


def test_verbose_logs_every_step(monkeypatch: pytest.MonkeyPatch) -> None:
    terminal = _use_terminal(monkeypatch)
    console = _start_document(verbose=True)
    LIBRARY.warning("PDF page extracted page: 1 progress: 1/2")
    LIBRARY.info("Some other step")
    logging.getLogger("LiteLLM").error("prompt with document text")
    console.finish()
    assert terminal.getvalue() == (
        "INFO translate_pdf_cli.runner: Document started: in.pdf (1 of 2)\n"
        "WARNING translate_pdf.step: PDF page extracted page: 1 progress: 1/2\n"
        "INFO translate_pdf.step: Some other step\n"
    )


def test_stdout_is_dropped_unless_shown(capfd: pytest.CaptureFixture[str]) -> None:
    with captured_stdout(show=False):
        print("noise")
        os.write(1, b"native\n")
    print("result")
    assert capfd.readouterr() == ("result\n", "")
