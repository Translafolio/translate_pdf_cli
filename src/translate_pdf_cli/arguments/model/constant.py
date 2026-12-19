# Copyright (c) 2026 Jhonatan Nunez
# SPDX-License-Identifier: AGPL-3.0-only
"""Argument settings."""

PROGRAM = "translate-pdf-cli"
EXAMPLES = """examples:
  translate-pdf-cli translate chapter.pdf --from ja --to en
  translate-pdf-cli translate *.pdf --from ja --to es --output-dir translated
  translate-pdf-cli glossary add "One Piece" エルバフ --from ja --to en=Elbaph"""
ENVIRONMENT_HELP = (
    "The database is set with the POSTGRES_DB, APP_USER and APP_PASSWORD "
    "environment variables, and the model key with API_KEY_LLM."
)

# Library setting names whose values come from these options, used to name the
# option when the library rejects a value.
OPTION_FLAGS = {
    "background_color": "--background-color",
    "background_opacity": "--background-opacity",
    "text_color": "--text-color",
    "font_family": "--font-family",
    "font_size": "--font-size",
    "box_padding_rem": "--box-padding",
    "max_workers": "--ocr-workers",
    "minimum_extracted_text_length": "--min-text-length",
    "minimum_drawing_count_for_ocr": "--min-drawings",
    "minimum_image_coverage_for_ocr": "--min-image-coverage",
    "series": "--series",
    "pages": "--pages",
}
