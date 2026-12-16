# Copyright (c) 2026 Jhonatan Nunez. All rights reserved.
"""Logging setup."""

import logging
import sys

from ..model.constant import SILENCED_LOGGERS
from ..model.redacting_formatter import RedactingFormatter


def configure_logging() -> None:
    """Send redacted warnings and errors to standard error."""
    handler = logging.StreamHandler(sys.stderr)
    handler.setFormatter(RedactingFormatter("%(levelname)s %(name)s: %(message)s"))
    logging.basicConfig(level=logging.WARNING, handlers=[handler], force=True)
    for name in SILENCED_LOGGERS:
        logging.getLogger(name).disabled = True
