# Copyright (c) 2026 Jhonatan Nunez
# SPDX-License-Identifier: AGPL-3.0-only
"""The models the library can use."""

from enum import StrEnum


class ModelRole(StrEnum):
    """One model setting of the library, named as in its variables."""

    TRANSLATION = "TRANSLATION"
    OCR = "OCR"
    LETTERING = "LETTERING"
    LAYOUT = "LAYOUT"
    FONT_SELECTION = "FONT_SELECTION"
