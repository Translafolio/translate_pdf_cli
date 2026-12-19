# Copyright (c) 2026 Jhonatan Nunez
# SPDX-License-Identifier: AGPL-3.0-only
"""Converters for argument values; each raises ArgumentTypeError on bad input."""

import argparse

from translate_pdf.ocr2pdf.model.ocr_dpi import OCRDpi
from translate_pdf.shared.glossary.model.glossary_term_kind import GlossaryTermKind
from translate_pdf.shared.language.model.language import Language
from translate_pdf.shared.pdf.model.constant import MAX_PDF_PAGE_COUNT

from ...shared.language.utils.language_codes import find_language


def language(value: str) -> Language:
    """Return the language with this code or name."""
    found = find_language(value)
    if found is None:
        raise argparse.ArgumentTypeError(
            f"unknown language: {value} (see 'translate-pdf-cli languages')"
        )
    return found


def ocr_dpi(value: str) -> OCRDpi:
    """Return the DPI preset named like ``medium-high``."""
    try:
        return OCRDpi[value.upper().replace("-", "_")]
    except KeyError:
        raise argparse.ArgumentTypeError(f"unknown DPI preset: {value}") from None


def dpi_name(dpi: OCRDpi) -> str:
    """Return the command-line spelling of a DPI preset."""
    return dpi.name.lower().replace("_", "-")


def term_kind(value: str) -> GlossaryTermKind:
    """Return the glossary term kind, in any letter case."""
    try:
        return GlossaryTermKind(value.upper())
    except ValueError:
        raise argparse.ArgumentTypeError(f"unknown kind: {value}") from None


def page_selection(value: str) -> tuple[int, ...]:
    """Return the pages of a list like ``1,3,5-8``, without repeats."""
    pages: dict[int, None] = {}
    for part in value.split(","):
        first, separator, last = part.strip().partition("-")
        start = _page(first, value)
        end = _page(last, value) if separator else start
        if end < start:
            raise argparse.ArgumentTypeError(f"page range runs backwards: {part}")
        pages.update(dict.fromkeys(range(start, end + 1)))
    return tuple(pages)


def translation(value: str) -> tuple[Language, str]:
    """Return the language and text of ``LANG=TEXT``."""
    code, separator, text = value.partition("=")
    if not separator or not text.strip():
        raise argparse.ArgumentTypeError(f"expected LANG=TEXT: {value}")
    return language(code), text


def _page(value: str, selection: str) -> int:
    if not value.strip().isdigit():
        raise argparse.ArgumentTypeError(f"invalid page list: {selection}")
    page = int(value)
    if not 1 <= page <= MAX_PDF_PAGE_COUNT:
        raise argparse.ArgumentTypeError(
            f"pages must be between 1 and {MAX_PDF_PAGE_COUNT}: {selection}"
        )
    return page
