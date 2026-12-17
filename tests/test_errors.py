# Copyright (c) 2026 Jhonatan Nunez. All rights reserved.
import pytest
from translate_pdf.sdk.v1 import LlmConfig

from translate_pdf_cli.arguments.utils.option_names import with_option_name
from translate_pdf_cli.shared.errors.utils.library_error import raised_by_library


def test_with_option_name() -> None:
    assert (
        with_option_name("font_size must be positive") == "--font-size must be positive"
    )
    assert with_option_name("box_padding_rem") == "--box-padding"
    assert with_option_name("model must be set") == "model must be set"


def test_raised_by_library() -> None:
    with pytest.raises(ValueError) as library:
        LlmConfig(model="")
    assert raised_by_library(library.value)
    with pytest.raises(ValueError) as other:
        int("x")
    assert not raised_by_library(other.value)
    assert not raised_by_library(ValueError("never raised"))
