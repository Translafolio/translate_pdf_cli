# Copyright (c) 2026 Jhonatan Nunez. All rights reserved.
import os
from pathlib import Path

import pytest

from translate_pdf_cli.process.utils.env_file import load_env_file
from translate_pdf_cli.shared.errors.model.cli_error import CliError
from translate_pdf_cli.shared.errors.model.exit_code import ExitCode


def test_reads_dot_env_in_working_directory(monkeypatch: pytest.MonkeyPatch) -> None:
    Path(".env").write_text("POSTGRES_DB=from_file\nAPP_USER=file_user\n")
    monkeypatch.setenv("APP_USER", "real_user")
    load_env_file(None, disabled=False)
    assert os.environ["POSTGRES_DB"] == "from_file"
    # Variables set in the environment win over the file.
    assert os.environ["APP_USER"] == "real_user"


def test_without_dot_env_nothing_happens() -> None:
    load_env_file(None, disabled=False)
    assert "POSTGRES_DB" not in os.environ


def test_disabled_ignores_every_file() -> None:
    Path(".env").write_text("POSTGRES_DB=from_file\n")
    load_env_file(Path(".env"), disabled=True)
    assert "POSTGRES_DB" not in os.environ


def test_explicit_file_replaces_dot_env(tmp_path: Path) -> None:
    Path(".env").write_text("POSTGRES_DB=default\n")
    other = tmp_path / "prod.env"
    other.write_text("APP_USER=prod\n", encoding="utf-8")
    load_env_file(other, disabled=False)
    assert os.environ["APP_USER"] == "prod"
    assert "POSTGRES_DB" not in os.environ


def test_missing_explicit_file() -> None:
    with pytest.raises(CliError, match="not found") as raised:
        load_env_file(Path("missing.env"), disabled=False)
    assert raised.value.exit_code is ExitCode.CONFIGURATION


def test_unreadable_file() -> None:
    Path("bad.env").write_bytes(b"APP_USER=\xff\xfe\n")
    with pytest.raises(CliError, match="cannot be read") as raised:
        load_env_file(Path("bad.env"), disabled=False)
    assert raised.value.exit_code is ExitCode.CONFIGURATION
