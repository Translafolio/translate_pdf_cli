# Copyright (c) 2026 Jhonatan Nunez
# SPDX-License-Identifier: AGPL-3.0-only
import logging
from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path
from typing import ClassVar

import pytest
from psycopg2 import OperationalError
from psycopg2.errors import UndefinedTable
from translate_pdf.sdk.v1 import (
    DatabaseConfig,
    LlmConfig,
    SdkConfig,
    TranslationResult,
)
from translate_pdf.shared.pdf.model.pdf_validation_error import PdfValidationError

from translate_pdf_cli.documents.model.document import Document
from translate_pdf_cli.shared.errors.model.cli_error import CliError
from translate_pdf_cli.shared.errors.model.exit_code import ExitCode
from translate_pdf_cli.shared.report.model.report import Report
from translate_pdf_cli.translation.utils import runner
from translate_pdf_cli.translation.utils.outcomes import translated
from translate_pdf_cli.translation.utils.runner import translate_documents

from .conftest import batch_arguments, translate_arguments


@dataclass(frozen=True)
class TranslateCall:
    """One call of FakeSdk.translate."""

    source: Path
    config: SdkConfig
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
        source: Path,
        *,
        artifact_directory: Path | None = None,
        write_artifacts: bool = False,
    ) -> TranslationResult:
        FakeSdk.calls.append(
            TranslateCall(source, self.config, artifact_directory, write_artifacts)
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


def _failure(*extra: str, output: str = "out.pdf") -> tuple[str, ExitCode]:
    """Return the error and exit code of a translation that must fail."""
    report = translate_documents(translate_arguments(*extra, output=output))
    (error,) = report.errors
    return error, report.exit_code


@pytest.mark.usefixtures("database_env", "source_pdf")
def test_translates_and_writes() -> None:
    report = translate_documents(translate_arguments("--artifacts=."))
    assert report.data == {
        "documents": [
            {
                "status": "completed",
                "input": "in.pdf",
                "output": "out.pdf",
                "pages": 2,
                "cache_hit": False,
                "document_id": 7,
                "run_id": 9,
            }
        ]
    }
    assert Path("out.pdf").read_bytes() == b"%PDF-translated"
    (call,) = FakeSdk.calls
    assert call.source == Path("in.pdf")
    assert call.artifact_directory == Path(".")
    assert call.write_artifacts is False


@pytest.mark.usefixtures("database_env", "source_pdf")
def test_checks_output_first() -> None:
    error, _ = _failure(output="out.txt")
    assert "must end with .pdf" in error
    assert FakeSdk.calls == []


@pytest.mark.usefixtures("source_pdf")
def test_configuration_errors() -> None:
    with pytest.raises(CliError, match="POSTGRES_DB is required") as raised:
        translate_documents(translate_arguments())
    assert raised.value.exit_code is ExitCode.CONFIGURATION


@pytest.mark.usefixtures("database_env", "source_pdf")
def test_library_rejects_pdf() -> None:
    FakeSdk.reject = _pdf_rejected
    error, exit_code = _failure("--pages=99")
    assert error == "in.pdf: Selected pages are not in the PDF"
    assert exit_code is ExitCode.INPUT_REJECTED
    assert not Path("out.pdf").exists()


@pytest.mark.usefixtures("database_env", "source_pdf")
def test_library_rejects_translation() -> None:
    FakeSdk.reject = _library_rejects
    error, exit_code = _failure()
    assert "non-empty" in error
    assert exit_code is ExitCode.FAILED
    assert not Path("out.pdf").exists()


@pytest.mark.usefixtures("database_env", "source_pdf")
def test_other_errors_are_not_shown() -> None:
    FakeSdk.reject = _other_package_rejects
    assert _failure() == ("in.pdf: Failed: ValueError", ExitCode.FAILED)
    assert not Path("out.pdf").exists()


@pytest.mark.usefixtures("database_env", "source_pdf")
def test_rejected_option_is_named() -> None:
    with pytest.raises(CliError, match="--background-color must be") as raised:
        translate_documents(translate_arguments("--background-color=nope"))
    assert raised.value.exit_code is ExitCode.USAGE
    assert FakeSdk.calls == []


@pytest.fixture
def batch(source_pdf: Path) -> tuple[str, ...]:
    """Three PDFs that pass the input checks."""
    names = ("one.pdf", "two.pdf", "three.pdf")
    for name in names:
        Path(name).write_bytes(source_pdf.read_bytes())
    return names


def _statuses(report: Report) -> list[tuple[object, object]]:
    """Return the input and status of each reported document."""
    documents = report.data["documents"]
    assert isinstance(documents, list)
    return [(item["input"], item["status"]) for item in documents]


@pytest.mark.usefixtures("database_env")
def test_batch_continues_after_a_failure(batch: tuple[str, ...]) -> None:
    def reject_first() -> object:
        return _library_rejects() if len(FakeSdk.calls) == 1 else None

    FakeSdk.reject = reject_first
    report = translate_documents(
        batch_arguments("one.pdf", "gone.pdf", "two.pdf", "three.pdf")
    )
    assert _statuses(report) == [
        ("one.pdf", "failed"),
        ("gone.pdf", "failed"),
        ("two.pdf", "completed"),
        ("three.pdf", "completed"),
    ]
    assert report.lines == (
        "two.pdf -> two.en.pdf (2 pages)",
        "three.pdf -> three.en.pdf (2 pages)",
    )
    rejected, missing = report.errors
    assert rejected.startswith("one.pdf: ")
    assert missing == "gone.pdf: Input does not exist"
    # The code of the first failure, not of the later rejected input.
    assert report.exit_code is ExitCode.FAILED
    assert [call.source.name for call in FakeSdk.calls] == list(batch)
    assert not Path("one.en.pdf").exists()
    assert Path("three.en.pdf").read_bytes() == b"%PDF-translated"


@pytest.mark.usefixtures("database_env")
@pytest.mark.parametrize(
    ("error", "message"),
    [
        (OperationalError("password SECRET"), "Database connection failed"),
        (UndefinedTable("relation SECRET"), "does not have the translate-pdf schema"),
    ],
)
def test_batch_stops_on_a_configuration_failure(
    batch: tuple[str, ...], error: Exception, message: str
) -> None:
    def fail() -> object:
        raise error

    FakeSdk.reject = fail
    report = translate_documents(batch_arguments(*batch))
    assert [call.source.name for call in FakeSdk.calls] == ["one.pdf"]
    assert report.exit_code is ExitCode.CONFIGURATION
    (shown,) = report.errors
    assert message in shown
    assert "SECRET" not in shown


@pytest.mark.usefixtures("database_env")
def test_batch_logs_each_document(
    batch: tuple[str, ...], caplog: pytest.LogCaptureFixture
) -> None:
    with caplog.at_level(logging.INFO, logger=runner.__name__):
        translate_documents(batch_arguments(*batch, "gone.pdf"))
    # Only the files that passed the checks are counted.
    assert caplog.messages == [
        "Document started: one.pdf (1 of 3)",
        "Document started: two.pdf (2 of 3)",
        "Document started: three.pdf (3 of 3)",
    ]


@pytest.mark.usefixtures("database_env")
def test_creates_the_output_directory(batch: tuple[str, ...]) -> None:
    report = translate_documents(
        batch_arguments(*batch, "--output-dir=new/out", "--artifacts=runs")
    )
    assert report.exit_code is ExitCode.OK
    assert sorted(path.name for path in Path("new/out").iterdir()) == [
        "one.en.pdf",
        "three.en.pdf",
        "two.en.pdf",
    ]
    assert [call.artifact_directory for call in FakeSdk.calls] == [
        Path("runs/one"),
        Path("runs/two"),
        Path("runs/three"),
    ]


@pytest.mark.usefixtures("database_env", "source_pdf")
def test_output_directory_cannot_be_created() -> None:
    Path("out").write_text("a file")
    with pytest.raises(CliError, match="directory cannot be created") as raised:
        translate_documents(batch_arguments("in.pdf", "--output-dir=out"))
    assert raised.value.exit_code is ExitCode.OUTPUT_ERROR
    assert FakeSdk.calls == []


@pytest.mark.usefixtures("database_env", "source_pdf")
def test_shared_output_is_rejected_before_any_work() -> None:
    with pytest.raises(CliError, match="Several files would be written") as raised:
        translate_documents(batch_arguments("in.pdf", "in.pdf", "--output-dir=out"))
    assert raised.value.exit_code is ExitCode.USAGE
    assert FakeSdk.calls == []
    assert not Path("out").exists()


@pytest.mark.parametrize(
    ("page_count", "cache_hit", "summary"),
    [(1, False, "1 page"), (2, False, "2 pages"), (3, True, "3 pages, cached")],
)
def test_translated_summary(page_count: int, cache_hit: bool, summary: str) -> None:
    result = TranslationResult(
        content=b"",
        page_count=page_count,
        document_id=None,
        run_id=None,
        cache_hit=cache_hit,
    )
    outcome = translated(Document(Path("in.pdf"), Path("out.pdf"), None), result)
    assert outcome.line == f"in.pdf -> out.pdf ({summary})"
    assert outcome.data["cache_hit"] is cache_hit


def _pdf_rejected() -> object:
    """Raise the SDK's error for a PDF it cannot translate."""
    raise PdfValidationError("Selected pages are not in the PDF")


def _library_rejects() -> object:
    """Raise a ValueError from inside translate-pdf, as the SDK does."""
    return LlmConfig(model="")


def _other_package_rejects() -> object:
    """Raise a ValueError that translate-pdf did not raise."""
    return int("x")
