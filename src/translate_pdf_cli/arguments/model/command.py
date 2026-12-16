# Copyright (c) 2026 Jhonatan Nunez. All rights reserved.
"""Subcommands of the CLI."""

from enum import StrEnum


class Command(StrEnum):
    """What one run of the CLI does."""

    TRANSLATE = "translate"
    SERIES = "series"
    GLOSSARY = "glossary"
