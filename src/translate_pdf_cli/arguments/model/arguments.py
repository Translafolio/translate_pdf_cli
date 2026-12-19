# Copyright (c) 2026 Jhonatan Nunez
# SPDX-License-Identifier: AGPL-3.0-only
"""Values of the command line."""

import argparse
from pathlib import Path

from translate_pdf.ocr2pdf.model.ocr_dpi import OCRDpi
from translate_pdf.ocr2pdf.model.ocr_provider_type import OcrProviderType
from translate_pdf.shared.glossary.model.glossary_term_kind import GlossaryTermKind
from translate_pdf.shared.language.model.language import Language

from .command import Command


class Arguments(argparse.Namespace):
    """Typed argparse namespace. Only the chosen command's values are set."""

    command: Command
    json: bool
    verbose: bool

    # translate, glossary
    source: Language
    target: Language

    # translate
    inputs: list[Path]
    output: Path | None
    output_dir: Path | None
    force: bool
    no_cache: bool
    pages: tuple[int, ...] | None
    series: str | None
    skip_translation: bool
    artifacts: Path | None
    keep_intermediate: bool
    model: str | None
    vision_model: str | None
    font_model: str | None
    ocr_provider: OcrProviderType
    ocr_dpi: OCRDpi
    ocr_workers: int
    min_text_length: int
    min_drawings: int
    min_image_coverage: float
    background_color: str
    background_opacity: float
    text_color: str
    font_family: str | None
    font_size: float | None
    box_padding: float
    preserve_style: bool
    translate_artwork_lettering: bool
    debug_overlay: bool

    # series add
    title: str
    aliases: list[str]

    # glossary
    glossary_series: str
    term: str
    translations: list[tuple[Language, str]]
    kind: GlossaryTermKind
