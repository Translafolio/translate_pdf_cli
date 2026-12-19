# Copyright (c) 2026 Jhonatan Nunez
# SPDX-License-Identifier: AGPL-3.0-only
"""The result of a command."""

from collections.abc import Mapping
from dataclasses import dataclass

from ...errors.model.exit_code import ExitCode


@dataclass(frozen=True)
class Report:
    """What a command tells its caller, as JSON fields and as readable text."""

    data: Mapping[str, object]
    lines: tuple[str, ...] = ()
    errors: tuple[str, ...] = ()
    exit_code: ExitCode = ExitCode.OK
