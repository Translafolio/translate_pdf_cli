# Copyright (c) 2026 Jhonatan Nunez
# SPDX-License-Identifier: AGPL-3.0-only
"""Safe defaults for the libraries."""

import os


def harden_environment() -> None:
    """Set safe library defaults. Call before LiteLLM is imported."""
    # Otherwise LiteLLM loads any .env file it finds. Settings come only from
    # the environment of the process.
    os.environ["LITELLM_MODE"] = "PRODUCTION"
    # Use the bundled price list instead of downloading one at startup.
    os.environ["LITELLM_LOCAL_MODEL_COST_MAP"] = "True"
    os.environ["LITELLM_LOG"] = "ERROR"
