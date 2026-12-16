# Copyright (c) 2026 Jhonatan Nunez. All rights reserved.
"""Store series and glossary terms with the SDK."""

from translate_pdf.sdk.v1 import DatabaseConfig, TranslationSDK

from ...arguments.model.arguments import Arguments
from ...shared.errors.model.cli_error import CliError
from ...shared.errors.model.exit_code import ExitCode


def save_series(arguments: Arguments) -> dict[str, object]:
    """Register a series, or add aliases to a registered one."""
    sdk = _sdk()
    try:
        sdk.save_series(arguments.title, arguments.aliases)
    except ValueError as error:
        raise CliError(ExitCode.INPUT_REJECTED, str(error)) from None
    return {}


def save_glossary_term(arguments: Arguments) -> dict[str, object]:
    """Store one term of a series and its translations."""
    translations = dict(arguments.translations)
    if len(translations) != len(arguments.translations):
        raise CliError(ExitCode.INPUT_REJECTED, "One --translation per language")
    sdk = _sdk()
    try:
        sdk.save_glossary_term(
            arguments.glossary_series,
            arguments.source,
            arguments.term,
            translations,
            arguments.kind,
        )
    except ValueError as error:
        raise CliError(ExitCode.INPUT_REJECTED, str(error)) from None
    return {}


def _sdk() -> TranslationSDK:
    try:
        return TranslationSDK(DatabaseConfig.from_env())
    except RuntimeError as error:
        # These messages name the missing setting and never echo a value.
        raise CliError(ExitCode.CONFIGURATION, str(error)) from None
