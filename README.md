# translate-pdf-cli

Command-line tool that translates PDFs with the
[translate-pdf](https://github.com/Translafolio/translate_pdf) SDK. It
reads the text of each page (with OCR when the page is an image), translates it
with a language model, and draws the translation over the original page. Series
glossaries keep names consistent between documents.

The SDK supports manga. Other documents translate too, but the layout is rough.

## Requirements

- Python 3.14 and [uv](https://docs.astral.sh/uv/)
- PostgreSQL with the translate-pdf schema (the SQL files are in the `database`
  directory of translate-pdf)
- Two models, reachable through [LiteLLM](https://docs.litellm.ai/docs/providers):
  a text model that translates, and a vision model that looks at each page to
  place the result. Both are needed even with the default `rapidocr` engine. By
  default, both run on a local [Ollama](https://ollama.com/) server.
- Linux and macOS: `libpq` headers to build `psycopg2`. macOS on Intel is not
  supported (no PyMuPDF build).

## Install

The package is not published to PyPI. Install it from the repository:

```bash
uv tool install --python 3.14 git+https://github.com/Translafolio/translate_pdf_cli@main
```

`main` holds the latest stable release. Add `--reinstall` to update. From a
clone, use `uv tool install --python 3.14 .`.

## Quick start

```bash
# Connect to the database.
export POSTGRES_DB=translate_pdf APP_USER=translate_pdf APP_PASSWORD='change-me'

# Get the default models: one translates, the other looks at the pages.
ollama pull translategemma:12b
ollama pull gemma4:12b

# Writes chapter.en.pdf beside chapter.pdf.
translate-pdf-cli translate chapter.pdf --from ja --to en
```

## Commands

| Command | Purpose |
| --- | --- |
| `translate FILE... --from LANG --to LANG` | Translate one or more PDFs |
| `series add TITLE [--alias TITLE]` | Add a series, or aliases to a known one |
| `series list` | List the known series |
| `glossary add SERIES TERM --from LANG --to LANG=TEXT` | Add a term, or change its translations |
| `glossary list SERIES --from LANG --to LANG` | List the terms of a series |
| `languages` | List the language codes |

Every command accepts `--help`, `--json` (one JSON line on standard output) and
`-v`. Languages can be codes or names: `ja`, `japanese`, `jpn`, `pt-BR`.

```bash
# Choose the name of the result, or a directory for many.
translate-pdf-cli translate chapter.pdf --from ja --to en -o english.pdf
translate-pdf-cli translate volumes/*.pdf --from ja --to es --output-dir translated

# Keep names consistent.
translate-pdf-cli series add "One Piece" --alias ワンピース
translate-pdf-cli glossary add "One Piece" エルバフ --from ja --to en=Elbaph --kind place
```

By default the result is `name.<lang>.pdf` beside the input. An existing output
is replaced only with `--force`. Use `translate-pdf-cli translate --help` for
the OCR and rendering options.

## Configuration

Settings come only from environment variables; no `.env` file is read, and no
option takes a password or key.

| Variable | Purpose |
| --- | --- |
| `POSTGRES_DB`, `APP_USER`, `APP_PASSWORD` | Database name, user and password (required) |
| `DB_HOST`, `DB_PORT` | Database server (`localhost`, `5432`) |
| `TRANSLATE_PDF_API_BASE` | Model endpoint shared by every model |
| `API_KEY_LLM` | API key shared by every model |
| `TRANSLATE_PDF_<ROLE>_MODEL` | Model per role: `TRANSLATION`, `OCR` (the vision model), `LETTERING`, `LAYOUT`, `FONT_SELECTION` |
| `TRANSLATE_PDF_FONTS_DIRECTORY` | Extra fonts, used with the bundled ones |

The `--model`, `--vision-model` and `--font-model` options override the model
variables. The [usage guide](docs/usage-guide.md) lists the rest of the
database and model settings.

## Usage guide

See the [usage guide](docs/usage-guide.md) for every option, glossaries,
language names, JSON output, exit codes, calling the CLI from a program,
privacy and troubleshooting.

## Development

```bash
uv sync --locked --group dev
uv run --locked pytest --cov=translate_pdf_cli --cov-branch --cov-fail-under=100
uv run --locked ruff check .
uv run --locked ruff format --check .
uv run --locked mypy src tests
```

Branches follow the translate-pdf flow: work goes to `develop` through
`feature/*` or `fix/*` branches, and each merge publishes a beta pre-release.
Merging `develop` into `main` publishes the stable release.

The `VERSION_BUMP_TOKEN` secret, needed when `main` is protected, should be a
fine-grained token for this repository only, with Contents: read and write.
Workflows never store it in the checkout; only `.github/scripts/version.sh`
uses it.

## License

Copyright (c) 2026 Jhonatan Nunez. Free software under the
[GNU Affero General Public License v3.0 only](LICENSE), the same license as
translate-pdf.
