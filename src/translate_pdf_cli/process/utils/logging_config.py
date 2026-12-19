# Copyright (c) 2026 Jhonatan Nunez
# SPDX-License-Identifier: AGPL-3.0-only
"""Logging setup."""

import logging

from ..model.console_handler import ConsoleHandler
from ..model.constant import SILENCED_LOGGERS, STEP_LOGGERS


def configure_logging(*, verbose: bool) -> ConsoleHandler:
    """Send redacted logs to standard error, and return the handler."""
    handler = ConsoleHandler(verbose=verbose)
    logging.basicConfig(level=logging.WARNING, handlers=[handler], force=True)
    for name in STEP_LOGGERS:
        logging.getLogger(name).setLevel(logging.INFO)
    for name in SILENCED_LOGGERS:
        logging.getLogger(name).disabled = True
    return handler
