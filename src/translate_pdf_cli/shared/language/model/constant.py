# Copyright (c) 2026 Jhonatan Nunez
# SPDX-License-Identifier: AGPL-3.0-only
"""Language settings."""

from translate_pdf.shared.language.model.language import Language

# ISO 639-1 codes of the languages whose tag does not start with one.
TWO_LETTER_CODES = {
    "en": Language.ENGLISH,
    "es": Language.SPANISH,
    "ja": Language.JAPANESE,
}
