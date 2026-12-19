# Copyright (c) 2026 Jhonatan Nunez
# SPDX-License-Identifier: AGPL-3.0-only
"""Run the requested command."""

from typing import assert_never

from .arguments.model.arguments import Arguments
from .arguments.model.command import Command
from .catalog.utils.languages import show_languages
from .shared.report.model.report import Report


def run_command(arguments: Arguments) -> Report:
    """Run the command and return its result.

    The commands that load LiteLLM, which takes seconds, are imported only
    when they run.
    """
    match arguments.command:
        case Command.TRANSLATE:
            from .translation.utils.runner import translate_documents

            return translate_documents(arguments)
        case Command.SERIES_ADD:
            from .catalog.utils.series import add_series

            return add_series(arguments)
        case Command.SERIES_LIST:
            from .catalog.utils.series import show_series

            return show_series()
        case Command.GLOSSARY_ADD:
            from .catalog.utils.glossary import add_glossary_term

            return add_glossary_term(arguments)
        case Command.GLOSSARY_LIST:
            from .catalog.utils.glossary import show_glossary

            return show_glossary(arguments)
        case Command.LANGUAGES:
            return show_languages()
        case _:
            # mypy reports a command that has no case above.
            assert_never(arguments.command)
