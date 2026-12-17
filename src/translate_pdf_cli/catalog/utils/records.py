# Copyright (c) 2026 Jhonatan Nunez. All rights reserved.
"""Store series and glossary terms with the SDK."""

from translate_pdf.sdk.v1 import DatabaseConfig, TranslationSDK

from ...arguments.model.glossary_request import GlossaryRequest
from ...arguments.model.series_request import SeriesRequest
from ...shared.errors.model.cli_error import CliError
from ...shared.errors.model.exit_code import ExitCode
from ...shared.errors.utils.library_error import raised_by_library


def save_series(request: SeriesRequest) -> dict[str, object]:
    """Register a series, or add aliases to a registered one."""
    sdk = _sdk()
    try:
        sdk.save_series(request.title, request.aliases)
    except ValueError as error:
        raise _rejected(error) from None
    return {}


def save_glossary_term(request: GlossaryRequest) -> dict[str, object]:
    """Store one term of a series and its translations."""
    sdk = _sdk()
    try:
        sdk.save_glossary_term(
            request.series,
            request.source,
            request.term,
            request.translations,
            request.kind,
        )
    except ValueError as error:
        raise _rejected(error) from None
    return {}


def _sdk() -> TranslationSDK:
    try:
        return TranslationSDK(DatabaseConfig.from_env())
    except RuntimeError as error:
        # These messages name the missing setting and never echo a value.
        raise CliError(ExitCode.CONFIGURATION, str(error)) from None


def _rejected(error: ValueError) -> BaseException:
    """Return the error to raise: the library's own message, or the original."""
    if not raised_by_library(error):
        return error
    return CliError(ExitCode.INPUT_REJECTED, str(error))
