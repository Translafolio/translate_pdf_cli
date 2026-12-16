# Copyright (c) 2026 Jhonatan Nunez. All rights reserved.
import argparse

import pytest
from translate_pdf.sdk.v1 import GlossaryTermKind, Language, OCRDpi

from translate_pdf_cli.arguments.utils import value_types


def test_language() -> None:
    assert value_types.language("jpn") is Language.JAPANESE
    with pytest.raises(argparse.ArgumentTypeError, match="unknown language"):
        value_types.language("klingon")


def test_ocr_dpi() -> None:
    assert value_types.ocr_dpi("medium-high") is OCRDpi.MEDIUM_HIGH
    assert value_types.ocr_dpi("LOW") is OCRDpi.LOW
    with pytest.raises(argparse.ArgumentTypeError, match="unknown DPI"):
        value_types.ocr_dpi("ultra")


def test_dpi_name() -> None:
    assert value_types.dpi_name(OCRDpi.MEDIUM_LOW) == "medium-low"


def test_term_kind() -> None:
    assert value_types.term_kind("place") is GlossaryTermKind.PLACE
    with pytest.raises(argparse.ArgumentTypeError, match="unknown kind"):
        value_types.term_kind("vehicle")


def test_positive_int() -> None:
    assert value_types.positive_int("4") == 4
    with pytest.raises(argparse.ArgumentTypeError, match="at least 1"):
        value_types.positive_int("0")
    with pytest.raises(argparse.ArgumentTypeError, match="not an integer"):
        value_types.positive_int("two")


def test_non_negative_int() -> None:
    assert value_types.non_negative_int("0") == 0
    with pytest.raises(argparse.ArgumentTypeError, match="not be negative"):
        value_types.non_negative_int("-1")


def test_page_selection() -> None:
    assert value_types.page_selection("3, 1,5-7,6") == (3, 1, 5, 6, 7)
    assert value_types.page_selection("2-2") == (2,)


@pytest.mark.parametrize(
    ("value", "message"),
    [
        ("5-3", "runs backwards"),
        ("a", "invalid page list"),
        ("1,", "invalid page list"),
        ("1--2", "invalid page list"),
        ("0", "between 1 and"),
        ("1-99999", "between 1 and"),
    ],
)
def test_page_selection_rejects(value: str, message: str) -> None:
    with pytest.raises(argparse.ArgumentTypeError, match=message):
        value_types.page_selection(value)


def test_translation() -> None:
    assert value_types.translation(" spa =Elbaf = x") == (Language.SPANISH, "Elbaf = x")
    for value in ("spa", "spa=", "spa=  "):
        with pytest.raises(argparse.ArgumentTypeError, match="LANG=TEXT"):
            value_types.translation(value)
    with pytest.raises(argparse.ArgumentTypeError, match="unknown language"):
        value_types.translation("xx=Elbaf")
