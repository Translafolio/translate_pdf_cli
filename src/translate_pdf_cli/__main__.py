# Copyright (c) 2026 Jhonatan Nunez
# SPDX-License-Identifier: AGPL-3.0-only
"""Allow ``python -m translate_pdf_cli``."""

from .main import main

if __name__ == "__main__":
    raise SystemExit(main())
