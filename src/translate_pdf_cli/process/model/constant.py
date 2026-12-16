# Copyright (c) 2026 Jhonatan Nunez. All rights reserved.
"""Process settings."""

from pathlib import Path

# LiteLLM loggers can include prompts, which contain document text.
SILENCED_LOGGERS = ("LiteLLM", "LiteLLM Proxy", "LiteLLM Router")

# Read from the working directory unless --env-file or --no-env-file is given.
DEFAULT_ENV_FILE = Path(".env")
