# Copyright (c) 2026 Jhonatan Nunez
# SPDX-License-Identifier: AGPL-3.0-only
"""What happened to one document."""

from collections.abc import Mapping
from dataclasses import dataclass

from ...documents.model.document import Document
from ...shared.errors.model.exit_code import ExitCode


@dataclass(frozen=True)
class DocumentOutcome:
    """The JSON fields and the readable line of one document."""

    document: Document
    data: Mapping[str, object]
    line: str
    exit_code: ExitCode = ExitCode.OK
