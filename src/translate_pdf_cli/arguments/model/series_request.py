# Copyright (c) 2026 Jhonatan Nunez. All rights reserved.
"""A request to register a series."""

from dataclasses import dataclass


@dataclass(frozen=True)
class SeriesRequest:
    """Values of the series command."""

    title: str
    aliases: tuple[str, ...]
