# Copyright (c) 2026 Jhonatan Nunez. All rights reserved.
"""Entry point: one JSON line on standard output, diagnostics on standard error."""

import json
import logging
from collections.abc import Sequence

from .process.utils.environment import harden_environment
from .process.utils.logging_config import configure_logging
from .process.utils.signals import interrupt_on_termination
from .process.utils.stdout import stdout_to_stderr
from .shared.errors.model.cli_error import CliError
from .shared.errors.model.exit_code import ExitCode

logger = logging.getLogger("translate_pdf_cli")


def main(argv: Sequence[str] | None = None) -> int:
    """Run one command and return its exit code."""
    harden_environment()
    configure_logging()
    interrupt_on_termination()
    try:
        # Imported late: the environment must be hardened before LiteLLM loads.
        from .arguments.utils.parser import parse_arguments
        from .process.utils.env_file import load_env_file

        arguments = parse_arguments(argv)
        load_env_file(arguments.env_file, disabled=arguments.no_env_file)
        with stdout_to_stderr():
            from .commands import run_command

            details = run_command(arguments)
    except CliError as error:
        return _fail(error.exit_code, str(error))
    except KeyboardInterrupt:
        return _fail(ExitCode.INTERRUPTED, "Interrupted")
    except Exception as error:
        # Only the type is shown: messages may hold document text or settings.
        logger.exception("Command failed: %s", type(error).__name__)
        return _fail(ExitCode.FAILED, f"Failed: {type(error).__name__}")
    print(json.dumps({"status": "completed", **details}))
    return ExitCode.OK


def _fail(exit_code: ExitCode, message: str) -> int:
    print(json.dumps({"status": "failed", "error": message}))
    return exit_code
