# Copyright (c) 2026 Jhonatan Nunez
# SPDX-License-Identifier: AGPL-3.0-only
"""Series and their alternative titles."""

from translate_pdf.sdk.v1 import TranslationSDK
from translate_pdf.shared.database.utils.connection_provider import (
    PostgresConnectionProvider,
)
from translate_pdf.shared.database.utils.connection_scope import (
    use_connection_provider,
)
from translate_pdf.shared.database.utils.series_repository import list_series
from translate_pdf.shared.series.model.series import Series

from ...arguments.model.arguments import Arguments
from ...shared.database.utils.database_settings import database_config
from ...shared.errors.model.exit_code import ExitCode
from ...shared.errors.utils.safe_errors import safe_errors
from ...shared.report.model.report import Report


def add_series(arguments: Arguments) -> Report:
    """Register a series, or add aliases to a registered one."""
    sdk = TranslationSDK(database_config())
    with safe_errors(rejected_value=ExitCode.INPUT_REJECTED):
        sdk.save_series(arguments.title, arguments.aliases)
    return Report({"title": arguments.title}, (f"Saved series: {arguments.title}",))


def show_series() -> Report:
    """List every series with its aliases."""
    with use_connection_provider(PostgresConnectionProvider(database_config())):
        catalog = list_series()
    return Report(
        {
            "series": [
                {"title": series.title, "aliases": list(series.aliases)}
                for series in catalog
            ]
        },
        tuple(_line(series) for series in catalog)
        or ("No series yet; add one with 'series add'",),
    )


def _line(series: Series) -> str:
    if not series.aliases:
        return series.title
    return f"{series.title} ({', '.join(series.aliases)})"
