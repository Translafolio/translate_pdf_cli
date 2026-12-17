# Copyright (c) 2026 Jhonatan Nunez. All rights reserved.
"""OCR options given on the command line."""

from typing import TypedDict

from translate_pdf.sdk.v1 import OCRDpi


class OcrOptions(TypedDict, total=False):
    """OCRConfig keyword arguments; a missing key keeps the library default."""

    ocr_dpi: OCRDpi
    max_workers: int
    minimum_extracted_text_length: int
    minimum_drawing_count_for_ocr: int
    minimum_image_coverage_for_ocr: float
