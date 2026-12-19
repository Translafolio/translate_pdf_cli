# Copyright (c) 2026 Jhonatan Nunez
# SPDX-License-Identifier: AGPL-3.0-only
"""Translate documents with the SDK."""

import logging
from pathlib import Path

from translate_pdf.sdk.v1 import TranslationSDK

from ...arguments.model.arguments import Arguments
from ...documents.model.document import Document
from ...documents.utils.document_check import check_document
from ...documents.utils.document_plan import plan_documents
from ...documents.utils.pdf_output import write_result
from ...shared.database.utils.database_settings import database_config
from ...shared.errors.model.cli_error import CliError
from ...shared.errors.model.exit_code import ExitCode
from ...shared.errors.utils.safe_errors import safe_errors
from ...shared.report.model.report import Report
from ..model.document_outcome import DocumentOutcome
from .outcomes import documents_report, failed, translated
from .settings import build_sdk_config

logger = logging.getLogger(__name__)


def translate_documents(arguments: Arguments) -> Report:
    """Translate every file; one that fails does not stop the others."""
    documents = plan_documents(arguments)
    if arguments.output_dir is not None:
        _create_directory(arguments.output_dir)
    outcomes: dict[Document, DocumentOutcome] = {}
    for document in documents:
        try:
            check_document(document, force=arguments.force)
        except CliError as error:
            outcomes[document] = failed(document, error)
    ready = [document for document in documents if document not in outcomes]
    if ready:
        sdk = TranslationSDK(database_config(), build_sdk_config(arguments))
        for number, document in enumerate(ready, start=1):
            logger.info(
                "Document started: %s (%s of %s)",
                document.input.name,
                number,
                len(ready),
            )
            outcome = _translate(sdk, document, arguments)
            outcomes[document] = outcome
            if outcome.exit_code is ExitCode.CONFIGURATION:
                # The remaining documents would fail in the same way.
                break
    return documents_report(
        [outcomes[document] for document in documents if document in outcomes]
    )


def _create_directory(path: Path) -> None:
    try:
        path.mkdir(parents=True, exist_ok=True)
    except OSError:
        raise CliError(
            ExitCode.OUTPUT_ERROR, "Output directory cannot be created"
        ) from None


def _translate(
    sdk: TranslationSDK, document: Document, arguments: Arguments
) -> DocumentOutcome:
    try:
        with safe_errors():
            result = sdk.translate(
                document.input,
                artifact_directory=document.artifacts,
                write_artifacts=arguments.keep_intermediate,
            )
            write_result(document.output, result.content, force=arguments.force)
    except CliError as error:
        return failed(document, error)
    return translated(document, result)
