# Copyright (c) 2026 Jhonatan Nunez
# SPDX-License-Identifier: AGPL-3.0-only
"""One PDF to translate."""

from dataclasses import dataclass
from pathlib import Path


@dataclass(frozen=True)
class Document:
    """Where one PDF is read from and where its results go."""

    input: Path
    output: Path
    artifacts: Path | None
