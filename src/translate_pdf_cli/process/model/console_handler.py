# Copyright (c) 2026 Jhonatan Nunez
# SPDX-License-Identifier: AGPL-3.0-only
"""Log output that shares standard error with a status line."""

import logging
import re
import shutil
import sys
from typing import TextIO

from ...shared.text.utils.printable_text import printable
from ..utils.text_width import fit_width, text_width
from .constant import DOCUMENT_STARTED, PROGRESS_PATTERN, STATUS_BY_MESSAGE
from .redacting_formatter import RedactingFormatter


class ConsoleHandler(logging.StreamHandler[TextIO]):
    """Log to standard error, and turn progress messages into a status line.

    Warnings describe inner steps of the library, so they are only counted.
    When verbose, every message is logged instead and there is no status line,
    which is also left out when standard error is not a terminal.
    """

    def __init__(self, *, verbose: bool) -> None:
        super().__init__(sys.stderr)
        self.setFormatter(RedactingFormatter("%(levelname)s %(name)s: %(message)s"))
        self._verbose = verbose
        self._show_status = not verbose and self.stream.isatty()
        self._document = ""
        self._status_width = 0
        self._hidden_warnings = 0

    def emit(self, record: logging.LogRecord) -> None:
        """Log the record, or update the status when it only reports progress."""
        if self._verbose:
            super().emit(record)
            return
        status = self._status(record)
        if status is not None:
            self._write_status(status)
        elif record.levelno >= logging.ERROR:
            self._clear_status()
            super().emit(record)
        elif record.levelno >= logging.WARNING:
            self._hidden_warnings += 1

    def finish(self) -> None:
        """Remove the status line and tell how many warnings were not shown."""
        self._clear_status()
        if self._hidden_warnings:
            self.stream.write(f"{self._hidden_warnings} warning(s); see them with -v\n")
            self.stream.flush()
            self._hidden_warnings = 0

    def _clear_status(self) -> None:
        if self._status_width:
            self.stream.write(f"\r{' ' * self._status_width}\r")
            self.stream.flush()
            self._status_width = 0

    def _status(self, record: logging.LogRecord) -> str | None:
        """Return the status a message stands for, or None for other messages."""
        message = record.getMessage()
        if message.startswith(DOCUMENT_STARTED):
            self._document = message.removeprefix(DOCUMENT_STARTED)
            return f"{self._document}: starting"
        for start, status in STATUS_BY_MESSAGE.items():
            if message.startswith(start):
                progress = re.search(PROGRESS_PATTERN, message)
                count = f" {progress[1]}" if progress else ""
                return f"{self._document}: {status}{count}"
        return None

    def _write_status(self, status: str) -> None:
        if not self._show_status:
            return
        self._clear_status()
        text = fit_width(printable(status), shutil.get_terminal_size().columns - 1)
        self.stream.write(text)
        self.stream.flush()
        self._status_width = text_width(text)
