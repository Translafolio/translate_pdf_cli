# Copyright (c) 2026 Jhonatan Nunez. All rights reserved.
"""Run the chosen subcommand."""

from collections.abc import Callable

from .arguments.model.arguments import Arguments
from .arguments.model.command import Command
from .catalog.utils.records import save_glossary_term, save_series
from .translation.utils.runner import run_translation

HANDLERS: dict[Command, Callable[[Arguments], dict[str, object]]] = {
    Command.TRANSLATE: run_translation,
    Command.SERIES: save_series,
    Command.GLOSSARY: save_glossary_term,
}


def run_command(arguments: Arguments) -> dict[str, object]:
    """Run the command and return the details of its JSON result."""
    return HANDLERS[arguments.command](arguments)
