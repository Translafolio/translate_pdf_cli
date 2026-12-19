# Copyright (c) 2026 Jhonatan Nunez
# SPDX-License-Identifier: AGPL-3.0-only
"""Checks made before any time is spent translating."""

from translate_pdf.shared.pdf.model.pdf_validation_error import PdfValidationError
from translate_pdf.shared.pdf.utils.validation import validate_pdf

from ...shared.errors.model.cli_error import CliError
from ...shared.errors.model.exit_code import ExitCode
from ..model.document import Document
from .pdf_output import check_output


def check_document(document: Document, *, force: bool) -> None:
    """Reject a bad destination or an input that is not a usable PDF."""
    check_output(document.input, document.output, force=force)
    try:
        validate_pdf(document.input)
    except PdfValidationError as error:
        raise CliError(ExitCode.INPUT_REJECTED, str(error)) from None
    except FileNotFoundError:
        raise CliError(ExitCode.INPUT_REJECTED, "Input does not exist") from None
    except OSError:
        raise CliError(ExitCode.INPUT_REJECTED, "Input cannot be read") from None
