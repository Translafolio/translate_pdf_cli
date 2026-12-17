# Copyright (c) 2026 Jhonatan Nunez. All rights reserved.
"""Process settings."""

# LiteLLM loggers can include prompts, which contain document text.
SILENCED_LOGGERS = ("LiteLLM", "LiteLLM Proxy", "LiteLLM Router")
