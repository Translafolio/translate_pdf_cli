# Copyright (c) 2026 Jhonatan Nunez
# SPDX-License-Identifier: AGPL-3.0-only
"""Glossary terms of a series."""

from translate_pdf.sdk.v1 import TranslationSDK
from translate_pdf.shared.database.utils.connection_provider import (
    PostgresConnectionProvider,
)
from translate_pdf.shared.database.utils.connection_scope import (
    use_connection_provider,
)
from translate_pdf.shared.database.utils.glossary_repository import load_glossary_terms
from translate_pdf.shared.database.utils.series_repository import list_series
from translate_pdf.shared.series.utils.series_match import find_series_by_name

from ...arguments.model.arguments import Arguments
from ...shared.database.utils.database_settings import database_config
from ...shared.errors.model.cli_error import CliError
from ...shared.errors.model.exit_code import ExitCode
from ...shared.errors.utils.safe_errors import safe_errors
from ...shared.language.utils.language_codes import display_name
from ...shared.report.model.report import Report


def add_glossary_term(arguments: Arguments) -> Report:
    """Store one term of a series and its translations."""
    translations = dict(arguments.translations)
    if len(translations) != len(arguments.translations):
        raise CliError(ExitCode.USAGE, "Give one --to per language")
    sdk = TranslationSDK(database_config())
    with safe_errors(rejected_value=ExitCode.INPUT_REJECTED):
        sdk.save_glossary_term(
            arguments.glossary_series,
            arguments.source,
            arguments.term,
            translations,
            arguments.kind,
        )
    return Report(
        {"series": arguments.glossary_series, "term": arguments.term},
        (f"Saved term: {arguments.term} ({', '.join(translations.values())})",),
    )


def show_glossary(arguments: Arguments) -> Report:
    """List the terms of a series that have a translation in one language."""
    with use_connection_provider(PostgresConnectionProvider(database_config())):
        series = find_series_by_name(arguments.glossary_series, list_series())
        if series is None:
            raise CliError(
                ExitCode.INPUT_REJECTED,
                f"Unknown series: {arguments.glossary_series}",
            )
        terms = load_glossary_terms(series.id, arguments.source, arguments.target)
    return Report(
        {
            "series": series.title,
            "terms": [
                {
                    "term": term.source_term,
                    "translation": term.translation,
                    "kind": term.kind.lower(),
                }
                for term in terms
            ],
        },
        tuple(
            f"{term.source_term} = {term.translation} ({term.kind.lower()})"
            for term in terms
        )
        or (f"No terms translated into {display_name(arguments.target)}",),
    )
