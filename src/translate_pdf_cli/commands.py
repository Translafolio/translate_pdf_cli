# Copyright (c) 2026 Jhonatan Nunez. All rights reserved.
"""Run the requested command."""

from .arguments.model.request import Request
from .arguments.model.series_request import SeriesRequest
from .arguments.model.translate_request import TranslateRequest
from .catalog.utils.records import save_glossary_term, save_series
from .translation.utils.runner import run_translation


def run_command(request: Request) -> dict[str, object]:
    """Run the command and return the details of its JSON result."""
    match request:
        case TranslateRequest():
            return run_translation(request)
        case SeriesRequest():
            return save_series(request)
        case _:
            return save_glossary_term(request)
