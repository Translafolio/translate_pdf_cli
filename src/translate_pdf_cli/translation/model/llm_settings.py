# Copyright (c) 2026 Jhonatan Nunez. All rights reserved.
"""Model settings given for one role."""

from typing import TypedDict


class LlmSettings(TypedDict, total=False):
    """LlmConfig keyword arguments; a missing key keeps the library default."""

    model: str
    api_base: str
    api_key: str
    context_window_tokens: int
    max_output_tokens: int
