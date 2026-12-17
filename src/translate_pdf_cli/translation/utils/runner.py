# Copyright (c) 2026 Jhonatan Nunez. All rights reserved.
"""Translate one document with the SDK."""

from translate_pdf.sdk.v1 import DatabaseConfig, SdkConfig, TranslationSDK
from translate_pdf.shared.pdf.model.pdf_validation_error import PdfValidationError

from ...arguments.model.translate_request import TranslateRequest
from ...arguments.utils.option_names import with_option_name
from ...documents.utils.pdf_input import read_pdf
from ...documents.utils.pdf_output import check_output, write_result
from ...shared.errors.model.cli_error import CliError
from ...shared.errors.model.exit_code import ExitCode
from ...shared.errors.utils.library_error import raised_by_library
from .settings import build_sdk_config


def run_translation(request: TranslateRequest) -> dict[str, object]:
    """Validate, translate and store the result of one command."""
    check_output(request.input, request.output, force=request.force)
    if request.artifacts is not None and not request.artifacts.is_dir():
        raise CliError(ExitCode.OUTPUT_ERROR, "Artifacts directory does not exist")
    source = read_pdf(request.input)
    config = _sdk_config(request)
    try:
        database = DatabaseConfig.from_env()
    except RuntimeError as error:
        # These messages name the missing setting and never echo its value.
        raise CliError(ExitCode.CONFIGURATION, str(error)) from None
    try:
        result = TranslationSDK(database, config).translate(
            source,
            file_name=request.input.name,
            artifact_directory=request.artifacts,
            write_artifacts=request.keep_intermediate,
        )
    except PdfValidationError as error:
        raise CliError(ExitCode.INPUT_REJECTED, str(error)) from None
    except ValueError as error:
        if not raised_by_library(error):
            raise
        raise CliError(ExitCode.FAILED, str(error)) from None
    write_result(request.output, result.content, force=request.force)
    return {
        "pages": result.page_count,
        "cache_hit": result.cache_hit,
        "document_id": result.document_id,
        "run_id": result.run_id,
    }


def _sdk_config(request: TranslateRequest) -> SdkConfig:
    """Build the settings; a value the library rejects came from an option.

    Settings from environment variables are checked as they are read, and
    raise CliError with the configuration exit code.
    """
    try:
        return build_sdk_config(request)
    except (TypeError, ValueError) as error:
        raise CliError(ExitCode.USAGE, with_option_name(str(error))) from None
