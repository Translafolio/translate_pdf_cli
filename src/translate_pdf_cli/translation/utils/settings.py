# Copyright (c) 2026 Jhonatan Nunez
# SPDX-License-Identifier: AGPL-3.0-only
"""Build SDK settings from the command line and environment variables."""

import os
from importlib.resources import files
from pathlib import Path

from translate_pdf.sdk.v1 import (
    LlmConfig,
    LlmOcrConfig,
    OCRConfig,
    SdkConfig,
    Text2PdfConfig,
    TranslationProviderConfig,
)

from ...arguments.model.arguments import Arguments
from ...arguments.utils.option_names import with_option_name
from ...shared.errors.model.cli_error import CliError
from ...shared.errors.model.exit_code import ExitCode
from ..model.constant import FONTS_VARIABLE, ROLE_VARIABLE_PREFIX
from ..model.llm_settings import LlmSettings
from ..model.model_role import ModelRole
from .model_settings import model_settings


def fonts_directory() -> Path:
    """Return the extra font directory, or the one inside the library.

    It is always set explicitly: the SDK's default is a ``fonts`` folder in the
    working directory, whose files would be parsed without anyone asking.
    """
    configured = os.environ.get(FONTS_VARIABLE)
    if not configured:
        return Path(str(files("translate_pdf") / "fonts"))
    directory = Path(configured).resolve()
    if not directory.is_dir():
        raise CliError(ExitCode.CONFIGURATION, f"{FONTS_VARIABLE} is not a directory")
    return directory


def build_sdk_config(arguments: Arguments) -> SdkConfig:
    """Return validated settings; a value the library rejects came from an option.

    Settings from environment variables are checked as they are read, and
    raise CliError with the configuration exit code.
    """
    try:
        return SdkConfig(
            ocr_provider=arguments.ocr_provider,
            ocr=_ocr_config(arguments),
            text2pdf=_text2pdf_config(arguments),
            translation=_llm(
                TranslationProviderConfig,
                ModelRole.TRANSLATION,
                model_settings(ModelRole.TRANSLATION, arguments.model),
            ),
            source_language=arguments.source,
            target_language=arguments.target,
            no_cache=arguments.no_cache,
            skip_translation=arguments.skip_translation,
            series=arguments.series,
            pages=arguments.pages,
        )
    except (TypeError, ValueError) as error:
        raise CliError(ExitCode.USAGE, with_option_name(str(error))) from None


def _ocr_config(arguments: Arguments) -> OCRConfig:
    return OCRConfig(
        ocr_language=arguments.source,
        ocr_dpi=arguments.ocr_dpi,
        max_workers=arguments.ocr_workers,
        llm_ocr=_llm(
            LlmOcrConfig,
            ModelRole.OCR,
            model_settings(ModelRole.OCR, arguments.vision_model),
        ),
        minimum_extracted_text_length=arguments.min_text_length,
        minimum_drawing_count_for_ocr=arguments.min_drawings,
        minimum_image_coverage_for_ocr=arguments.min_image_coverage,
    )


def _text2pdf_config(arguments: Arguments) -> Text2PdfConfig:
    return Text2PdfConfig(
        background_color=arguments.background_color,
        background_opacity=arguments.background_opacity,
        text_color=arguments.text_color,
        font_family=arguments.font_family,
        font_size=arguments.font_size,
        box_padding_rem=arguments.box_padding,
        fonts_directory=fonts_directory(),
        font_selection=_optional_llm(ModelRole.FONT_SELECTION, arguments.font_model),
        layout=_optional_llm(ModelRole.LAYOUT),
        llm=_optional_llm(ModelRole.LETTERING),
        preserve_style=arguments.preserve_style,
        translate_artwork_lettering=arguments.translate_artwork_lettering,
        debug_mode=arguments.debug_overlay,
    )


def _optional_llm(role: ModelRole, model: str | None = None) -> LlmConfig | None:
    """Return a role's settings only when a model is chosen for it."""
    settings = model_settings(role, model)
    return _llm(LlmConfig, role, settings) if "model" in settings else None


def _llm[T: LlmConfig](
    config_type: type[T], role: ModelRole, settings: LlmSettings
) -> T:
    """Build one role's settings, naming the role when a value is rejected."""
    try:
        return config_type(**settings)
    except (TypeError, ValueError) as error:
        raise CliError(
            ExitCode.CONFIGURATION, f"{ROLE_VARIABLE_PREFIX}{role}_*: {error}"
        ) from None
