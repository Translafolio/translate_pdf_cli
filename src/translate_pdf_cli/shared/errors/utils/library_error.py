# Copyright (c) 2026 Jhonatan Nunez. All rights reserved.
"""Which errors have messages that are safe to show."""

LIBRARY_PREFIX = "translate_pdf."


def raised_by_library(error: BaseException) -> bool:
    """Whether translate-pdf itself raised the error.

    Its messages name settings and identifiers but never document text or
    secrets. Errors from other packages, which may echo either, are not shown.
    """
    traceback = error.__traceback__
    if traceback is None:
        return False
    while traceback.tb_next is not None:
        traceback = traceback.tb_next
    module = traceback.tb_frame.f_globals.get("__name__")
    return isinstance(module, str) and module.startswith(LIBRARY_PREFIX)
