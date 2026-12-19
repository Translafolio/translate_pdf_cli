# Copyright (c) 2026 Jhonatan Nunez
# SPDX-License-Identifier: AGPL-3.0-only
"""Shared fixtures: every test starts with a clean environment and directory."""

import logging
import os
import signal
from collections.abc import Iterator
from pathlib import Path

import pytest

from translate_pdf_cli.arguments.model.arguments import Arguments
from translate_pdf_cli.arguments.utils.parser import parse_arguments
from translate_pdf_cli.process.model.console_handler import ConsoleHandler

MANAGED_PREFIXES = ("TRANSLATE_PDF_", "LITELLM_", "DB_")
MANAGED_NAMES = ("API_KEY_LLM", "POSTGRES_DB", "APP_USER", "APP_PASSWORD")


@pytest.fixture(autouse=True)
def isolated(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> Iterator[None]:
    """Remove settings this CLI reads, and run inside an empty directory."""
    for name in list(os.environ):
        if name.startswith(MANAGED_PREFIXES) or name in MANAGED_NAMES:
            monkeypatch.delenv(name)
    for name in ("LITELLM_MODE", "LITELLM_LOCAL_MODEL_COST_MAP", "LITELLM_LOG"):
        # Recorded so that values set by the code under test are undone.
        monkeypatch.delenv(name, raising=False)
    monkeypatch.chdir(tmp_path)
    handler = signal.getsignal(signal.SIGTERM)
    yield
    signal.signal(signal.SIGTERM, handler)
    # It writes to the standard error of this test, which is closed afterwards.
    for log_handler in list(logging.getLogger().handlers):
        if isinstance(log_handler, ConsoleHandler):
            logging.getLogger().removeHandler(log_handler)


@pytest.fixture
def database_env(monkeypatch: pytest.MonkeyPatch) -> None:
    """Set the required database settings."""
    monkeypatch.setenv("POSTGRES_DB", "translate")
    monkeypatch.setenv("APP_USER", "app")
    monkeypatch.setenv("APP_PASSWORD", "secret")


@pytest.fixture
def source_pdf(tmp_path: Path) -> Path:
    """A one-page PDF that passes the input checks."""
    path = tmp_path / "in.pdf"
    path.write_bytes(_one_page_pdf())
    return path


def _one_page_pdf() -> bytes:
    """Build a PDF with a correct cross-reference table."""
    objects = (
        b"<</Type/Catalog/Pages 2 0 R>>",
        b"<</Type/Pages/Kids[3 0 R]/Count 1>>",
        b"<</Type/Page/Parent 2 0 R/MediaBox[0 0 200 200]>>",
    )
    content = b"%PDF-1.7\n"
    table = b"0000000000 65535 f \n"
    for number, value in enumerate(objects, start=1):
        table += b"%010d 00000 n \n" % len(content)
        content += b"%d 0 obj%sendobj\n" % (number, value)
    start = len(content)
    size = len(objects) + 1
    content += b"xref\n0 %d\n%strailer<</Size %d/Root 1 0 R>>\n" % (size, table, size)
    return content + b"startxref\n%d\n%%%%EOF\n" % start


def translate_arguments(*extra: str, output: str = "out.pdf") -> Arguments:
    """Parse a translate command for in.pdf in the working directory."""
    return parse_arguments(
        ["translate", "in.pdf", "--from=ja", "--to=en", f"--output={output}", *extra]
    )


def batch_arguments(*argv: str) -> Arguments:
    """Parse a translate command for any files, with no output chosen."""
    return parse_arguments(["translate", *argv, "--from=ja", "--to=en"])


def series_arguments(*argv: str) -> Arguments:
    """Parse a series add command."""
    return parse_arguments(["series", "add", *argv])


def glossary_arguments(*argv: str) -> Arguments:
    """Parse a glossary add command."""
    return parse_arguments(["glossary", "add", *argv])
