# Copyright (c) 2026 Jhonatan Nunez
# SPDX-License-Identifier: AGPL-3.0-only
"""The expected failure of a command."""

from .exit_code import ExitCode


class CliError(Exception):
    """An expected failure whose message is safe to show to the caller."""

    def __init__(self, exit_code: ExitCode, message: str) -> None:
        super().__init__(message)
        self.exit_code = exit_code
