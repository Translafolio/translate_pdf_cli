# Copyright (c) 2026 Jhonatan Nunez
# SPDX-License-Identifier: AGPL-3.0-only
"""Languages that documents can be translated between."""

from translate_pdf.shared.language.model.language import Language

from ...shared.language.utils.language_codes import display_name, short_code
from ...shared.report.model.report import Report


def show_languages() -> Report:
    """List every language with its shortest code."""
    languages = [
        (short_code(language), display_name(language)) for language in Language
    ]
    return Report(
        {"languages": [{"code": code, "name": name} for code, name in languages]},
        tuple(f"{code:<8}{name}" for code, name in languages),
    )
