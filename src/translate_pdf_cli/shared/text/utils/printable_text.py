# Copyright (c) 2026 Jhonatan Nunez
# SPDX-License-Identifier: AGPL-3.0-only
"""Text from files, models and the database, made safe for a terminal."""

import unicodedata

# They change the order in which a terminal shows the letters of a line.
_DIRECTION_CONTROLS = {"LRE", "RLE", "LRO", "RLO", "PDF", "LRI", "RLI", "FSI", "PDI"}


def printable(text: str) -> str:
    """Replace the characters that control a terminal instead of being shown.

    A file name could otherwise hide or fake output, or change the clipboard.
    """
    return "".join(
        "\N{REPLACEMENT CHARACTER}" if _controls_terminal(character) else character
        for character in text
    )


def _controls_terminal(character: str) -> bool:
    return (
        unicodedata.category(character) == "Cc"
        or unicodedata.bidirectional(character) in _DIRECTION_CONTROLS
    )
