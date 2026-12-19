# Copyright (c) 2026 Jhonatan Nunez
# SPDX-License-Identifier: AGPL-3.0-only
"""Log formatting that keeps sensitive details out."""

import logging
from types import TracebackType

from ...shared.errors.utils.provider_message import without_provider_message
from ...shared.text.utils.printable_text import printable


class RedactingFormatter(logging.Formatter):
    """Drop tracebacks and provider messages, which may hold document text."""

    def formatMessage(self, record: logging.LogRecord) -> str:
        return printable(without_provider_message(super().formatMessage(record)))

    def formatException(
        self,
        ei: tuple[type[BaseException], BaseException, TracebackType | None]
        | tuple[None, None, None],
    ) -> str:
        return "(details redacted)"
