# Copyright (c) 2026 Jhonatan Nunez
# SPDX-License-Identifier: AGPL-3.0-only
"""Results of translated documents."""

from collections.abc import Sequence

from translate_pdf.sdk.v1 import TranslationResult

from ...documents.model.document import Document
from ...shared.errors.model.cli_error import CliError
from ...shared.errors.model.exit_code import ExitCode
from ...shared.report.model.report import Report
from ..model.document_outcome import DocumentOutcome


def translated(document: Document, result: TranslationResult) -> DocumentOutcome:
    """Describe a document that was written."""
    pages = f"{result.page_count} page{'' if result.page_count == 1 else 's'}"
    cached = ", cached" if result.cache_hit else ""
    return DocumentOutcome(
        document,
        {
            "status": "completed",
            "input": str(document.input),
            "output": str(document.output),
            "pages": result.page_count,
            "cache_hit": result.cache_hit,
            "document_id": result.document_id,
            "run_id": result.run_id,
        },
        f"{document.input} -> {document.output} ({pages}{cached})",
    )


def failed(document: Document, error: CliError) -> DocumentOutcome:
    """Describe a document that was not translated."""
    return DocumentOutcome(
        document,
        {"status": "failed", "input": str(document.input), "error": str(error)},
        f"{document.input}: {error}",
        error.exit_code,
    )


def documents_report(outcomes: Sequence[DocumentOutcome]) -> Report:
    """Return one report, with the exit code of the first failure."""
    failures = [item for item in outcomes if item.exit_code is not ExitCode.OK]
    return Report(
        {"documents": [item.data for item in outcomes]},
        lines=tuple(item.line for item in outcomes if item.exit_code is ExitCode.OK),
        errors=tuple(item.line for item in failures),
        exit_code=failures[0].exit_code if failures else ExitCode.OK,
    )
