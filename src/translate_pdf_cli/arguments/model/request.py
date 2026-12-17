# Copyright (c) 2026 Jhonatan Nunez. All rights reserved.
"""What one run of the CLI is asked to do."""

from .glossary_request import GlossaryRequest
from .series_request import SeriesRequest
from .translate_request import TranslateRequest

type Request = TranslateRequest | SeriesRequest | GlossaryRequest
