# Copyright (c) 2026 Jhonatan Nunez. All rights reserved.
"""Safe reading of the input PDF."""

import os
import stat
from pathlib import Path

from translate_pdf.shared.pdf.model.constant import (
    MAX_PDF_SIZE_BYTES,
    MAX_PDF_SIZE_MIB,
)

from ...shared.errors.model.cli_error import CliError
from ...shared.errors.model.exit_code import ExitCode
from ..model.constant import READ_FLAGS


def read_pdf(path: Path) -> bytes:
    """Read a regular, size-limited file that starts like a PDF."""
    if path.suffix.lower() != ".pdf":
        raise CliError(ExitCode.INPUT_REJECTED, "Input file must end with .pdf")
    try:
        with os.fdopen(os.open(path, READ_FLAGS), "rb") as stream:
            if not stat.S_ISREG(os.fstat(stream.fileno()).st_mode):
                raise CliError(ExitCode.INPUT_REJECTED, "Input is not a regular file")
            # One byte more than the limit detects oversized and growing files.
            content = stream.read(MAX_PDF_SIZE_BYTES + 1)
    except OSError:
        raise CliError(ExitCode.INPUT_REJECTED, "Input cannot be read") from None
    if len(content) > MAX_PDF_SIZE_BYTES:
        raise CliError(ExitCode.INPUT_REJECTED, f"Input exceeds {MAX_PDF_SIZE_MIB} MiB")
    if not content.startswith(b"%PDF-"):
        raise CliError(ExitCode.INPUT_REJECTED, "Input is not a PDF")
    return content
