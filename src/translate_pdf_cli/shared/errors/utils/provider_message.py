# Copyright (c) 2026 Jhonatan Nunez
# SPDX-License-Identifier: AGPL-3.0-only
"""Messages of model providers inside those of translate-pdf."""

from ..model.constant import PROVIDER_MESSAGE


def without_provider_message(message: str) -> str:
    """Drop what the provider said, which may quote translated text."""
    return message.partition(PROVIDER_MESSAGE)[0]
