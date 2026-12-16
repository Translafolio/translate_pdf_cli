# Copyright (c) 2026 Jhonatan Nunez. All rights reserved.
"""Settings from a .env file."""

from pathlib import Path

from dotenv import load_dotenv

from ...shared.errors.model.cli_error import CliError
from ...shared.errors.model.exit_code import ExitCode
from ..model.constant import DEFAULT_ENV_FILE


def load_env_file(path: Path | None, *, disabled: bool) -> None:
    """Add the settings of a .env file to the environment.

    Variables already set in the environment win over the file, and so do the
    library defaults set by ``harden_environment``. Without ``path``, a .env
    file in the working directory is read when there is one.
    """
    if disabled:
        return
    if path is None:
        if DEFAULT_ENV_FILE.is_file():
            _load(DEFAULT_ENV_FILE)
        return
    if not path.is_file():
        raise CliError(ExitCode.CONFIGURATION, "Env file not found")
    _load(path)


def _load(path: Path) -> None:
    try:
        load_dotenv(path, override=False, encoding="utf-8")
    except OSError, UnicodeDecodeError:
        raise CliError(ExitCode.CONFIGURATION, "Env file cannot be read") from None
