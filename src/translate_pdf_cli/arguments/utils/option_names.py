# Copyright (c) 2026 Jhonatan Nunez
# SPDX-License-Identifier: AGPL-3.0-only
"""Option names in library messages."""

from ..model.constant import OPTION_FLAGS


def with_option_name(message: str) -> str:
    """Name the option in a message that starts with a library setting name."""
    setting, separator, rest = message.partition(" ")
    flag = OPTION_FLAGS.get(setting)
    if flag is None:
        return message
    return f"{flag}{separator}{rest}"
