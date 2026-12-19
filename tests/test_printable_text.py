# Copyright (c) 2026 Jhonatan Nunez
# SPDX-License-Identifier: AGPL-3.0-only
import pytest

from translate_pdf_cli.shared.text.utils.printable_text import printable


@pytest.mark.parametrize(
    "character",
    [
        "\0",
        "\n",
        "\r",
        "\x1b",
        "\x7f",
        # The one-byte form of ESC [.
        "\x9b",
        # Shows the rest of the line backwards.
        "\u202e",
        "\u2066",
    ],
)
def test_controls_are_replaced(character: str) -> None:
    assert printable(f"a{character}b.pdf") == "a\ufffdb.pdf"


@pytest.mark.parametrize(
    "text",
    [
        "One Piece (vol. 1).pdf",
        "ワンピース 第1巻",
        "원피스",
        "مرحبا",
        "e\u0301",
        # An emoji held together by zero-width joiners.
        "\U0001f468\u200d\U0001f469\u200d\U0001f467",
    ],
)
def test_text_is_kept(text: str) -> None:
    assert printable(text) == text
