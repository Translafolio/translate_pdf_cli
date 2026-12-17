# Copyright (c) 2026 Jhonatan Nunez. All rights reserved.
"""SDK options taken from the command line.

Options that were not given are left out, so that library defaults apply.
"""

from ...arguments.model.translate_request import TranslateRequest
from ..model.ocr_options import OcrOptions
from ..model.rendering_options import RenderingOptions


def ocr_options(arguments: TranslateRequest) -> OcrOptions:
    """Return the OCR options that were given."""
    options = OcrOptions()
    if arguments.ocr_dpi is not None:
        options["ocr_dpi"] = arguments.ocr_dpi
    if arguments.ocr_workers is not None:
        options["max_workers"] = arguments.ocr_workers
    if arguments.min_text_length is not None:
        options["minimum_extracted_text_length"] = arguments.min_text_length
    if arguments.min_drawings is not None:
        options["minimum_drawing_count_for_ocr"] = arguments.min_drawings
    if arguments.min_image_coverage is not None:
        options["minimum_image_coverage_for_ocr"] = arguments.min_image_coverage
    return options


def rendering_options(arguments: TranslateRequest) -> RenderingOptions:
    """Return the rendering options that were given."""
    options = RenderingOptions()
    if arguments.background_color is not None:
        options["background_color"] = arguments.background_color
    if arguments.background_opacity is not None:
        options["background_opacity"] = arguments.background_opacity
    if arguments.text_color is not None:
        options["text_color"] = arguments.text_color
    if arguments.font_family is not None:
        options["font_family"] = arguments.font_family
    if arguments.font_size is not None:
        options["font_size"] = arguments.font_size
    if arguments.box_padding is not None:
        options["box_padding_rem"] = arguments.box_padding
    if arguments.preserve_style is not None:
        options["preserve_style"] = arguments.preserve_style
    return options
