# Copyright (c) 2026 Jhonatan Nunez
# SPDX-License-Identifier: AGPL-3.0-only
"""Signal handling."""

import signal


def interrupt_on_termination() -> None:
    """Treat SIGTERM like Ctrl+C so that temporary documents get deleted."""
    signal.signal(signal.SIGTERM, signal.default_int_handler)
