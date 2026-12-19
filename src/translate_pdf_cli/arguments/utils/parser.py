# Copyright (c) 2026 Jhonatan Nunez
# SPDX-License-Identifier: AGPL-3.0-only
"""Command-line parsing. Secrets are deliberately not accepted here."""

import argparse
from collections.abc import Sequence
from importlib.metadata import version

from translate_pdf.shared.glossary.model.glossary_term_kind import GlossaryTermKind

from ..model.arguments import Arguments
from ..model.command import Command
from ..model.constant import ENVIRONMENT_HELP, EXAMPLES, PROGRAM
from . import value_types
from .translate_options import add_translate_arguments

type Subparsers = argparse._SubParsersAction[argparse.ArgumentParser]


def parse_arguments(argv: Sequence[str] | None) -> Arguments:
    """Parse the command line, exiting with code 2 on invalid usage."""
    parser = argparse.ArgumentParser(
        prog=PROGRAM,
        description="Translate PDFs, keeping their layout and lettering.",
        epilog=f"{EXAMPLES}\n\n{ENVIRONMENT_HELP}",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        allow_abbrev=False,
        suggest_on_error=True,
    )
    parser.add_argument(
        "--version",
        action="version",
        version=(
            f"{PROGRAM} {version(PROGRAM)} (translate-pdf {version('translate-pdf')})"
        ),
    )
    commands = parser.add_subparsers(metavar="COMMAND", required=True)
    translate = _add_command(
        commands, "translate", Command.TRANSLATE, "translate one or more PDFs"
    )
    # The generated usage lists every option, which would bury error messages.
    translate.usage = f"{translate.prog} FILE... --from LANG --to LANG [options]"
    add_translate_arguments(translate)
    _add_series_commands(_add_group(commands, "series", "name series and aliases"))
    _add_glossary_commands(
        _add_group(commands, "glossary", "fix how the terms of a series translate")
    )
    _add_command(commands, "languages", Command.LANGUAGES, "list the language codes")
    arguments = parser.parse_args(argv, Arguments())
    if arguments.command is Command.TRANSLATE:
        _check_translate(translate, arguments)
    return arguments


def _check_translate(parser: argparse.ArgumentParser, arguments: Arguments) -> None:
    """Reject options that do not work together."""
    if arguments.keep_intermediate and arguments.artifacts is None:
        parser.error("--keep-intermediate requires --artifacts")
    if arguments.output is not None and len(arguments.inputs) > 1:
        parser.error("--output takes one FILE; use --output-dir for several")


def _add_group(commands: Subparsers, name: str, summary: str) -> Subparsers:
    """Add a command that only holds other commands."""
    parser = commands.add_parser(
        name,
        help=summary,
        description=_sentence(summary),
        allow_abbrev=False,
        suggest_on_error=True,
    )
    return parser.add_subparsers(metavar="COMMAND", required=True)


def _add_command(
    commands: Subparsers, name: str, command: Command, summary: str
) -> argparse.ArgumentParser:
    """Add a command with the options that every command has."""
    parser = commands.add_parser(
        name,
        help=summary,
        description=_sentence(summary),
        epilog=ENVIRONMENT_HELP,
        allow_abbrev=False,
        suggest_on_error=True,
    )
    parser.set_defaults(command=command)
    parser.add_argument(
        "--json", action="store_true", help="print the result as one JSON line"
    )
    parser.add_argument(
        "-v", "--verbose", action="store_true", help="log each step of the work"
    )
    return parser


def _sentence(summary: str) -> str:
    return f"{summary[0].upper()}{summary[1:]}."


def _add_series_commands(commands: Subparsers) -> None:
    add = _add_command(
        commands, "add", Command.SERIES_ADD, "add a series, or aliases to a known one"
    )
    add.add_argument("title", metavar="TITLE", help="such as 'One Piece'")
    add.add_argument(
        "-a",
        "--alias",
        dest="aliases",
        action="append",
        default=[],
        metavar="TITLE",
        help="other title the series is recognized by; repeatable",
    )
    _add_command(commands, "list", Command.SERIES_LIST, "list the known series")


def _add_glossary_commands(commands: Subparsers) -> None:
    add = _add_command(
        commands,
        "add",
        Command.GLOSSARY_ADD,
        "add a term, or change its translations",
    )
    _add_glossary_series(add)
    add.add_argument("term", metavar="TERM", help="the term as printed")
    add.add_argument(
        "-t",
        "--to",
        dest="translations",
        type=value_types.translation,
        action="append",
        required=True,
        metavar="LANG=TEXT",
        help="translation in one language, such as en=Elbaph; repeatable",
    )
    kinds = ", ".join(kind.lower() for kind in GlossaryTermKind)
    add.add_argument(
        "-k",
        "--kind",
        type=value_types.term_kind,
        default=GlossaryTermKind.OTHER,
        metavar="KIND",
        help=f"one of: {kinds} (default: other)",
    )
    terms = _add_command(
        commands, "list", Command.GLOSSARY_LIST, "list the terms of a series"
    )
    _add_glossary_series(terms)
    terms.add_argument(
        "-t",
        "--to",
        dest="target",
        type=value_types.language,
        required=True,
        metavar="LANG",
        help="language of the translations",
    )


def _add_glossary_series(parser: argparse.ArgumentParser) -> None:
    parser.add_argument(
        "glossary_series", metavar="SERIES", help="series title or alias"
    )
    parser.add_argument(
        "-f",
        "--from",
        dest="source",
        type=value_types.language,
        required=True,
        metavar="LANG",
        help="language the terms are written in",
    )
