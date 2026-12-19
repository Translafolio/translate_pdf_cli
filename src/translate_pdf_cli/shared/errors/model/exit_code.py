# Copyright (c) 2026 Jhonatan Nunez
# SPDX-License-Identifier: AGPL-3.0-only
"""Exit codes of the command."""

from enum import IntEnum


class ExitCode(IntEnum):
    """Stable exit codes that a calling program can rely on."""

    OK = 0
    FAILED = 1
    USAGE = 2
    INPUT_REJECTED = 3
    OUTPUT_ERROR = 4
    CONFIGURATION = 5
    INTERRUPTED = 130
