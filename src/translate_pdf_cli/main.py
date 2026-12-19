# Copyright (c) 2026 Jhonatan Nunez
# SPDX-License-Identifier: AGPL-3.0-only
"""Entry point: results on standard output, diagnostics on standard error."""

from collections.abc import Sequence

from .arguments.utils.parser import parse_arguments
from .commands import run_command
from .process.utils.environment import harden_environment
from .process.utils.logging_config import configure_logging
from .process.utils.signals import interrupt_on_termination
from .process.utils.streams import allow_any_text, captured_stdout
from .shared.errors.model.cli_error import CliError
from .shared.errors.model.exit_code import ExitCode
from .shared.errors.utils.error_report import error_report
from .shared.errors.utils.safe_errors import safe_errors
from .shared.report.utils.report_writer import write_report


def main(argv: Sequence[str] | None = None) -> int:
    """Run one command and return its exit code."""
    allow_any_text()
    arguments = parse_arguments(argv)
    harden_environment()
    interrupt_on_termination()
    console = configure_logging(verbose=arguments.verbose)
    try:
        with captured_stdout(show=arguments.verbose), safe_errors():
            report = run_command(arguments)
    except CliError as error:
        report = error_report(error.exit_code, str(error))
    except KeyboardInterrupt:
        report = error_report(ExitCode.INTERRUPTED, "Interrupted")
    console.finish()
    write_report(report, as_json=arguments.json)
    return report.exit_code
