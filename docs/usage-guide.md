# translate-pdf-cli usage guide

`translate-pdf-cli` translates PDFs from the command line with the
[translate-pdf](https://github.com/Translafolio/translate_pdf) library. It
reads the text of each page (with OCR when the page is an image), translates
it with a language model, and draws the translation over the original.

- [Install](#install)
- [Quick start](#quick-start)
- [Configuration](#configuration)
- [Translating](#translating)
- [Series and glossaries](#series-and-glossaries)
- [Languages](#languages)
- [Results and exit codes](#results-and-exit-codes)
- [Calling it from a program](#calling-it-from-a-program)
- [Privacy and security](#privacy-and-security)
- [Troubleshooting](#troubleshooting)
- [License](#license)

## Install

You need:

- Python 3.14 and [uv](https://docs.astral.sh/uv/).
- A PostgreSQL database with the translate-pdf schema.
- Language models: by default, a local [Ollama](https://ollama.com/) server.
- On Linux and macOS, the `libpq` headers (`libpq-dev` on Debian/Ubuntu,
  `libpq-devel` on Fedora, `brew install libpq` on macOS).

macOS on Intel is not supported, because PyMuPDF has no build for it.

```bash
uv tool install --python 3.14 git+https://github.com/Translafolio/translate_pdf_cli@main
```

`main` holds the latest stable release. Add `--reinstall` to update, or
replace `main` with a tag to pin a version. From a clone, use
`uv tool install --python 3.14 .`, or `uv sync` and `uv run translate-pdf-cli`.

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

Every command accepts `--help`, `--json` and `-v`.

## Configuration

Credentials come only from environment variables. No `.env` file is read, and
no option accepts a password or key, because command lines are visible to
other users of the machine.

### Database

| Variable | Default | Meaning |
| --- | --- | --- |
| `POSTGRES_DB`, `APP_USER`, `APP_PASSWORD` | Required | Database name, user and password |
| `DB_HOST`, `DB_PORT` | `localhost`, `5432` | Server |
| `DB_SSLMODE` | libpq default | `require`, `verify-full`, … |
| `DB_SSLROOTCERT`, `DB_SSLCERT`, `DB_SSLKEY` | | Certificate and key files |
| `DB_CONNECT_TIMEOUT` | `10` | Seconds |
| `DB_APPLICATION_NAME` | | Name shown in `pg_stat_activity` |

### Models

A translation uses **two models**: one translates the text, and a vision model
looks at each page to place the result. Any
[LiteLLM model ID](https://docs.litellm.ai/docs/providers) works.

| Option | Role in variables | Default | Used for |
| --- | --- | --- | --- |
| `--model` | `TRANSLATION` | `ollama_chat/translategemma:12b` | Translating |
| `--vision-model` | `OCR` | `ollama_chat/gemma4:12b` | Placing text, and reading it with `--ocr-provider llm_ocr` |
| `--font-model` | `FONT_SELECTION` | The `LETTERING` model, or off | Picking fonts like the original |
| | `LAYOUT` | The `LETTERING` model, then the vision model | Placing text, when it needs its own model |
| | `LETTERING` | Off | Shared by `LAYOUT` and `FONT_SELECTION` |

Each role reads `TRANSLATE_PDF_<ROLE>_<SETTING>`, where the setting is
`MODEL`, `API_BASE`, `API_KEY`, `CONTEXT_WINDOW_TOKENS` or
`MAX_OUTPUT_TOKENS`. Two variables are shared by every role that does not set
its own: `TRANSLATE_PDF_API_BASE` and `API_KEY_LLM`. Options win over
variables, and an empty variable counts as unset.

```bash
# Ollama on another machine.
export TRANSLATE_PDF_API_BASE=http://gpu-box.lan:11434

# A hosted model for translation only.
export TRANSLATE_PDF_TRANSLATION_MODEL=deepseek/deepseek-chat
export TRANSLATE_PDF_TRANSLATION_API_KEY='sk-...'
```

Endpoints on public hosts must use HTTPS. Plain HTTP works for private
addresses, `localhost`, single-word names, and names ending in `.local`,
`.lan`, `.internal` or `.localhost`.

### Fonts

`TRANSLATE_PDF_FONTS_DIRECTORY` adds a directory of fonts to the bundled ones
(Montserrat, Noto Sans, Noto Sans JP and Roboto). Characters no font covers
are written as `?`, so add fonts before translating into languages such as
Korean, Arabic or Thai.

## Translating

```text
translate-pdf-cli translate FILE... --from LANG --to LANG [options]
```

```bash
# Choose the name of the result.
translate-pdf-cli translate chapter.pdf --from ja --to en -o english.pdf

# Translate many files into one directory.
translate-pdf-cli translate volumes/*.pdf --from ja --to es --output-dir translated

# Try a few pages with another model first.
translate-pdf-cli translate paper.pdf --from en --to es --pages 1-3 --model ollama_chat/gemma3:12b

# Check OCR and text placement without translating.
translate-pdf-cli translate chapter.pdf --from ja --to en --skip-translation --debug-overlay
```

With several files, one that fails does not stop the others. Every file is
checked before the first translation starts. Only a missing or wrong setting (exit
code 5) stops the rest, because they would fail the same way; those files are left
out of the results.

An output may not be one of the inputs, so `*.pdf` is rejected when it matches
earlier results; write them to another directory with `--output-dir`.

| Option | Effect |
| --- | --- |
| `-f`, `--from LANG` | Language of the document; required |
| `-t`, `--to LANG` | Language to translate into; required |
| `-p`, `--pages LIST` | Only these pages, such as `1,3,5-8`; the result holds only them |
| `-s`, `--series TITLE` | Series whose glossary applies; guessed when omitted |
| `--no-cache` | Ignore stored results |
| `--skip-translation` | Put the original text back |

### Output

| Option | Effect |
| --- | --- |
| `-o`, `--output FILE` | Name of the result, for a single file; its directory must exist |
| `-d`, `--output-dir DIR` | Directory for the results, created when missing |
| `--force` | Replace existing files, in one step that never leaves half a file |
| `--artifacts DIR` | Keep the run report, in `DIR/<name>` when there are several files |
| `--keep-intermediate` | Also keep OCR and translation artifacts; requires `--artifacts` |

By default `name.pdf` becomes `name.<lang>.pdf` in the same directory.

### OCR

| Option | Default | Effect |
| --- | --- | --- |
| `--ocr-provider` | `rapidocr` | `pymupdf`, `pymupdf4llm` and `rapidtess` need Tesseract data for the language; `llm_ocr` uses the vision model |
| `--ocr-dpi` | `medium` | `low` (150), `medium-low` (200), `medium` (300), `medium-high` (450), `high` (600) |
| `--ocr-workers N` | `2` | Pages read at the same time |
| `--min-text-length N` | `3` | OCR image pages with less native text than this |
| `--min-drawings N` | `100` | OCR pages with at least this many drawings |
| `--min-image-coverage 0-1` | `0.5` | OCR pages covered this much by an image |

### Rendering

| Option | Default | Effect |
| --- | --- | --- |
| `--background-color`, `--text-color` | `#000000`, `#f2f2f2` | Colors as `#RRGGBB`; quote them in the shell |
| `--background-opacity 0-1` | `0.95` | Opacity of the boxes |
| `--font-family NAME` | Chosen per text | Use only this font |
| `--font-size POINTS` | Fitted per box | Use only this size |
| `--box-padding REM` | `0.3` | Padding around the text |
| `--no-preserve-style` | | Do not match the original lettering |
| `--translate-artwork-lettering` | | Also replace sound effects and title logos |
| `--debug-overlay` | | Add pages outlining the OCR and text boxes |

Colors left at their defaults are matched to the original.

## Series and glossaries

A glossary keeps the names of a series consistent across documents.

```bash
# Other titles help recognize the series when --series is omitted.
translate-pdf-cli series add "One Piece" --alias ワンピース --alias 원피스
translate-pdf-cli series list

# Add a term, or change it by adding it again.
translate-pdf-cli glossary add "One Piece" エルバフ --from ja --to en=Elbaph --to es=Elbaf --kind place
translate-pdf-cli glossary list "One Piece" --from ja --to en
```

A glossary command accepts any title of the series, and `glossary add`
registers an unknown one. Kinds are `character`, `place`, `organization`,
`technique`, `item` and `other` (default).

## Languages

`translate-pdf-cli languages` lists every language with its code. Options
accept, in any letter case:

- The short code: `ja`, `en`, `es`, `ko`.
- A regional code: `pt-BR`, `es-MX`, `zh-TW`.
- The name: `japanese`, `portuguese-brazil`.
- The tag of the library: `jpn`, `eng`, `spa`, `ko-KR`.

A short code shared by several variants means the main one: `zh` is
Simplified Chinese, and `pt` is European Portuguese.

## Results and exit codes

Results go to standard output. Progress, warnings and errors go to standard
error, and the progress line only appears in a terminal. Warnings about inner
steps are counted; `-v` shows them all.

With `--json`, the result is one JSON line and nothing else:

```json
{"status": "completed", "documents": [{"status": "completed", "input": "a.pdf", "output": "a.en.pdf", "pages": 19, "cache_hit": false, "document_id": 7, "run_id": 9}]}
```

| Case | Fields besides `status` |
| --- | --- |
| `translate` | `documents`, in input order. A failed one has `status`, `input` and `error` |
| `series add` | `title` |
| `series list` | `series`: `title` and `aliases` of each |
| `glossary add` | `series`, `term` |
| `glossary list` | `series`, and `terms`: `term`, `translation` and `kind` of each |
| `languages` | `languages`: `code` and `name` of each |
| The whole command failed | `error` |

`document_id` and `run_id` are null when `cache_hit` is true.

| Exit code | Meaning |
| --- | --- |
| 0 | Done |
| 1 | Failed, for example in a model request |
| 2 | Invalid usage, or an option value the SDK rejects; syntax errors print no JSON |
| 3 | An input file, series or term was rejected |
| 4 | The output cannot be written, or exists without `--force` |
| 5 | A setting is missing or wrong, or the database cannot be reached |
| 130 | Interrupted by Ctrl+C or `SIGTERM` |

With several files, `status` is `failed` when any of them failed, and the exit
code is that of the first failure.

## Calling it from a program

- Use `--json`, and read the exit code first.
- Pass arguments as a list, not through a shell. Put untrusted file names
  last, after `--`, so that none is taken for an option.
- Set your own timeout and memory limit: the CLI has none.
- To cancel, send `SIGTERM`. Temporary files are removed.

```python
import json
import subprocess

result = subprocess.run(
    ["translate-pdf-cli", "translate", "--json", "--from=ja", "--to=en", "--", path],
    capture_output=True,
    text=True,
    timeout=3600,
    check=False,
)
outcome = json.loads(result.stdout) if result.stdout else None
```

From Python, the [translate-pdf SDK](https://github.com/Translafolio/translate_pdf)
can also be used directly.

## Privacy and security

- Document text goes only to the models you configure, and to your database,
  which stores extracted and translated text. `--keep-intermediate` writes it
  to disk too.
- Logs and errors never include document text: LiteLLM's loggers are
  disabled, and unexpected errors show only their type.
- Results are readable only by their owner (mode `0600` on Linux and macOS).
- Fonts are read only from the bundled set and from
  `TRANSLATE_PDF_FONTS_DIRECTORY`, never from the working directory.

## Troubleshooting

**`Database connection failed`.** Check the server, the variables above and
`DB_SSLMODE`.

**`The database does not have the translate-pdf schema`.** Create it with the
SQL files in the `database` directory of translate-pdf.

**`Model request failed`, or `LLM request failed (HTTP 404)`.** The model or its
endpoint is wrong. With Ollama, run `ollama list`, and remember that **two**
models are needed. A failure in the `render page` phase is the vision model.

**Text is missing.** Lower `--min-image-coverage`, or raise
`--min-text-length` or `--ocr-dpi`. Check a few pages with
`--skip-translation --debug-overlay`.

**The translation overflows or looks wrong.** Look at the boxes with
`--debug-overlay`, then try another `--vision-model`, `--box-padding` or
`--font-size`.

**Names change between chapters.** Add them to the glossary, pass `--series`,
and use `--no-cache --force` to translate again.

## License

Copyright (c) 2026 Jhonatan Nunez. Free software under the
[GNU Affero General Public License v3.0](../LICENSE), the same license as
translate-pdf.
