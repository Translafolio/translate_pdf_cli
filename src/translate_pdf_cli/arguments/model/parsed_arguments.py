# Copyright (c) 2026 Jhonatan Nunez. All rights reserved.
"""Raw values of the parsed command line, before they become a request."""

import argparse
from pathlib import Path

from translate_pdf.sdk.v1 import GlossaryTermKind, Language, OCRDpi, OcrProviderType


class ParsedArguments(argparse.Namespace):
    """Typed argparse namespace. Only the chosen command's values are set.

    Only the parser reads it: commands receive their own request type.
    """

    command: str

    # translate
    input: Path
    output: Path
    source: Language
    target: Language
    force: bool
    no_cache: bool
    pages: tuple[int, ...] | None
    series: str | None
    skip_translation: bool
    artifacts: Path | None
    keep_intermediate: bool
    ocr_provider: OcrProviderType
    ocr_dpi: OCRDpi | None
    ocr_workers: int | None
    min_text_length: int | None
    min_drawings: int | None
    min_image_coverage: float | None
    background_color: str | None
    background_opacity: float | None
    text_color: str | None
    font_family: str | None
    font_size: float | None
    box_padding: float | None
    preserve_style: bool | None
    translate_artwork_lettering: bool
    debug_overlay: bool

    # series
    title: str
    aliases: list[str]

    # glossary
    glossary_series: str
    term: str
    translations: list[tuple[Language, str]]
    kind: GlossaryTermKind
