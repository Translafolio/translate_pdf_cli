# Copyright (c) 2026 Jhonatan Nunez. All rights reserved.
"""Shared fixtures: every test starts with a clean environment and directory."""

import os
import signal
from collections.abc import Iterator
from pathlib import Path

import pytest

from translate_pdf_cli.arguments.model.arguments import Arguments
from translate_pdf_cli.arguments.utils.parser import parse_arguments

MANAGED_PREFIXES = ("TRANSLATE_PDF_", "LITELLM_", "DB_")
MANAGED_NAMES = ("API_KEY_LLM", "POSTGRES_DB", "APP_USER", "APP_PASSWORD")
PDF_CONTENT = b"%PDF-1.7\n%%EOF\n"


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


@pytest.fixture
def database_env(monkeypatch: pytest.MonkeyPatch) -> None:
    """Set the required database settings."""
    monkeypatch.setenv("POSTGRES_DB", "translate")
    monkeypatch.setenv("APP_USER", "app")
    monkeypatch.setenv("APP_PASSWORD", "secret")


@pytest.fixture
def source_pdf(tmp_path: Path) -> Path:
    """A file that passes the CLI's own input checks."""
    path = tmp_path / "in.pdf"
    path.write_bytes(PDF_CONTENT)
    return path


def translate_arguments(*extra: str, output: str = "out.pdf") -> Arguments:
    """Parse a translate command for in.pdf in the working directory."""
    return parse_arguments(["translate", *extra, "--", "in.pdf", output, "jpn", "eng"])
