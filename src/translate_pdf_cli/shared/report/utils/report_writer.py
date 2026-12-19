# Copyright (c) 2026 Jhonatan Nunez
# SPDX-License-Identifier: AGPL-3.0-only
"""Printing of command results."""

import json
import sys

from ...errors.model.exit_code import ExitCode
from ...text.utils.printable_text import printable
from ..model.report import Report


def write_report(report: Report, *, as_json: bool) -> None:
    """Print one JSON line, or text with the errors on standard error."""
    if as_json:
        status = "completed" if report.exit_code is ExitCode.OK else "failed"
        print(json.dumps({"status": status, **report.data}))
        return
    for line in report.lines:
        print(printable(line))
    for error in report.errors:
        print(f"error: {printable(error)}", file=sys.stderr)
