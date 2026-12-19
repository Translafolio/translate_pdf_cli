# Copyright (c) 2026 Jhonatan Nunez
# SPDX-License-Identifier: AGPL-3.0-only
"""Conversion of any failure into one whose message is safe to show."""

from collections.abc import Iterator
from contextlib import contextmanager

from psycopg2 import OperationalError
from psycopg2.errors import UndefinedTable
from translate_pdf.shared.pdf.model.pdf_validation_error import PdfValidationError
from translate_pdf.translate.model.translation_request_error import (
    TranslationRequestError,
)
from translate_pdf.translate.model.translation_response_error import (
    TranslationResponseError,
)

from ..model.cli_error import CliError
from ..model.constant import LIBRARY_PREFIX, MODEL_CLIENT_PREFIX
from ..model.exit_code import ExitCode


@contextmanager
def safe_errors(rejected_value: ExitCode = ExitCode.FAILED) -> Iterator[None]:
    """Raise every failure as a CliError.

    ``rejected_value`` is the exit code of a value that translate-pdf rejects.
    """
    try:
        yield
    except CliError:
        raise
    except PdfValidationError as error:
        raise CliError(ExitCode.INPUT_REJECTED, str(error)) from None
    except OperationalError:
        raise CliError(
            ExitCode.CONFIGURATION,
            "Database connection failed; check DB_HOST, DB_PORT, POSTGRES_DB, "
            "APP_USER and APP_PASSWORD",
        ) from None
    except UndefinedTable:
        raise CliError(
            ExitCode.CONFIGURATION,
            "The database does not have the translate-pdf schema",
        ) from None
    except TranslationRequestError as error:
        raise CliError(ExitCode.FAILED, _failed_request(error)) from None
    except Exception as error:
        if isinstance(error, ValueError) and raised_by_library(error):
            raise CliError(rejected_value, str(error)) from None
        if isinstance(error, RuntimeError) and raised_by_library(error):
            raise CliError(ExitCode.FAILED, str(error)) from None
        raise CliError(ExitCode.FAILED, _unexpected(error)) from error


def _failed_request(error: TranslationRequestError) -> str:
    """Describe the cause: the error itself may quote translated text."""
    cause = error.__cause__
    if isinstance(cause, TranslationResponseError):
        return f"Translation failed: {cause.reason}"
    return _unexpected(cause if isinstance(cause, Exception) else error)


def _unexpected(error: Exception) -> str:
    """Name an error by its type: its message may hold document text or settings."""
    name = type(error).__name__
    status = getattr(error, "status_code", None)
    if isinstance(status, int):
        name += f" (HTTP {status})"
    if type(error).__module__.startswith(MODEL_CLIENT_PREFIX):
        return (
            f"Model request failed: {name}; check the model name, its endpoint "
            "and its API key"
        )
    return f"Failed: {name}"


def raised_by_library(error: BaseException) -> bool:
    """Whether translate-pdf itself raised the error.

    Its messages name settings and identifiers but never document text or
    secrets. Errors from other packages, which may echo either, are not shown.
    """
    traceback = error.__traceback__
    if traceback is None:
        return False
    while traceback.tb_next is not None:
        traceback = traceback.tb_next
    module = traceback.tb_frame.f_globals.get("__name__")
    return isinstance(module, str) and module.startswith(LIBRARY_PREFIX)
