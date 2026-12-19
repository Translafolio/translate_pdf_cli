# Copyright (c) 2026 Jhonatan Nunez
# SPDX-License-Identifier: AGPL-3.0-only
import pytest
from translate_pdf.sdk.v1 import Language

from translate_pdf_cli.shared.language.utils.language_codes import (
    display_name,
    find_language,
    short_code,
)


@pytest.mark.parametrize(
    ("value", "language"),
    [
        ("ja", Language.JAPANESE),
        ("jpn", Language.JAPANESE),
        (" Japanese ", Language.JAPANESE),
        ("es", Language.SPANISH),
        ("pt", Language.PORTUGUESE),
        ("PT_br", Language.PORTUGUESE_BRAZIL),
        ("portuguese-brazil", Language.PORTUGUESE_BRAZIL),
        ("Portuguese Brazil", Language.PORTUGUESE_BRAZIL),
        ("klingon", None),
        ("", None),
    ],
)
def test_find_language(value: str, language: Language | None) -> None:
    assert find_language(value) is language


@pytest.mark.parametrize(
    ("language", "code"),
    [
        (Language.ENGLISH, "en"),
        (Language.JAPANESE, "ja"),
        (Language.FILIPINO, "fil"),
        (Language.PORTUGUESE, "pt"),
        # Their short codes belong to another variant.
        (Language.PORTUGUESE_BRAZIL, "pt-BR"),
        (Language.SPANISH_MEXICO, "es-MX"),
    ],
)
def test_short_code(language: Language, code: str) -> None:
    assert short_code(language) == code


@pytest.mark.parametrize("language", Language)
def test_short_code_finds_the_same_language(language: Language) -> None:
    assert find_language(short_code(language)) is language


@pytest.mark.parametrize("language", Language)
def test_display_name_finds_the_same_language(language: Language) -> None:
    assert find_language(display_name(language)) is language


def test_display_name() -> None:
    assert display_name(Language.JAPANESE) == "Japanese"
    assert display_name(Language.PORTUGUESE_BRAZIL) == "Portuguese Brazil"
