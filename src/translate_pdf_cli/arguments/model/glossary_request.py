# Copyright (c) 2026 Jhonatan Nunez. All rights reserved.
"""A request to store a glossary term."""

from collections.abc import Mapping
from dataclasses import dataclass

from translate_pdf.sdk.v1 import GlossaryTermKind, Language


@dataclass(frozen=True)
class GlossaryRequest:
    """Values of the glossary command."""

    series: str
    source: Language
    term: str
    translations: Mapping[Language, str]
    kind: GlossaryTermKind
