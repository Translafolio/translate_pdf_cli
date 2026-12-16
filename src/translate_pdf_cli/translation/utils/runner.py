# Copyright (c) 2026 Jhonatan Nunez. All rights reserved.
"""Translate one document with the SDK."""

from translate_pdf.sdk.v1 import DatabaseConfig, TranslationSDK
from translate_pdf.shared.pdf.model.pdf_validation_error import PdfValidationError

from ...arguments.model.arguments import Arguments
from ...documents.utils.pdf_input import read_pdf
from ...documents.utils.pdf_output import check_output, write_result
from ...shared.errors.model.cli_error import CliError
from ...shared.errors.model.exit_code import ExitCode
from .settings import build_sdk_config


def run_translation(arguments: Arguments) -> dict[str, object]:
    """Validate, translate and store the result of one command."""
    check_output(arguments.input, arguments.output, force=arguments.force)
    if arguments.artifacts is not None and not arguments.artifacts.is_dir():
        raise CliError(ExitCode.OUTPUT_ERROR, "Artifacts directory does not exist")
    source = read_pdf(arguments.input)
    try:
        config = build_sdk_config(arguments)
        database = DatabaseConfig.from_env()
    except (RuntimeError, TypeError, ValueError) as error:
        # These messages name the bad setting and never echo its value.
        raise CliError(ExitCode.CONFIGURATION, str(error)) from None
    try:
        result = TranslationSDK(database, config).translate(
            source,
            file_name=arguments.input.name,
            artifact_directory=arguments.artifacts,
            write_artifacts=arguments.keep_intermediate,
        )
    except PdfValidationError as error:
        raise CliError(ExitCode.INPUT_REJECTED, str(error)) from None
    write_result(arguments.output, result.content, force=arguments.force)
    return {
        "pages": result.page_count,
        "cache_hit": result.cache_hit,
        "document_id": result.document_id,
        "run_id": result.run_id,
    }
