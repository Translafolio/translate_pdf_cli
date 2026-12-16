# Copyright (c) 2026 Jhonatan Nunez. All rights reserved.
"""Build SDK settings from arguments and environment variables."""

import os
from importlib.resources import files
from pathlib import Path
from typing import Any

from translate_pdf.sdk.v1 import (
    LlmConfig,
    LlmOcrConfig,
    OCRConfig,
    SdkConfig,
    Text2PdfConfig,
    TranslationProviderConfig,
)

from ...arguments.model.arguments import Arguments
from ...shared.errors.model.cli_error import CliError
from ...shared.errors.model.exit_code import ExitCode
from ..model.constant import FONTS_VARIABLE, ROLE_VARIABLE_PREFIX
from ..model.model_role import ModelRole
from .model_settings import configured_model, model_settings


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
    """Return validated settings; the SDK rejects insecure public endpoints.

    Raises:
        ValueError, TypeError: When the library rejects a value. The message
            names the setting and never echoes its value.
    """
    return SdkConfig(
        ocr_provider=arguments.ocr_provider,
        ocr=OCRConfig(
            ocr_language=arguments.source,
            llm_ocr=_llm(LlmOcrConfig, ModelRole.OCR),
            **_given(
                ocr_dpi=arguments.ocr_dpi,
                max_workers=arguments.ocr_workers,
                minimum_extracted_text_length=arguments.min_text_length,
                minimum_drawing_count_for_ocr=arguments.min_drawings,
                minimum_image_coverage_for_ocr=arguments.min_image_coverage,
            ),
        ),
        text2pdf=Text2PdfConfig(
            fonts_directory=fonts_directory(),
            llm=_optional_llm(ModelRole.LETTERING),
            layout=_optional_llm(ModelRole.LAYOUT),
            font_selection=_optional_llm(ModelRole.FONT_SELECTION),
            translate_artwork_lettering=arguments.translate_artwork_lettering,
            debug_mode=arguments.debug_overlay,
            **_given(
                background_color=arguments.background_color,
                background_opacity=arguments.background_opacity,
                text_color=arguments.text_color,
                font_family=arguments.font_family,
                font_size=arguments.font_size,
                box_padding_rem=arguments.box_padding,
                preserve_style=arguments.preserve_style,
            ),
        ),
        translation=_llm(TranslationProviderConfig, ModelRole.TRANSLATION),
        source_language=arguments.source,
        target_language=arguments.target,
        no_cache=arguments.no_cache,
        skip_translation=arguments.skip_translation,
        series=arguments.series,
        pages=arguments.pages,
    )


def _given(**values: object) -> dict[str, Any]:
    """Leave out the options that were not given, so library defaults apply."""
    return {name: value for name, value in values.items() if value is not None}


def _optional_llm(role: ModelRole) -> LlmConfig | None:
    """Return a role's settings only when a model is chosen for it."""
    if configured_model(role) is None:
        return None
    return _llm(LlmConfig, role)


def _llm[T: LlmConfig](config_type: type[T], role: ModelRole) -> T:
    """Build one role's settings, naming the role when a value is rejected."""
    try:
        return config_type(**model_settings(role))
    except (TypeError, ValueError) as error:
        raise CliError(
            ExitCode.CONFIGURATION, f"{ROLE_VARIABLE_PREFIX}{role}_*: {error}"
        ) from None
