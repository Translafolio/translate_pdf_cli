# Copyright (c) 2026 Jhonatan Nunez
# SPDX-License-Identifier: AGPL-3.0-only
"""Report of a command that failed as a whole."""

from ...report.model.report import Report
from ..model.exit_code import ExitCode


def error_report(exit_code: ExitCode, message: str) -> Report:
    """Return the report of a failure."""
    return Report({"error": message}, errors=(message,), exit_code=exit_code)
