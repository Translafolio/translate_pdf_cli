# Copyright (c) 2026 Jhonatan Nunez. All rights reserved.
"""The models the library can use."""

from enum import StrEnum


class ModelRole(StrEnum):
    """One model setting of the library, named as in its variables."""

    TRANSLATION = "TRANSLATION"
    OCR = "OCR"
    LETTERING = "LETTERING"
    LAYOUT = "LAYOUT"
    FONT_SELECTION = "FONT_SELECTION"
