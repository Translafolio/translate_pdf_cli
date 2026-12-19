# Copyright (c) 2026 Jhonatan Nunez
# SPDX-License-Identifier: AGPL-3.0-only
"""Names and codes people can use for the languages of the library."""

from functools import cache

from translate_pdf.shared.language.model.language import Language

from ..model.constant import TWO_LETTER_CODES


def find_language(value: str) -> Language | None:
    """Return the language with this code, tag or name, in any letter case."""
    return _names().get("-".join(value.lower().replace("_", " ").split()))


def short_code(language: Language) -> str:
    """Return the shortest code of a language, such as ``ja`` or ``pt-BR``."""
    for code, known in _short_codes().items():
        if known is language:
            return code
    return language.value


def display_name(language: Language) -> str:
    """Return the name of a language, such as ``Portuguese Brazil``."""
    return language.name.replace("_", " ").title()


@cache
def _short_codes() -> dict[str, Language]:
    """Map codes without a region; a shared one means the first variant."""
    codes = dict(TWO_LETTER_CODES)
    for language in Language:
        codes.setdefault(language.value.partition("-")[0], language)
    return codes


@cache
def _names() -> dict[str, Language]:
    names = dict(_short_codes())
    for language in Language:
        names[language.value.lower()] = language
        names[language.name.lower().replace("_", "-")] = language
    return names
