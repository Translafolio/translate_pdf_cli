# Copyright (c) 2026 Jhonatan Nunez. All rights reserved.
"""Model settings read from environment variables."""

import os
from typing import Any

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
from ..model.model_role import ModelRole


def role_variable(role: ModelRole, setting: str) -> str:
    """Return the variable name of one setting of a role."""
    return f"{ROLE_VARIABLE_PREFIX}{role}_{setting}"


def configured_model(role: ModelRole) -> str | None:
    """Return the model chosen for a role, or None to use the default or none."""
    return os.environ.get(role_variable(role, MODEL_SETTING)) or None


def model_settings(role: ModelRole) -> dict[str, Any]:
    """Return LlmConfig keyword arguments for a role; unset values are left out.

    The library validates the values and keeps its own defaults for the rest.
    """
    settings: dict[str, Any] = {}
    model = configured_model(role)
    if model is not None:
        settings["model"] = model
    api_base = _first_set(role_variable(role, API_BASE_SETTING), API_BASE_VARIABLE)
    if api_base is not None:
        settings["api_base"] = api_base
    api_key = _first_set(role_variable(role, API_KEY_SETTING), API_KEY_VARIABLE)
    if api_key is not None:
        settings["api_key"] = api_key
    for key, setting in (
        ("context_window_tokens", CONTEXT_WINDOW_SETTING),
        ("max_output_tokens", MAX_OUTPUT_SETTING),
    ):
        value = _integer(role_variable(role, setting))
        if value is not None:
            settings[key] = value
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
