# Copyright (c) 2026 Jhonatan Nunez
# SPDX-License-Identifier: AGPL-3.0-only
"""Database settings from environment variables."""

from translate_pdf.shared.config.database import DatabaseConfig

from ...errors.model.cli_error import CliError
from ...errors.model.exit_code import ExitCode


def database_config() -> DatabaseConfig:
    """Return the connection settings, or name the variable that is wrong."""
    try:
        return DatabaseConfig.from_env()
    except RuntimeError as error:
        # These messages name the setting and never echo its value.
        raise CliError(ExitCode.CONFIGURATION, str(error)) from None
