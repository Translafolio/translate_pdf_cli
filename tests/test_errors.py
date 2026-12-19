# Copyright (c) 2026 Jhonatan Nunez
# SPDX-License-Identifier: AGPL-3.0-only
from collections.abc import Callable

import pytest
from litellm.exceptions import AuthenticationError
from psycopg2 import OperationalError
from psycopg2.errors import UndefinedTable
from translate_pdf.sdk.v1 import DatabaseConfig, LlmConfig
from translate_pdf.shared.pdf.model.pdf_validation_error import PdfValidationError

from translate_pdf_cli.arguments.utils.option_names import with_option_name
from translate_pdf_cli.shared.errors.model.cli_error import CliError
from translate_pdf_cli.shared.errors.model.exit_code import ExitCode
from translate_pdf_cli.shared.errors.utils.safe_errors import (
    raised_by_library,
    safe_errors,
)

DATABASE_UNREACHABLE = (
    "Database connection failed; check DB_HOST, DB_PORT, POSTGRES_DB, "
    "APP_USER and APP_PASSWORD"
)
MODEL_REQUEST_FAILED = (
    "Model request failed: AuthenticationError; check the model name, its "
    "endpoint and its API key"
)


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


def _shown(action: Callable[[], object]) -> tuple[str, ExitCode]:
    """Return what the caller is told when the action fails."""
    with pytest.raises(CliError) as raised, safe_errors():
        action()
    return str(raised.value), raised.value.exit_code


@pytest.mark.parametrize(
    ("error", "message", "exit_code"),
    [
        (
            OperationalError('password "SECRET" rejected'),
            DATABASE_UNREACHABLE,
            ExitCode.CONFIGURATION,
        ),
        (
            UndefinedTable('relation "SECRET" does not exist'),
            "The database does not have the translate-pdf schema",
            ExitCode.CONFIGURATION,
        ),
        (
            AuthenticationError("key SECRET is invalid", "openai", "gpt"),
            MODEL_REQUEST_FAILED,
            ExitCode.FAILED,
        ),
        (RuntimeError("SECRET"), "Failed: RuntimeError", ExitCode.FAILED),
        (ValueError("SECRET"), "Failed: ValueError", ExitCode.FAILED),
        (KeyError("SECRET"), "Failed: KeyError", ExitCode.FAILED),
    ],
)
def test_safe_errors_hide_details(
    error: Exception, message: str, exit_code: ExitCode
) -> None:
    def fail() -> None:
        raise error

    assert _shown(fail) == (message, exit_code)


def test_safe_errors_show_library_messages() -> None:
    assert _shown(lambda: DatabaseConfig.from_settings({})) == (
        "POSTGRES_DB is required",
        ExitCode.FAILED,
    )


def test_safe_errors_show_why_a_pdf_is_rejected() -> None:
    def fail() -> None:
        raise PdfValidationError("Input PDF must not be empty")

    assert _shown(fail) == ("Input PDF must not be empty", ExitCode.INPUT_REJECTED)


def test_safe_errors_use_the_code_of_a_rejected_value() -> None:
    with (
        pytest.raises(CliError, match="non-empty") as raised,
        safe_errors(rejected_value=ExitCode.INPUT_REJECTED),
    ):
        LlmConfig(model="")
    assert raised.value.exit_code is ExitCode.INPUT_REJECTED


def test_safe_errors_keep_expected_failures() -> None:
    error = CliError(ExitCode.OUTPUT_ERROR, "Output exists; pass --force")
    with pytest.raises(CliError) as raised, safe_errors():
        raise error
    assert raised.value is error
