# Copyright (c) 2026 Jhonatan Nunez
# SPDX-License-Identifier: AGPL-3.0-only
"""Safe writing of the translated PDF."""

import os
import tempfile
from pathlib import Path

from ...shared.errors.model.cli_error import CliError
from ...shared.errors.model.exit_code import ExitCode
from ..model.constant import CREATE_FLAGS, OWNER_ONLY


def check_output(input_path: Path, output_path: Path, *, force: bool) -> None:
    """Reject a bad destination before any time is spent translating."""
    if output_path.suffix.lower() != ".pdf":
        raise CliError(ExitCode.OUTPUT_ERROR, "Output file must end with .pdf")
    if not output_path.parent.is_dir():
        raise CliError(ExitCode.OUTPUT_ERROR, "Output directory does not exist")
    if output_path.is_dir():
        raise CliError(ExitCode.OUTPUT_ERROR, "Output path is a directory")
    if not (output_path.exists() or output_path.is_symlink()):
        return
    if not force:
        raise CliError(ExitCode.OUTPUT_ERROR, "Output exists; pass --force")
    both_exist = output_path.exists() and input_path.exists()
    if both_exist and output_path.samefile(input_path):
        raise CliError(ExitCode.OUTPUT_ERROR, "Output must differ from input")


def write_result(path: Path, content: bytes, *, force: bool) -> None:
    """Write an owner-only file without silently replacing anything."""
    try:
        if force:
            # Write beside the target, then swap it in as one step.
            descriptor, name = tempfile.mkstemp(dir=path.parent, suffix=".tmp")
            target = Path(name)
        else:
            descriptor = os.open(path, CREATE_FLAGS, OWNER_ONLY)
            target = path
        try:
            with os.fdopen(descriptor, "wb") as stream:
                stream.write(content)
            if force:
                os.replace(target, path)
        except BaseException:
            target.unlink(missing_ok=True)
            raise
    except OSError:
        raise CliError(ExitCode.OUTPUT_ERROR, "Output cannot be written") from None
