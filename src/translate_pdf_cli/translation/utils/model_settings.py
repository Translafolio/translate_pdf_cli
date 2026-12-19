# Copyright (c) 2026 Jhonatan Nunez
# SPDX-License-Identifier: AGPL-3.0-only
"""Model settings read from environment variables."""

import os

from ...shared.errors.model.cli_error import CliError
from ...shared.errors.model.exit_code import ExitCode
from ..model.constant import (
    API_BASE_SETTING,
    API_BASE_VARIABLE,
    API_KEY_SETTING,
    API_KEY_VARIABLE,
    CONTEXT_WINDOW_SETTING,
    MAX_OUTPUT_SETTING,
    MODEL_SETTING,
    ROLE_VARIABLE_PREFIX,
)
from ..model.llm_settings import LlmSettings
from ..model.model_role import ModelRole


def role_variable(role: ModelRole, setting: str) -> str:
    """Return the variable name of one setting of a role."""
    return f"{ROLE_VARIABLE_PREFIX}{role}_{setting}"


def model_settings(role: ModelRole, model: str | None = None) -> LlmSettings:
    """Return LlmConfig keyword arguments for a role; unset values are left out.

    ``model`` is the one given on the command line, which wins over the
    variable. The library validates the values and keeps its own defaults.
    """
    settings = LlmSettings()
    chosen_model = model or _first_set(role_variable(role, MODEL_SETTING))
    if chosen_model is not None:
        settings["model"] = chosen_model
    api_base = _first_set(role_variable(role, API_BASE_SETTING), API_BASE_VARIABLE)
    if api_base is not None:
        settings["api_base"] = api_base
    api_key = _first_set(role_variable(role, API_KEY_SETTING), API_KEY_VARIABLE)
    if api_key is not None:
        settings["api_key"] = api_key
    context_window = _integer(role_variable(role, CONTEXT_WINDOW_SETTING))
    if context_window is not None:
        settings["context_window_tokens"] = context_window
    max_output = _integer(role_variable(role, MAX_OUTPUT_SETTING))
    if max_output is not None:
        settings["max_output_tokens"] = max_output
    return settings


def _first_set(*names: str) -> str | None:
    for name in names:
        value = os.environ.get(name)
        if value:
            return value
    return None


def _integer(name: str) -> int | None:
    value = os.environ.get(name)
    if not value:
        return None
    try:
        return int(value)
    except ValueError:
        raise CliError(ExitCode.CONFIGURATION, f"{name} must be an integer") from None
