# Copyright (c) 2026 Jhonatan Nunez
# SPDX-License-Identifier: AGPL-3.0-only
"""Log formatting that keeps sensitive details out."""

import logging
from types import TracebackType


class RedactingFormatter(logging.Formatter):
    """Drop tracebacks, whose messages may hold document text or settings."""

    def formatException(
        self,
        ei: tuple[type[BaseException], BaseException, TracebackType | None]
        | tuple[None, None, None],
    ) -> str:
        return "(details redacted)"
