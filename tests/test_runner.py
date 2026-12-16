# Copyright (c) 2026 Jhonatan Nunez. All rights reserved.
from pathlib import Path
from typing import Any, ClassVar

import pytest
from translate_pdf.sdk.v1 import DatabaseConfig, SdkConfig, TranslationResult
from translate_pdf.shared.pdf.model.pdf_validation_error import PdfValidationError

from translate_pdf_cli.shared.errors.model.cli_error import CliError
from translate_pdf_cli.shared.errors.model.exit_code import ExitCode
from translate_pdf_cli.translation.utils import runner
from translate_pdf_cli.translation.utils.runner import run_translation

from .conftest import PDF_CONTENT, translate_arguments


class FakeSdk:
    """Records the calls the CLI makes, in place of the real SDK."""

    calls: ClassVar[list[dict[str, Any]]] = []
    error: ClassVar[Exception | None] = None

    def __init__(self, database: DatabaseConfig, config: SdkConfig) -> None:
        self.database = database
        self.config = config

    def translate(self, source: bytes, **options: Any) -> TranslationResult:
        FakeSdk.calls.append({"source": source, "config": self.config, **options})
        if FakeSdk.error is not None:
            raise FakeSdk.error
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
    FakeSdk.error = None
    monkeypatch.setattr(runner, "TranslationSDK", FakeSdk)


@pytest.mark.usefixtures("database_env", "source_pdf")
def test_translates_and_writes() -> None:
    details = run_translation(translate_arguments("--artifacts=."))
    assert details == {"pages": 2, "cache_hit": False, "document_id": 7, "run_id": 9}
    assert Path("out.pdf").read_bytes() == b"%PDF-translated"
    (call,) = FakeSdk.calls
    assert call["source"] == PDF_CONTENT
    assert call["file_name"] == "in.pdf"
    assert call["artifact_directory"] == Path(".")
    assert call["write_artifacts"] is False


@pytest.mark.usefixtures("database_env", "source_pdf")
def test_checks_output_first() -> None:
    with pytest.raises(CliError, match="must end with .pdf"):
        run_translation(translate_arguments(output="out.txt"))
    assert FakeSdk.calls == []


@pytest.mark.usefixtures("database_env", "source_pdf")
def test_artifacts_directory_must_exist() -> None:
    with pytest.raises(CliError, match="Artifacts directory") as raised:
        run_translation(translate_arguments("--artifacts=missing"))
    assert raised.value.exit_code is ExitCode.OUTPUT_ERROR


@pytest.mark.usefixtures("source_pdf")
def test_configuration_errors() -> None:
    with pytest.raises(CliError, match="POSTGRES_DB is required") as raised:
        run_translation(translate_arguments())
    assert raised.value.exit_code is ExitCode.CONFIGURATION


@pytest.mark.usefixtures("database_env", "source_pdf")
def test_library_rejects_pdf() -> None:
    FakeSdk.error = PdfValidationError("Selected pages are not in the PDF")
    with pytest.raises(CliError, match="Selected pages") as raised:
        run_translation(translate_arguments("--pages=99"))
    assert raised.value.exit_code is ExitCode.INPUT_REJECTED
    assert not Path("out.pdf").exists()
