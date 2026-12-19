# Copyright (c) 2026 Jhonatan Nunez
# SPDX-License-Identifier: AGPL-3.0-only
"""Standard streams."""

import io
import os
import sys
from collections.abc import Iterator
from contextlib import contextmanager, redirect_stdout


def allow_any_text() -> None:
    """Replace characters the terminal encoding lacks instead of failing."""
    for stream in (sys.stdout, sys.stderr):
        if isinstance(stream, io.TextIOWrapper):
            stream.reconfigure(errors="replace")


@contextmanager
def captured_stdout(*, show: bool) -> Iterator[None]:
    """Keep standard output for the result, whatever the libraries print.

    Native code and worker processes are covered too. Their text goes to
    standard error when ``show`` is set, and is dropped otherwise.
    """
    sys.stdout.flush()
    saved = os.dup(1)
    destination = os.dup(2) if show else os.open(os.devnull, os.O_WRONLY)
    try:
        os.dup2(destination, 1)
        with (
            open(destination, "w", encoding="utf-8", closefd=False) as stream,
            redirect_stdout(stream),
        ):
            yield
    finally:
        if sys.__stdout__ is not None:
            sys.__stdout__.flush()
        os.dup2(saved, 1)
        os.close(saved)
        os.close(destination)
