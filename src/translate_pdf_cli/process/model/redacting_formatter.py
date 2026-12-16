# Copyright (c) 2026 Jhonatan Nunez. All rights reserved.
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
