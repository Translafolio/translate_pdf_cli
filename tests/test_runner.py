# Copyright (c) 2026 Jhonatan Nunez. All rights reserved.
from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path
from typing import ClassVar

import pytest
from translate_pdf.sdk.v1 import (
    DatabaseConfig,
    LlmConfig,
    SdkConfig,
    TranslationResult,
)
from translate_pdf.shared.pdf.model.pdf_validation_error import PdfValidationError

from translate_pdf_cli.shared.errors.model.cli_error import CliError
from translate_pdf_cli.shared.errors.model.exit_code import ExitCode
from translate_pdf_cli.translation.utils import runner
from translate_pdf_cli.translation.utils.runner import run_translation

from .conftest import PDF_CONTENT, translate_request


@dataclass(frozen=True)
class TranslateCall:
    """One call of FakeSdk.translate."""

    source: bytes
    config: SdkConfig
    file_name: str | None
    artifact_directory: Path | None
    write_artifacts: bool


class FakeSdk:
    """Records the calls the CLI makes, in place of the real SDK."""

    calls: ClassVar[list[TranslateCall]] = []
    # Called after recording, to raise as the real SDK would.
    reject: ClassVar[Callable[[], object] | None] = None

    def __init__(self, database: DatabaseConfig, config: SdkConfig) -> None:
        self.database = database
        self.config = config

    def translate(
        self,
        source: bytes,
        *,
        file_name: str | None = None,
        artifact_directory: Path | None = None,
        write_artifacts: bool = False,
    ) -> TranslationResult:
        FakeSdk.calls.append(
            TranslateCall(
                source, self.config, file_name, artifact_directory, write_artifacts
            )
        )
        if FakeSdk.reject is not None:
            FakeSdk.reject()
        return TranslationResult(
            content=b"%PDF-translated",
            page_count=2,
            document_id=7,
            run_id=9,
            cache_hit=False,
        )


@pytest.fixture(autouse=True)
def fake_sdk(monkeypatch: pytest.MonkeyPatch) -> None:
    FakeSdk.calls = []
    FakeSdk.reject = None
    monkeypatch.setattr(runner, "TranslationSDK", FakeSdk)


@pytest.mark.usefixtures("database_env", "source_pdf")
def test_translates_and_writes() -> None:
    details = run_translation(translate_request("--artifacts=."))
    assert details == {"pages": 2, "cache_hit": False, "document_id": 7, "run_id": 9}
    assert Path("out.pdf").read_bytes() == b"%PDF-translated"
    (call,) = FakeSdk.calls
    assert call.source == PDF_CONTENT
    assert call.file_name == "in.pdf"
    assert call.artifact_directory == Path(".")
    assert call.write_artifacts is False


@pytest.mark.usefixtures("database_env", "source_pdf")
def test_checks_output_first() -> None:
    with pytest.raises(CliError, match="must end with .pdf"):
        run_translation(translate_request(output="out.txt"))
    assert FakeSdk.calls == []


@pytest.mark.usefixtures("database_env", "source_pdf")
def test_artifacts_directory_must_exist() -> None:
    with pytest.raises(CliError, match="Artifacts directory") as raised:
        run_translation(translate_request("--artifacts=missing"))
    assert raised.value.exit_code is ExitCode.OUTPUT_ERROR


@pytest.mark.usefixtures("source_pdf")
def test_configuration_errors() -> None:
    with pytest.raises(CliError, match="POSTGRES_DB is required") as raised:
        run_translation(translate_request())
    assert raised.value.exit_code is ExitCode.CONFIGURATION


@pytest.mark.usefixtures("database_env", "source_pdf")
def test_library_rejects_pdf() -> None:
    FakeSdk.reject = _pdf_rejected
    with pytest.raises(CliError, match="Selected pages") as raised:
        run_translation(translate_request("--pages=99"))
    assert raised.value.exit_code is ExitCode.INPUT_REJECTED
    assert not Path("out.pdf").exists()


@pytest.mark.usefixtures("database_env", "source_pdf")
def test_library_rejects_translation() -> None:
    FakeSdk.reject = _library_rejects
    with pytest.raises(CliError, match="non-empty") as raised:
        run_translation(translate_request())
    assert raised.value.exit_code is ExitCode.FAILED
    assert not Path("out.pdf").exists()


@pytest.mark.usefixtures("database_env", "source_pdf")
def test_other_errors_are_not_shown() -> None:
    FakeSdk.reject = _other_package_rejects
    with pytest.raises(ValueError, match="invalid literal"):
        run_translation(translate_request())
    assert not Path("out.pdf").exists()


@pytest.mark.usefixtures("database_env", "source_pdf")
def test_rejected_option_is_named() -> None:
    with pytest.raises(CliError, match="--background-color must be") as raised:
        run_translation(translate_request("--background-color=nope"))
    assert raised.value.exit_code is ExitCode.USAGE
    assert FakeSdk.calls == []


def _pdf_rejected() -> object:
    """Raise the SDK's error for a PDF it cannot translate."""
    raise PdfValidationError("Selected pages are not in the PDF")


def _library_rejects() -> object:
    """Raise a ValueError from inside translate-pdf, as the SDK does."""
    return LlmConfig(model="")


def _other_package_rejects() -> object:
    """Raise a ValueError that translate-pdf did not raise."""
    return int("x")
