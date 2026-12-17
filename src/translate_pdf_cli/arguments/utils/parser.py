# Copyright (c) 2026 Jhonatan Nunez. All rights reserved.
"""Command-line parsing. Secrets are deliberately not accepted here."""

import argparse
from collections.abc import Sequence
from importlib.metadata import version
from pathlib import Path

from translate_pdf.sdk.v1 import GlossaryTermKind, Language, OCRDpi, OcrProviderType

from ..model.command import Command
from ..model.glossary_request import GlossaryRequest
from ..model.parsed_arguments import ParsedArguments
from ..model.request import Request
from ..model.series_request import SeriesRequest
from ..model.translate_request import TranslateRequest
from . import value_types

PROGRAM = "translate-pdf-cli"
ENVIRONMENT_HELP = (
    "Credentials and model settings come from environment variables. "
    "Put -- before values that are not trusted."
)


def parse_arguments(argv: Sequence[str] | None) -> Request:
    """Parse the command line, exiting with code 2 on invalid usage."""
    parser = argparse.ArgumentParser(
        prog=PROGRAM,
        description="Translate PDFs and manage series glossaries.",
        epilog=ENVIRONMENT_HELP,
        allow_abbrev=False,
    )
    parser.add_argument(
        "--version",
        action="version",
        version=(
            f"{PROGRAM} {version(PROGRAM)} (translate-pdf {version('translate-pdf')})"
        ),
    )
    commands = parser.add_subparsers(dest="command", metavar="COMMAND", required=True)
    translate = commands.add_parser(
        Command.TRANSLATE,
        help="translate one PDF",
        description="Translate one PDF.",
        epilog=ENVIRONMENT_HELP,
        allow_abbrev=False,
    )
    _add_translate_arguments(translate)
    series = commands.add_parser(
        Command.SERIES,
        help="register a series or add aliases to it",
        description="Register a series, or add alternative titles to a known one.",
        allow_abbrev=False,
    )
    series.add_argument("title", help="series title, such as 'One Piece'")
    series.add_argument(
        "--alias",
        dest="aliases",
        action="append",
        default=[],
        metavar="TITLE",
        help="alternative title used to recognize the series; repeatable",
    )
    glossary = commands.add_parser(
        Command.GLOSSARY,
        help="store a glossary term of a series",
        description=(
            "Store a series term and its translation per target language. "
            "An unknown series is registered."
        ),
        allow_abbrev=False,
    )
    _add_glossary_arguments(glossary)
    parsed = parser.parse_args(argv, ParsedArguments())
    command = Command(parsed.command)
    if command is Command.TRANSLATE:
        if parsed.keep_intermediate and parsed.artifacts is None:
            translate.error("--keep-intermediate requires --artifacts")
        return _translate_request(parsed)
    if command is Command.SERIES:
        return SeriesRequest(title=parsed.title, aliases=tuple(parsed.aliases))
    translations = dict(parsed.translations)
    if len(translations) != len(parsed.translations):
        glossary.error("give one --translation per language")
    return GlossaryRequest(
        series=parsed.glossary_series,
        source=parsed.source,
        term=parsed.term,
        translations=translations,
        kind=parsed.kind,
    )


def _translate_request(parsed: ParsedArguments) -> TranslateRequest:
    return TranslateRequest(
        input=parsed.input,
        output=parsed.output,
        source=parsed.source,
        target=parsed.target,
        force=parsed.force,
        no_cache=parsed.no_cache,
        pages=parsed.pages,
        series=parsed.series,
        skip_translation=parsed.skip_translation,
        artifacts=parsed.artifacts,
        keep_intermediate=parsed.keep_intermediate,
        ocr_provider=parsed.ocr_provider,
        ocr_dpi=parsed.ocr_dpi,
        ocr_workers=parsed.ocr_workers,
        min_text_length=parsed.min_text_length,
        min_drawings=parsed.min_drawings,
        min_image_coverage=parsed.min_image_coverage,
        background_color=parsed.background_color,
        background_opacity=parsed.background_opacity,
        text_color=parsed.text_color,
        font_family=parsed.font_family,
        font_size=parsed.font_size,
        box_padding=parsed.box_padding,
        preserve_style=parsed.preserve_style,
        translate_artwork_lettering=parsed.translate_artwork_lettering,
        debug_overlay=parsed.debug_overlay,
    )


def _add_translate_arguments(parser: argparse.ArgumentParser) -> None:
    languages = ", ".join(Language)
    parser.add_argument("input", type=Path, help="PDF to translate")
    parser.add_argument("output", type=Path, help="translated PDF to create")
    parser.add_argument(
        "source",
        type=value_types.language,
        metavar="SOURCE",
        help=f"one of: {languages}",
    )
    parser.add_argument(
        "target",
        type=value_types.language,
        metavar="TARGET",
        help="same codes as SOURCE",
    )
    parser.add_argument(
        "--force", action="store_true", help="replace an existing output file"
    )
    parser.add_argument(
        "--no-cache", action="store_true", help="ignore previously stored results"
    )
    parser.add_argument(
        "--pages",
        type=value_types.page_selection,
        metavar="LIST",
        help="translate only these 1-based pages, such as 1,3,5-8",
    )
    parser.add_argument(
        "--series",
        metavar="TITLE",
        help="series whose glossary applies; guessed from the PDF when omitted",
    )
    parser.add_argument(
        "--skip-translation",
        action="store_true",
        help="place the OCR text back untranslated, to check text placement",
    )
    parser.add_argument(
        "--artifacts",
        type=Path,
        metavar="DIR",
        help="keep the run report and rendered output in this directory",
    )
    parser.add_argument(
        "--keep-intermediate",
        action="store_true",
        help="also keep the OCR and translation artifacts; requires --artifacts",
    )

    ocr = parser.add_argument_group("OCR")
    ocr.add_argument(
        "--ocr-provider",
        type=OcrProviderType,
        choices=list(OcrProviderType),
        default=OcrProviderType.RAPIDOCR,
        help="default: %(default)s",
    )
    ocr.add_argument(
        "--ocr-dpi",
        type=value_types.ocr_dpi,
        metavar="PRESET",
        help="one of: " + ", ".join(value_types.dpi_name(dpi) for dpi in OCRDpi),
    )
    ocr.add_argument(
        "--ocr-workers",
        type=value_types.positive_int,
        metavar="N",
        help="concurrent OCR workers",
    )
    ocr.add_argument(
        "--min-text-length",
        type=value_types.non_negative_int,
        metavar="N",
        help="native text below this length makes a raster page an OCR candidate",
    )
    ocr.add_argument(
        "--min-drawings",
        type=value_types.non_negative_int,
        metavar="N",
        help="pages with at least this many drawings are always OCRed",
    )
    ocr.add_argument(
        "--min-image-coverage",
        type=float,
        metavar="FRACTION",
        help="pages where an image covers at least this fraction are always OCRed",
    )

    rendering = parser.add_argument_group("rendering")
    rendering.add_argument(
        "--background-color", metavar="#RRGGBB", help="behind replacement text"
    )
    rendering.add_argument(
        "--background-opacity",
        type=float,
        metavar="0-1",
        help="opacity of replacement boxes",
    )
    rendering.add_argument("--text-color", metavar="#RRGGBB")
    rendering.add_argument("--font-family", metavar="NAME", help="use this font only")
    rendering.add_argument(
        "--font-size", type=float, metavar="POINTS", help="use this size only"
    )
    rendering.add_argument(
        "--box-padding",
        type=float,
        metavar="REM",
        help="padding around replacement text",
    )
    rendering.add_argument(
        "--no-preserve-style",
        dest="preserve_style",
        action="store_const",
        const=False,
        help="do not match the original lettering style",
    )
    rendering.add_argument(
        "--translate-artwork-lettering",
        action="store_true",
        help="also replace sound effects and title logos drawn in the artwork",
    )
    rendering.add_argument(
        "--debug-overlay",
        action="store_true",
        help="add pages outlining the OCR and text boxes, with a color legend",
    )


def _add_glossary_arguments(parser: argparse.ArgumentParser) -> None:
    parser.add_argument(
        "glossary_series", metavar="SERIES", help="series title or alias"
    )
    parser.add_argument(
        "source",
        type=value_types.language,
        metavar="SOURCE",
        help="language the term is written in",
    )
    parser.add_argument("term", help="the term as printed, such as エルバフ")
    parser.add_argument(
        "--translation",
        dest="translations",
        type=value_types.translation,
        action="append",
        required=True,
        metavar="LANG=TEXT",
        help="translation in one target language, such as spa=Elbaf; repeatable",
    )
    kinds = [kind.lower() for kind in GlossaryTermKind]
    parser.add_argument(
        "--kind",
        type=value_types.term_kind,
        default=GlossaryTermKind.OTHER,
        metavar="KIND",
        help=f"one of: {', '.join(kinds)} (default: other)",
    )
