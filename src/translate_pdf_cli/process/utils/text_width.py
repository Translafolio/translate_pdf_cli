# Copyright (c) 2026 Jhonatan Nunez
# SPDX-License-Identifier: AGPL-3.0-only
"""Room that text takes in a terminal, where Japanese letters take two columns."""

import unicodedata


def text_width(text: str) -> int:
    """Return how many columns the text takes."""
    return sum(_character_width(character) for character in text)


def fit_width(text: str, columns: int) -> str:
    """Return the start of the text that fits in the columns."""
    used = 0
    for position, character in enumerate(text):
        used += _character_width(character)
        if used > columns:
            return text[:position]
    return text


def _character_width(character: str) -> int:
    if unicodedata.combining(character):
        return 0
    return 2 if unicodedata.east_asian_width(character) in {"W", "F"} else 1
