# translate-pdf-cli

CLI for [translate-pdf](https://github.com/Translafolio/translate_pdf) v1.2.4.
Run it as a separate program; do not import it.

## Requirements

- Python 3.14, [uv](https://docs.astral.sh/uv/)
- PostgreSQL with the translate-pdf schema
- An LLM endpoint (default: local Ollama)
- Linux/macOS: `libpq` headers to build `psycopg2`. macOS on Intel is not supported (no PyMuPDF build).

## Install

```bash
uv tool install --python 3.14 \
  --constraints https://raw.githubusercontent.com/Translafolio/translate_pdf_cli/v0.2.0/constraints.txt \
  git+https://github.com/Translafolio/translate_pdf_cli@v0.2.0
```

From a clone: `uv tool install --python 3.14 --constraints constraints.txt .`

## Commands

```bash
translate-pdf-cli translate [options] -- input.pdf output.pdf SOURCE TARGET
translate-pdf-cli series "One Piece" --alias ワンピース --alias 원피스
translate-pdf-cli glossary "One Piece" jpn エルバフ --translation spa=Elbaf --kind place
```

`translate-pdf-cli COMMAND --help` lists every option and language code.

| `translate` option | Effect |
| --- | --- |
| `--force` | Replace an existing output |
| `--no-cache` | Ignore stored OCR, translation and PDF results |
| `--pages 1,3,5-8` | Translate only these pages |
| `--series TITLE` | Glossary to apply; guessed from the PDF when omitted |
| `--skip-translation` | Re-place the OCR text untranslated, to check placement |
| `--artifacts DIR` | Keep the run report and output; `--keep-intermediate` adds OCR and translation artifacts |
| `--ocr-provider`, `--ocr-dpi`, `--ocr-workers` | OCR engine, resolution, concurrency |
| `--min-text-length`, `--min-drawings`, `--min-image-coverage` | When a page is OCRed instead of read natively |
| `--background-color`, `--background-opacity`, `--text-color` | Replacement box colors |
| `--font-family`, `--font-size`, `--box-padding` | Fixed lettering |
| `--no-preserve-style` | Do not match the original lettering style |
| `--translate-artwork-lettering` | Also replace sound effects and title logos |
| `--debug-overlay` | Add pages outlining OCR and text boxes |

Unset options keep the library defaults.

## Configuration

Settings come only from environment variables, set system-wide or for one run.
No `.env` file is read.

| Variable | Purpose |
| --- | --- |
| `POSTGRES_DB`, `APP_USER`, `APP_PASSWORD` | Required |
| `DB_HOST`, `DB_PORT`, `DB_SSLMODE`, `DB_SSLROOTCERT`, `DB_SSLCERT`, `DB_SSLKEY`, `DB_CONNECT_TIMEOUT`, `DB_APPLICATION_NAME` | Optional connection settings |
| `TRANSLATE_PDF_API_BASE` | Endpoint shared by every model |
| `API_KEY_LLM` | Key shared by every model |
| `TRANSLATE_PDF_FONTS_DIRECTORY` | Extra fonts, used with the bundled ones |

Each model role has its own variables, `TRANSLATE_PDF_<ROLE>_<SETTING>`:

| Role | Default model |
| --- | --- |
| `TRANSLATION` | `ollama_chat/translategemma:12b` |
| `OCR` (used by `--ocr-provider llm_ocr`) | `ollama_chat/gemma4:12b` |
| `LETTERING` | Off unless a model is set |
| `LAYOUT` | Off unless a model is set |
| `FONT_SELECTION` | Off unless a model is set |

| Setting | Meaning |
| --- | --- |
| `MODEL` | LiteLLM model ID |
| `API_BASE` | Overrides `TRANSLATE_PDF_API_BASE` |
| `API_KEY` | Overrides `API_KEY_LLM` |
| `CONTEXT_WINDOW_TOKENS`, `MAX_OUTPUT_TOKENS` | Token limits |

```powershell
$env:TRANSLATE_PDF_TRANSLATION_MODEL = "deepseek/deepseek-chat"
$env:TRANSLATE_PDF_TRANSLATION_API_KEY = "sk-..."
translate-pdf-cli translate -- in.pdf out.pdf jpn eng
```

## Output

Standard output is one JSON line; logs go to standard error. The CLI sets no
timeout or memory limit: the caller should.

```json
{"status": "completed", "pages": 2, "cache_hit": false, "document_id": 7, "run_id": 9}
{"status": "failed", "error": "Input is not a PDF"}
```

| Exit code | Meaning |
| --- | --- |
| 0 | Done |
| 1 | Failed |
| 2 | Invalid usage; argument syntax errors print to standard error only |
| 3 | Input rejected |
| 4 | Output cannot be written |
| 5 | Invalid configuration |
| 130 | Interrupted |

## Development

```bash
uv sync --group dev
uv run pytest --cov=translate_pdf_cli --cov-branch --cov-fail-under=100
uv run ruff check . && uv run ruff format --check . && uv run mypy src tests
```

After changing dependencies, regenerate `constraints.txt`:

```bash
uv export --frozen --no-hashes --no-dev --no-emit-project --no-emit-package translate-pdf --no-annotate -o constraints.txt
```

Branches follow the translate-pdf flow: work goes to `develop` through
`feature/*` or `fix/*` branches, and each merge publishes a beta pre-release.
Merging `develop` into `main` publishes the stable release.

The `VERSION_BUMP_TOKEN` secret, needed when `main` is protected, should be a
fine-grained token for this repository only, with Contents: read and write.
Workflows never store it in the checkout; only `.github/scripts/version.sh`
uses it.

## Copyright

Copyright (c) 2026 Jhonatan Nunez. All rights reserved. Proprietary and
confidential; see [COPYRIGHT](COPYRIGHT).
