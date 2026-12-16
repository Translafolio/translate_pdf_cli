# Copyright (c) 2026 Jhonatan Nunez. All rights reserved.
"""Command-line parsing. Secrets are deliberately not accepted here."""

import argparse
from collections.abc import Sequence
from importlib.metadata import version
from pathlib import Path

from translate_pdf.sdk.v1 import GlossaryTermKind, Language, OCRDpi, OcrProviderType

from ..model.arguments import Arguments
from ..model.command import Command
from . import value_types

PROGRAM = "translate-pdf-cli"
ENVIRONMENT_HELP = (
    "Credentials and model settings come from environment variables, or from a "
    ".env file in the working directory. Put -- before values that are not trusted."
)


def parse_arguments(argv: Sequence[str] | None) -> Arguments:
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
    common = _common_options()
    translate = commands.add_parser(
        Command.TRANSLATE,
        parents=[common],
        help="translate one PDF",
        description="Translate one PDF.",
        epilog=ENVIRONMENT_HELP,
        allow_abbrev=False,
    )
    _add_translate_arguments(translate)
    series = commands.add_parser(
        Command.SERIES,
        parents=[common],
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
        parents=[common],
        help="store a glossary term of a series",
        description=(
            "Store a series term and its translation per target language. "
            "An unknown series is registered."
        ),
        allow_abbrev=False,
    )
    _add_glossary_arguments(glossary)
    arguments = parser.parse_args(argv, Arguments())
    # Subparsers store the plain name.
    arguments.command = Command(arguments.command)
    if (
        arguments.command is Command.TRANSLATE
        and arguments.keep_intermediate
        and arguments.artifacts is None
    ):
        translate.error("--keep-intermediate requires --artifacts")
    return arguments


def _common_options() -> argparse.ArgumentParser:
    common = argparse.ArgumentParser(add_help=False)
    env = common.add_mutually_exclusive_group()
    env.add_argument(
        "--env-file",
        type=Path,
        metavar="PATH",
        help="read settings from this file instead of ./.env",
    )
    env.add_argument(
        "--no-env-file", action="store_true", help="do not read any .env file"
    )
    return common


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
