# Copyright (c) 2026 Jhonatan Nunez
# SPDX-License-Identifier: AGPL-3.0-only
"""Options of the translate command.

Defaults come from the settings classes of the library, which also validate
the values.
"""

import argparse
from pathlib import Path

from translate_pdf.ocr2pdf.model.constant import DEFAULT_LLM_OCR_MODEL
from translate_pdf.ocr2pdf.model.ocr_config import OCRConfig
from translate_pdf.ocr2pdf.model.ocr_dpi import OCRDpi
from translate_pdf.ocr2pdf.model.ocr_provider_type import OcrProviderType
from translate_pdf.text2pdf.model.text2pdf_config import Text2PdfConfig
from translate_pdf.translate.model.constant import DEFAULT_TRANSLATION_MODEL

from . import value_types


def add_translate_arguments(parser: argparse.ArgumentParser) -> None:
    """Add the arguments of the translate command."""
    parser.add_argument(
        "inputs", nargs="+", type=Path, metavar="FILE", help="PDF to translate"
    )
    parser.add_argument(
        "-f",
        "--from",
        dest="source",
        type=value_types.language,
        required=True,
        metavar="LANG",
        help="language of the document, such as ja or japanese",
    )
    parser.add_argument(
        "-t",
        "--to",
        dest="target",
        type=value_types.language,
        required=True,
        metavar="LANG",
        help="language to translate into",
    )
    parser.add_argument(
        "-p",
        "--pages",
        type=value_types.page_selection,
        metavar="LIST",
        help="translate only these pages, such as 1,3,5-8",
    )
    parser.add_argument(
        "-s",
        "--series",
        metavar="TITLE",
        help="series whose glossary applies (default: guessed from the PDF)",
    )
    parser.add_argument(
        "--no-cache", action="store_true", help="ignore previously stored results"
    )
    parser.add_argument(
        "--skip-translation",
        action="store_true",
        help="put the original text back, to check OCR and text placement",
    )
    _add_output_options(parser)
    _add_model_options(parser)
    _add_ocr_options(parser)
    _add_rendering_options(parser)


def _add_output_options(parser: argparse.ArgumentParser) -> None:
    group = parser.add_argument_group("output")
    destination = group.add_mutually_exclusive_group()
    destination.add_argument(
        "-o",
        "--output",
        type=Path,
        metavar="FILE",
        help="translated PDF to create (default: FILE.<lang>.pdf beside the input)",
    )
    destination.add_argument(
        "-d",
        "--output-dir",
        type=Path,
        metavar="DIR",
        help="directory for the translated PDFs, created when missing",
    )
    group.add_argument(
        "--force", action="store_true", help="replace existing output files"
    )
    group.add_argument(
        "--artifacts",
        type=Path,
        metavar="DIR",
        help="keep the run report here, in one directory per file when several",
    )
    group.add_argument(
        "--keep-intermediate",
        action="store_true",
        help="also keep OCR and translation artifacts; requires --artifacts",
    )


def _add_model_options(parser: argparse.ArgumentParser) -> None:
    group = parser.add_argument_group(
        "models",
        "LiteLLM model IDs, such as ollama_chat/gemma3:12b. They win over the "
        "environment variables; the defaults run on a local Ollama server.",
    )
    for flag, purpose in (
        ("--model", f"translates the text (default: {DEFAULT_TRANSLATION_MODEL})"),
        (
            "--vision-model",
            f"looks at each page to place its text (default: {DEFAULT_LLM_OCR_MODEL})",
        ),
        ("--font-model", "picks fonts that match the original (default: off)"),
    ):
        group.add_argument(flag, metavar="MODEL", help=purpose)


def _add_ocr_options(parser: argparse.ArgumentParser) -> None:
    group = parser.add_argument_group("OCR")
    group.add_argument(
        "--ocr-provider",
        type=OcrProviderType,
        choices=list(OcrProviderType),
        default=OcrProviderType.RAPIDOCR,
        help="default: %(default)s",
    )
    presets = ", ".join(value_types.dpi_name(dpi) for dpi in OCRDpi)
    default_preset = value_types.dpi_name(OCRConfig.ocr_dpi)
    group.add_argument(
        "--ocr-dpi",
        type=value_types.ocr_dpi,
        default=OCRConfig.ocr_dpi,
        metavar="PRESET",
        help=f"one of: {presets} (default: {default_preset})",
    )
    group.add_argument(
        "--ocr-workers",
        type=int,
        default=OCRConfig.max_workers,
        metavar="N",
        help="pages read at the same time (default: %(default)s)",
    )
    group.add_argument(
        "--min-text-length",
        type=int,
        default=OCRConfig.minimum_extracted_text_length,
        metavar="N",
        help="OCR image pages with less native text than this (default: %(default)s)",
    )
    group.add_argument(
        "--min-drawings",
        type=int,
        default=OCRConfig.minimum_drawing_count_for_ocr,
        metavar="N",
        help="OCR pages with at least this many drawings (default: %(default)s)",
    )
    group.add_argument(
        "--min-image-coverage",
        type=float,
        default=OCRConfig.minimum_image_coverage_for_ocr,
        metavar="0-1",
        help="OCR pages covered this much by an image (default: %(default)s)",
    )


def _add_rendering_options(parser: argparse.ArgumentParser) -> None:
    group = parser.add_argument_group(
        "rendering", "Colors left at their defaults are matched to the original."
    )
    group.add_argument(
        "--background-color",
        default=Text2PdfConfig.background_color,
        metavar="#RRGGBB",
        help="behind translated text (default: %(default)s)",
    )
    group.add_argument(
        "--background-opacity",
        type=float,
        default=Text2PdfConfig.background_opacity,
        metavar="0-1",
        help="default: %(default)s",
    )
    group.add_argument(
        "--text-color",
        default=Text2PdfConfig.text_color,
        metavar="#RRGGBB",
        help="default: %(default)s",
    )
    group.add_argument("--font-family", metavar="NAME", help="use this font only")
    group.add_argument(
        "--font-size", type=float, metavar="POINTS", help="use this size only"
    )
    group.add_argument(
        "--box-padding",
        type=float,
        default=Text2PdfConfig.box_padding_rem,
        metavar="REM",
        help="padding around translated text (default: %(default)s)",
    )
    group.add_argument(
        "--no-preserve-style",
        dest="preserve_style",
        action="store_false",
        help="do not match the original lettering style",
    )
    group.add_argument(
        "--translate-artwork-lettering",
        action="store_true",
        help="also replace sound effects and title logos drawn in the artwork",
    )
    group.add_argument(
        "--debug-overlay",
        action="store_true",
        help="add pages outlining the OCR and text boxes, with a color legend",
    )
