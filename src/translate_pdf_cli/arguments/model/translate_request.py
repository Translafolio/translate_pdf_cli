# Copyright (c) 2026 Jhonatan Nunez. All rights reserved.
"""A request to translate one PDF."""

from dataclasses import dataclass
from pathlib import Path

from translate_pdf.sdk.v1 import Language, OCRDpi, OcrProviderType


@dataclass(frozen=True)
class TranslateRequest:
    """Values of the translate command.

    Optional tuning values are None when not given, so that the library's own
    defaults apply.
    """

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
