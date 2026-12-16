# Copyright (c) 2026 Jhonatan Nunez. All rights reserved.
import logging
import os
import signal
import sys

import pytest

from translate_pdf_cli.process.model.constant import SILENCED_LOGGERS
from translate_pdf_cli.process.model.redacting_formatter import RedactingFormatter
from translate_pdf_cli.process.utils.environment import harden_environment
from translate_pdf_cli.process.utils.logging_config import configure_logging
from translate_pdf_cli.process.utils.signals import interrupt_on_termination
from translate_pdf_cli.process.utils.stdout import stdout_to_stderr


def test_harden_environment() -> None:
    harden_environment()
    assert os.environ["LITELLM_MODE"] == "PRODUCTION"
    assert os.environ["LITELLM_LOCAL_MODEL_COST_MAP"] == "True"
    assert os.environ["LITELLM_LOG"] == "ERROR"


def test_configure_logging_silences_litellm() -> None:
    configure_logging()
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
    with stdout_to_stderr():
        print("noise")
        os.write(1, b"native\n")
    print("result")
    captured = capfd.readouterr()
    assert captured.out == "result\n"
    assert "noise" in captured.err
    assert "native" in captured.err


def test_stdout_without_original_stream(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(sys, "__stdout__", None)
    with stdout_to_stderr():
        pass
