# Copyright (c) 2026 Jhonatan Nunez
# SPDX-License-Identifier: AGPL-3.0-only
"""Error settings."""

# Start of the module names of translate-pdf, unlike those of this CLI.
LIBRARY_PREFIX = "translate_pdf."

# Start of the module names of LiteLLM, whose errors come from model requests.
MODEL_CLIENT_PREFIX = "litellm"

# What translate-pdf writes before the words of a model provider, at the end of
# the message of a failed translation request.
PROVIDER_MESSAGE = " provider_message="
