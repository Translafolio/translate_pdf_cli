# Copyright (c) 2026 Jhonatan Nunez. All rights reserved.
"""Rendering options given on the command line."""

from typing import TypedDict


class RenderingOptions(TypedDict, total=False):
    """Text2PdfConfig keyword arguments; a missing key keeps the library default."""

    background_color: str
    background_opacity: float
    text_color: str
    font_family: str
    font_size: float
    box_padding_rem: float
    preserve_style: bool
