# Copyright (c) 2026 Jhonatan Nunez
# SPDX-License-Identifier: AGPL-3.0-only
"""Process settings."""

# LiteLLM loggers can include prompts, which contain document text.
SILENCED_LOGGERS = ("LiteLLM", "LiteLLM Proxy", "LiteLLM Router")

# Loggers whose INFO messages describe the steps of a translation.
STEP_LOGGERS = ("translate_pdf", "translate_pdf_cli")

# Start of the log messages that mark a step, with the status to show for it.
# An unknown message only leaves the previous status in place.
DOCUMENT_STARTED = "Document started: "
STATUS_BY_MESSAGE = {
    "PDF text extraction started": "reading pages",
    "PDF page extracted": "reading pages",
    "Translation started": "translating pages",
    "Translation page reused": "translating pages",
    "Translation page completed": "translating pages",
    "Translation completed": "rendering",
}
PROGRESS_PATTERN = r"progress: (\d+/\d+)"
