# Copyright (c) 2026 Jhonatan Nunez
# SPDX-License-Identifier: AGPL-3.0-only
"""Commands of the CLI."""

from enum import StrEnum


class Command(StrEnum):
    """What one run of the CLI does."""

    TRANSLATE = "translate"
    SERIES_ADD = "series add"
    SERIES_LIST = "series list"
    GLOSSARY_ADD = "glossary add"
    GLOSSARY_LIST = "glossary list"
    LANGUAGES = "languages"
