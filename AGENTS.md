# Project Instructions

## General files

- Never modify the README unless asked
- Never suppress or bypass SonarQube, linting, formatting, or type-checking rules (`NOSONAR`, `noqa`, `type: ignore`, `pylint: disable`, etc.).
- Never modify quality configurations, exclusions, or rule severity to circumvent violations.
- Fix the root cause instead of masking errors or weakening type safety.

## Python

- Use Python 3.14 and the `src/` layout.
- Keep `translate_pdf_cli.main:main` as the application entry point.
- Keep feature specific constants and model classes under `src/translate_pdf_cli/<feature>/model/`.
- Keep code shared across features under `src/translate_pdf_cli/shared/<feature>/`.
- Organize each shared feature with its own `model/` and `utils/` directories.
- Keep shared constants and model classes under
  `src/translate_pdf_cli/shared/<feature>/model/`.
- Keep each class in its own file unless the classes are tightly related. For example,
  `ProductType` may live alongside `Product`, but unrelated classes must have separate files.
- Keep `constant.py` limited to module-level constant values.
- Keep utilities by feature under `src/translate_pdf_cli/<feature>/utils/`.
- Keep shared utilities under `src/translate_pdf_cli/shared/<feature>/utils/`.
- Each utility feature must have its own module under `utils/`.
- Never use `Any`. Use concrete types, `TypedDict`, `Protocol`, or another explicit type.
- Never use "# type: ignore[import-not-found]"
- Preserve the existing behavior and user changes unless the task explicitly requires a change.

## Logging

- Use the standard library `logging` API through the shared logging configuration.
- Put values that must be visible in the console directly in the message using lazy `%s`
  placeholders; do not rely on `extra` for human-readable log details.
- Never log extracted document text or other sensitive document contents.

## Tests

- Tests should only be created when asked, never write a test for a new file or existing file unless we specified that
  we wanted to create a test
- Tests should mimic the original code scaffolding
- To verify test coverage use `uv run pytest --cov=translate_pdf_cli --cov-branch --cov-fail-under=100`
- Test should reach 100% coverage

## Required Checks

Run these commands at the end of every coding task, after all edits are complete:

```bash
mypy src
ruff check .
```

Fix all reported errors before considering the task complete. If either command is unavailable,
report that clearly instead of skipping the check silently.
