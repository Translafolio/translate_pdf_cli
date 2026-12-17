# translate-pdf-cli usage guide

This guide covers everything needed to install, configure and run
`translate-pdf-cli`, the command-line front end of the
[translate-pdf](https://github.com/Translafolio/translate_pdf) library. For a
one-page summary, see the [README](../README.md).

- [1. What the CLI does](#1-what-the-cli-does)
- [2. Installation](#2-installation)
- [3. Configuration](#3-configuration)
- [4. Quick start](#4-quick-start)
- [5. The `translate` command](#5-the-translate-command)
- [6. The `series` command](#6-the-series-command)
- [7. The `glossary` command](#7-the-glossary-command)
- [8. Language codes](#8-language-codes)
- [9. Results, exit codes and errors](#9-results-exit-codes-and-errors)
- [10. Calling the CLI from another program](#10-calling-the-cli-from-another-program)
- [11. Security and privacy behavior](#11-security-and-privacy-behavior)
- [12. Troubleshooting](#12-troubleshooting)

---

## 1. What the CLI does

`translate-pdf-cli` has three commands:

| Command | Purpose |
| --- | --- |
| `translate` | Translate one PDF into a new PDF, replacing the text on its pages |
| `series` | Register a series (such as a manga title) and its alternative titles |
| `glossary` | Store a term of a series together with its translations |

A translation run goes through these steps:

1. **Checks.** The output path, the artifacts directory and the input file are
   validated before any work starts.
2. **Text extraction.** Each page's text is read natively from the PDF, or
   recognized with OCR when the page is mostly an image (scans, manga pages).
3. **Translation.** The text is sent to a language model, using the series
   glossary when one applies.
4. **Rendering.** The translated text is drawn over the original in
   replacement boxes, matching the original lettering style by default.
5. **Storage.** OCR, translation and PDF results are stored in PostgreSQL, so
   a later run on the same document can reuse them (a *cache hit*).

The CLI is meant to be **run as a separate program**, by a person or by
another application. Do not import it as a Python module.

---

## 2. Installation

### Requirements

- Python 3.14 and [uv](https://docs.astral.sh/uv/).
- A PostgreSQL database with the translate-pdf schema.
- A language model endpoint. By default the CLI uses a local
  [Ollama](https://ollama.com/) server at `http://localhost:11434`.
- On Linux and macOS, the `libpq` headers, needed to build `psycopg2`
  (for example `libpq-dev` on Debian/Ubuntu, `libpq-devel` on Fedora,
  `brew install libpq` on macOS).
- macOS on Intel is not supported, because PyMuPDF has no build for it.

### Install as a tool

```bash
uv tool install --python 3.14 git+https://github.com/Translafolio/translate_pdf_cli@main
```

`main` always holds the latest stable release, so this installs the newest
version. To update an installed copy, run the same command with `--reinstall`,
which fetches `main` again instead of reusing the cached copy:

```bash
uv tool install --reinstall --python 3.14 git+https://github.com/Translafolio/translate_pdf_cli@main
```

To pin a specific release instead, replace `main` with its tag, such as
`@v0.2.0`. Beta builds of `develop` are published as GitHub pre-releases,
such as `v0.2.1b1`, and can be pinned the same way.

From a local clone:

```bash
uv tool install --python 3.14 .
```

### Run from a clone without installing

```bash
uv sync
uv run translate-pdf-cli --help
```

`python -m translate_pdf_cli` also works inside an environment where the
package is installed.

### Check the installation

```bash
translate-pdf-cli --version
```

```text
translate-pdf-cli 0.2.1b1 (translate-pdf 1.2.5)
```

The output names both the CLI version and the translate-pdf library version.

---

## 3. Configuration

All settings come from **environment variables**. The CLI never reads a
`.env` file, and it never accepts credentials as command-line arguments
(command lines are visible to other users through tools like `ps`).

Set the variables system-wide, in your shell profile, or for a single run.

### 3.1 Database

| Variable | Required | Default | Meaning |
| --- | --- | --- | --- |
| `POSTGRES_DB` | Yes | | Database name |
| `APP_USER` | Yes | | Database user |
| `APP_PASSWORD` | Yes | | Database password |
| `DB_HOST` | No | `localhost` | Server host |
| `DB_PORT` | No | `5432` | Server port, 1–65535 |
| `DB_SSLMODE` | No | libpq default | `disable`, `require`, `verify-ca`, `verify-full`, … |
| `DB_SSLROOTCERT` | No | | CA certificate file |
| `DB_SSLCERT` | No | | Client certificate file |
| `DB_SSLKEY` | No | | Client key file |
| `DB_CONNECT_TIMEOUT` | No | `10` | Connection timeout in seconds, at least 1 |
| `DB_APPLICATION_NAME` | No | | Name shown in `pg_stat_activity` |

Every command needs the database: `translate` stores its results there, and
`series` and `glossary` write to it.

### 3.2 Language models

The library uses up to five models, one per **role**:

| Role | Used for | Default model |
| --- | --- | --- |
| `TRANSLATION` | Translating the text | `ollama_chat/translategemma:12b` |
| `OCR` | Recognizing text, only with `--ocr-provider llm_ocr` | `ollama_chat/gemma4:12b` |
| `LETTERING` | Refining replacement lettering | Off unless a model is set |
| `LAYOUT` | Refining text box layout | Off unless a model is set |
| `FONT_SELECTION` | Choosing fonts that match the original | Off unless a model is set |

Each role reads its own variables, named `TRANSLATE_PDF_<ROLE>_<SETTING>`:

| Setting | Meaning |
| --- | --- |
| `MODEL` | [LiteLLM](https://docs.litellm.ai/docs/providers) model ID, such as `ollama_chat/translategemma:12b` or `deepseek/deepseek-chat` |
| `API_BASE` | Endpoint URL for this role |
| `API_KEY` | API key for this role |
| `CONTEXT_WINDOW_TOKENS` | Input context limit, a positive integer |
| `MAX_OUTPUT_TOKENS` | Output limit, a positive integer |

Two shared variables apply to every role that does not set its own value:

| Variable | Meaning |
| --- | --- |
| `TRANSLATE_PDF_API_BASE` | Endpoint shared by every model |
| `API_KEY_LLM` | API key shared by every model |

Rules:

- A role's own `API_BASE` or `API_KEY` takes precedence over the shared one.
- An empty variable counts as unset.
- `LETTERING`, `LAYOUT` and `FONT_SELECTION` are only enabled when their
  `MODEL` variable is set.
- When no endpoint is set, `ollama/` and `ollama_chat/` models use
  `http://localhost:11434`, and `deepseek/` models use DeepSeek's public API.
- Endpoints on public hosts must use **HTTPS**. Plain HTTP is allowed only for
  private hosts: loopback and private IP addresses, `localhost`, single-word
  host names, and names ending in `.localhost`, `.local`, `.lan` or
  `.internal`. An endpoint URL cannot contain a user name or password.
- When both token limits are set, `CONTEXT_WINDOW_TOKENS` must be greater than
  `MAX_OUTPUT_TOKENS`, to leave room for the input.

### 3.3 Fonts

| Variable | Meaning |
| --- | --- |
| `TRANSLATE_PDF_FONTS_DIRECTORY` | Directory of extra fonts, used together with the fonts bundled with translate-pdf |

When unset, only the bundled fonts are used: Montserrat, Noto Sans, Noto Sans
JP and Roboto. The directory must exist.

Characters that no available font covers are written as `?`. Add fonts that
cover the target script before translating into languages such as Korean,
Arabic or Thai.

### 3.4 Example configurations

**Local Ollama and PostgreSQL (bash/zsh):**

```bash
export POSTGRES_DB=translate_pdf
export APP_USER=translate_pdf
export APP_PASSWORD='change-me'
```

Nothing else is needed: the default models run on the local Ollama server.
Pull them first with `ollama pull translategemma:12b` (and
`ollama pull gemma4:12b` if you use `--ocr-provider llm_ocr`).

**Ollama on another machine in the local network:**

```bash
export TRANSLATE_PDF_API_BASE=http://gpu-box.lan:11434
```

**A hosted model for translation only (bash/zsh):**

```bash
export TRANSLATE_PDF_TRANSLATION_MODEL=deepseek/deepseek-chat
export TRANSLATE_PDF_TRANSLATION_API_KEY='sk-...'
```

**The same in PowerShell:**

```powershell
$env:TRANSLATE_PDF_TRANSLATION_MODEL = "deepseek/deepseek-chat"
$env:TRANSLATE_PDF_TRANSLATION_API_KEY = "sk-..."
translate-pdf-cli translate -- in.pdf out.pdf jpn eng
```

**Settings for a single run (bash/zsh):**

```bash
TRANSLATE_PDF_TRANSLATION_MODEL=ollama_chat/qwen3:14b \
  translate-pdf-cli translate -- chapter.pdf chapter.en.pdf jpn eng
```

**Enabling the optional roles:**

```bash
export TRANSLATE_PDF_FONT_SELECTION_MODEL=ollama_chat/gemma4:12b
export TRANSLATE_PDF_LAYOUT_MODEL=ollama_chat/gemma4:12b
export TRANSLATE_PDF_LETTERING_MODEL=ollama_chat/gemma4:12b
```

**A managed PostgreSQL server with verified TLS:**

```bash
export DB_HOST=db.example.com
export DB_SSLMODE=verify-full
export DB_SSLROOTCERT=/etc/ssl/certs/db-ca.pem
```

---

## 4. Quick start

Translate a Japanese manga chapter into English with a series glossary:

```bash
# 1. Register the series and the titles it may appear under.
translate-pdf-cli series "One Piece" --alias ワンピース --alias 원피스

# 2. Teach it names that must always be translated the same way.
translate-pdf-cli glossary "One Piece" jpn エルバフ \
  --translation eng=Elbaph --translation spa=Elbaf --kind place

# 3. Translate.
translate-pdf-cli translate --series "One Piece" -- chapter.pdf chapter.en.pdf jpn eng
```

On success, standard output holds one JSON line:

```json
{"status": "completed", "pages": 19, "cache_hit": false, "document_id": 7, "run_id": 9}
```

---

## 5. The `translate` command

```text
translate-pdf-cli translate [options] -- INPUT OUTPUT SOURCE TARGET
```

### 5.1 Positional arguments

| Argument | Meaning |
| --- | --- |
| `INPUT` | PDF to translate |
| `OUTPUT` | Translated PDF to create |
| `SOURCE` | Language of the document, see [Language codes](#8-language-codes) |
| `TARGET` | Language to translate into, same codes as `SOURCE` |

**Put `--` before the positional arguments.** Everything after `--` is read as
a value, never as an option, so a file name that starts with `-` cannot be
mistaken for an option. Options must come before `--`.

```bash
translate-pdf-cli translate --force --pages 1-3 -- -weird-name.pdf out.pdf jpn eng
```

Input rules:

- The name must end with `.pdf` (any letter case).
- It must be a regular file (not a directory, device or pipe) that can be read.
- It must start like a PDF (`%PDF-`).
- It must not exceed 200 MiB, and the library also limits it to 1500 pages.

Output rules:

- The name must end with `.pdf`.
- Its directory must already exist; the CLI does not create directories.
- It must not be a directory.
- It must not exist yet, unless `--force` is given.
- With `--force`, it must not be the input file itself.

These checks run **before** any translation work, so a bad destination fails
in a fraction of a second rather than after a long run.

### 5.2 General options

| Option | Default | Effect |
| --- | --- | --- |
| `--force` | off | Replace an existing output file |
| `--no-cache` | off | Ignore OCR, translation and PDF results stored by earlier runs |
| `--pages LIST` | all pages | Translate only these pages |
| `--series TITLE` | guessed | Series whose glossary applies |
| `--skip-translation` | off | Place the OCR text back untranslated |
| `--artifacts DIR` | none | Keep the run report and rendered output in `DIR` |
| `--keep-intermediate` | off | Also keep OCR and translation artifacts; requires `--artifacts` |

#### `--force`

Without `--force`, the CLI refuses to touch an existing file
(`Output exists; pass --force`). With it, the new PDF is written to a
temporary file beside the target and then swapped in as a single step, so the
old file is never left half-written.

#### `--no-cache`

Results are stored in the database and reused when the same document is
translated again with the same settings. The JSON result reports whether that
happened in `cache_hit`. Use `--no-cache` after changing models, prompts or
fonts outside the CLI, or to measure a full run.

#### `--pages LIST`

A comma-separated list of 1-based page numbers and inclusive ranges:

| Value | Pages |
| --- | --- |
| `5` | 5 |
| `1,3,5` | 1, 3 and 5 |
| `5-8` | 5, 6, 7 and 8 |
| `1,3,5-8` | 1, 3, 5, 6, 7 and 8 |
| `1-3,2-4` | 1, 2, 3 and 4 (repeats are dropped) |

Pages must be between 1 and 1500, and a range cannot run backwards (`8-5` is
rejected). The output PDF contains only the selected pages.

#### `--series TITLE`

Names the series whose glossary is applied. The title or any registered alias
works. When omitted, the library tries to guess the series from the PDF. Name
it explicitly when you know it: guessing can fail on files with no title or
metadata.

#### `--skip-translation`

Runs text extraction and rendering but puts the **original** text back
instead of a translation. Use it to check where text boxes are placed, and how
well OCR reads a document, without spending time or money on a model.

#### `--artifacts DIR` and `--keep-intermediate`

`--artifacts DIR` keeps the run report and the rendered output in an existing
directory. Add `--keep-intermediate` to also keep the OCR and translation
step artifacts, which helps when investigating a bad result.

```bash
mkdir -p runs/chapter-12
translate-pdf-cli translate --artifacts runs/chapter-12 --keep-intermediate \
  -- chapter-12.pdf chapter-12.en.pdf jpn eng
```

The directory must exist before the run (`Artifacts directory does not
exist`). Intermediate artifacts can contain document text: store them
accordingly.

### 5.3 OCR options

OCR decides how text is read from pages that are images rather than text.

| Option | Library default | Effect |
| --- | --- | --- |
| `--ocr-provider NAME` | `rapidocr` | OCR engine, see below |
| `--ocr-dpi PRESET` | `medium` (300 DPI) | Resolution pages are rendered at for OCR |
| `--ocr-workers N` | `2` | Pages recognized at the same time, at least 1 |
| `--min-text-length N` | `3` | A raster page with less native text than this becomes an OCR candidate |
| `--min-drawings N` | `100` | A page with at least this many vector drawings is always OCRed |
| `--min-image-coverage FRACTION` | `0.5` | A page where one image covers at least this fraction is always OCRed |

**Providers:**

| Provider | Notes |
| --- | --- |
| `rapidocr` | Default. RapidOCR through PyMuPDF4LLM; needs no Tesseract data |
| `rapidtess` | RapidOCR with Tesseract, through PyMuPDF4LLM; needs Tesseract language data for `SOURCE` |
| `pymupdf4llm` | PyMuPDF4LLM with Tesseract; needs Tesseract language data for `SOURCE` |
| `pymupdf` | PyMuPDF; needs Tesseract language data for `SOURCE` |
| `llm_ocr` | A vision language model, configured with the `TRANSLATE_PDF_OCR_*` variables |

**DPI presets:**

| Preset | DPI |
| --- | --- |
| `low` | 150 |
| `medium-low` | 200 |
| `medium` | 300 |
| `medium-high` | 450 |
| `high` | 600 |

Higher DPI reads small or blurry text better, but uses more memory and time.

**Tuning examples:**

```bash
# Small furigana or low-quality scans: render at higher resolution.
translate-pdf-cli translate --ocr-dpi high -- scan.pdf scan.en.pdf jpn eng

# A machine with many cores: recognize more pages at once.
translate-pdf-cli translate --ocr-workers 6 -- volume.pdf volume.en.pdf ko-KR eng

# Recognize with a vision model on a local Ollama server.
translate-pdf-cli translate --ocr-provider llm_ocr -- page.pdf page.en.pdf zh-CN eng

# Force OCR on pages with smaller images, such as text-heavy illustrated books.
translate-pdf-cli translate --min-image-coverage 0.3 -- book.pdf book.es.pdf eng spa
```

### 5.4 Rendering options

Rendering draws translated text over the original. Unset options keep the
library defaults.

| Option | Library default | Effect |
| --- | --- | --- |
| `--background-color #RRGGBB` | `#000000` | Color of the replacement boxes |
| `--background-opacity 0-1` | `0.95` | Opacity of the replacement boxes |
| `--text-color #RRGGBB` | `#f2f2f2` | Color of the replacement text |
| `--font-family NAME` | chosen per text | Use only this font |
| `--font-size POINTS` | fitted per box | Use only this size |
| `--box-padding REM` | `0.3` | Padding around replacement text |
| `--no-preserve-style` | style preserved | Do not match the original lettering style |
| `--translate-artwork-lettering` | off | Also replace sound effects and title logos drawn in the artwork |
| `--debug-overlay` | off | Add pages outlining OCR and text boxes, with a color legend |

When `--background-color`, `--background-opacity` and `--text-color` are left
unset and the original style is preserved, the library picks colors that match
each text box. A font named with `--font-family` must be available among the
bundled fonts or in `TRANSLATE_PDF_FONTS_DIRECTORY`.

**Examples:**

```bash
# White speech bubbles with black text.
translate-pdf-cli translate --background-color '#ffffff' --text-color '#000000' \
  -- chapter.pdf chapter.en.pdf jpn eng

# Fixed lettering in a font of your own.
TRANSLATE_PDF_FONTS_DIRECTORY=~/fonts/comic \
  translate-pdf-cli translate --font-family "Comic Neue" --font-size 9 \
  -- chapter.pdf chapter.en.pdf jpn eng

# Inspect OCR and box placement without translating.
translate-pdf-cli translate --skip-translation --debug-overlay --pages 1-2 \
  -- chapter.pdf check.pdf jpn eng
```

Quote colors in the shell: an unquoted `#` starts a comment in bash.

A value the library rejects, such as an invalid color, fails with exit code 2
and a message that names the option, for example
`{"status": "failed", "error": "--background-color ..."}`.

### 5.5 Recipes

**Translate a whole volume, replacing an earlier output:**

```bash
translate-pdf-cli translate --force --series "One Piece" \
  -- vol-105.pdf vol-105.es.pdf jpn spa
```

**Retranslate one page after fixing a glossary term:**

```bash
translate-pdf-cli glossary "One Piece" jpn エルバフ --translation eng=Elbaph --kind place
translate-pdf-cli translate --force --no-cache --pages 14 \
  -- chapter.pdf page-14.en.pdf jpn eng
```

**Translate a batch of files (bash):**

```bash
for file in input/*.pdf; do
  translate-pdf-cli translate --series "One Piece" \
    -- "$file" "output/$(basename "${file%.pdf}").en.pdf" jpn eng \
    || echo "failed: $file" >&2
done
```

**Translate a batch of files (PowerShell):**

```powershell
Get-ChildItem input\*.pdf | ForEach-Object {
  translate-pdf-cli translate --series "One Piece" -- $_.FullName "output\$($_.BaseName).en.pdf" jpn eng
  if ($LASTEXITCODE -ne 0) { Write-Warning "failed: $($_.Name)" }
}
```

---

## 6. The `series` command

```text
translate-pdf-cli series TITLE [--alias TITLE]...
```

Registers a series, or adds alternative titles to one that is already known.

| Argument | Meaning |
| --- | --- |
| `TITLE` | Series title, such as `"One Piece"` |
| `--alias TITLE` | Alternative title used to recognize the series; repeatable |

Aliases help the library recognize the series when `--series` is omitted, and
let you refer to the series by any of its names.

```bash
translate-pdf-cli series "One Piece"
translate-pdf-cli series "One Piece" --alias ワンピース --alias 원피스 --alias "海贼王"
```

Running the command again with new aliases adds them to the existing series.
On success it prints `{"status": "completed"}`.

---

## 7. The `glossary` command

```text
translate-pdf-cli glossary SERIES SOURCE TERM --translation LANG=TEXT... [--kind KIND]
```

Stores a term of a series and its translation in one or more target
languages. Glossary terms are always translated the way you set them, which
keeps character names, places and techniques consistent across chapters.

| Argument | Meaning |
| --- | --- |
| `SERIES` | Series title or alias; an unknown series is registered |
| `SOURCE` | Language the term is written in |
| `TERM` | The term as printed, such as `エルバフ` |
| `--translation LANG=TEXT` | Translation in one target language; required, repeatable |
| `--kind KIND` | `character`, `place`, `organization`, `technique`, `item` or `other` (default), in any letter case |

Each language may appear only once per command. The text after `=` cannot be
empty, and may contain spaces when quoted.

```bash
translate-pdf-cli glossary "One Piece" jpn ルフィ \
  --translation eng=Luffy --translation spa=Luffy --kind character

translate-pdf-cli glossary "One Piece" jpn 麦わらの一味 \
  --translation eng="Straw Hat Pirates" --translation spa="Piratas del Sombrero de Paja" \
  --kind organization

translate-pdf-cli glossary "One Piece" jpn ゴムゴムの実 \
  --translation eng="Gum-Gum Fruit" --kind item
```

On success it prints `{"status": "completed"}`.

---

## 8. Language codes

The same codes apply to `SOURCE`, `TARGET` and `--translation`.
`translate-pdf-cli translate --help` prints the current list.

| Language | Code | Language | Code |
| --- | --- | --- | --- |
| Arabic | `ar-SA` | Italian | `it-IT` |
| Arabic (Egypt) | `ar-EG` | Japanese | `jpn` |
| Bengali | `bn-IN` | Kannada | `kn-IN` |
| Bulgarian | `bg-BG` | Korean | `ko-KR` |
| Catalan | `ca-ES` | Latvian | `lv-LV` |
| Chinese (Simplified) | `zh-CN` | Lithuanian | `lt-LT` |
| Chinese (Traditional) | `zh-TW` | Malayalam | `ml-IN` |
| Croatian | `hr-HR` | Marathi | `mr-IN` |
| Czech | `cs-CZ` | Norwegian | `no-NO` |
| Danish | `da-DK` | Persian | `fa-IR` |
| Dutch | `nl-NL` | Polish | `pl-PL` |
| English | `eng` | Portuguese | `pt-PT` |
| Estonian | `et-EE` | Portuguese (Brazil) | `pt-BR` |
| Filipino | `fil-PH` | Punjabi | `pa-IN` |
| Finnish | `fi-FI` | Romanian | `ro-RO` |
| French | `fr-FR` | Russian | `ru-RU` |
| French (Canada) | `fr-CA` | Serbian | `sr-RS` |
| German | `de-DE` | Slovak | `sk-SK` |
| Greek | `el-GR` | Slovenian | `sl-SI` |
| Gujarati | `gu-IN` | Spanish | `spa` |
| Hebrew | `he-IL` | Spanish (Mexico) | `es-MX` |
| Hindi | `hi-IN` | Swahili | `sw-KE` |
| Hungarian | `hu-HU` | Swahili (Tanzania) | `sw-TZ` |
| Icelandic | `is-IS` | Swedish | `sv-SE` |
| Indonesian | `id-ID` | Tamil | `ta-IN` |
| | | Telugu | `te-IN` |
| | | Thai | `th-TH` |
| | | Turkish | `tr-TR` |
| | | Ukrainian | `uk-UA` |
| | | Urdu | `ur-PK` |
| | | Vietnamese | `vi-VN` |
| | | Zulu | `zu-ZA` |

Note that English, Japanese and Spanish use three-letter codes (`eng`, `jpn`,
`spa`), while the others use region codes. Codes are case-sensitive.

---

## 9. Results, exit codes and errors

### 9.1 Output streams

- **Standard output** holds exactly one JSON line with the result, and nothing
  else. Anything the libraries print is redirected to standard error, even
  from native code.
- **Standard error** holds warnings and errors in the form
  `LEVEL logger: message`, plus argument syntax errors.

### 9.2 Result JSON

Success of `translate`:

```json
{"status": "completed", "pages": 2, "cache_hit": false, "document_id": 7, "run_id": 9}
```

| Field | Meaning |
| --- | --- |
| `pages` | Number of pages in the translated PDF |
| `cache_hit` | `true` when stored results were reused |
| `document_id` | Database ID of the document |
| `run_id` | Database ID of this run |

Success of `series` and `glossary`:

```json
{"status": "completed"}
```

Failure of any command:

```json
{"status": "failed", "error": "Input is not a PDF"}
```

### 9.3 Exit codes

| Code | Name | Meaning |
| --- | --- | --- |
| 0 | OK | Done |
| 1 | Failed | The command failed for another reason |
| 2 | Usage | Invalid arguments or option values |
| 3 | Input rejected | The input file or a series/glossary value was rejected |
| 4 | Output error | The output or artifacts location cannot be used |
| 5 | Configuration | An environment variable is missing or invalid |
| 130 | Interrupted | Stopped by Ctrl+C or `SIGTERM` |

Argument **syntax** errors (unknown option, missing argument, bad page list,
unknown language) print a usage message to standard error and exit with 2
**without** a JSON line. Option values rejected later by the library also
exit with 2, but print a JSON line.

### 9.4 Error messages

| Exit | Message | Cause |
| --- | --- | --- |
| 2 | `--keep-intermediate requires --artifacts` | `--keep-intermediate` given alone |
| 2 | `give one --translation per language` | Same language twice in `glossary` |
| 2 | `--<option> ...` | The library rejected an option value |
| 3 | `Input file must end with .pdf` | Wrong input extension |
| 3 | `Input is not a regular file` | Input is a directory, device or pipe |
| 3 | `Input cannot be read` | Missing file or no permission |
| 3 | `Input exceeds 200 MiB` | Input too large |
| 3 | `Input is not a PDF` | File does not start with `%PDF-` |
| 3 | Library message | The PDF failed validation, or a series or glossary value was rejected |
| 4 | `Output file must end with .pdf` | Wrong output extension |
| 4 | `Output directory does not exist` | Create the directory first |
| 4 | `Output path is a directory` | Name a file, not a directory |
| 4 | `Output exists; pass --force` | Add `--force` to replace it |
| 4 | `Output must differ from input` | `--force` with the input as output |
| 4 | `Artifacts directory does not exist` | Create the `--artifacts` directory first |
| 4 | `Output cannot be written` | No permission, disk full, … |
| 5 | Missing database variable | `POSTGRES_DB`, `APP_USER` or `APP_PASSWORD` unset |
| 5 | `DB_PORT must be ...`, `DB_CONNECT_TIMEOUT must be ...` | Invalid number |
| 5 | `TRANSLATE_PDF_<ROLE>_<SETTING> must be an integer` | Non-numeric token limit |
| 5 | `TRANSLATE_PDF_<ROLE>_*: ...` | Invalid model setting, such as an HTTP endpoint on a public host |
| 5 | `TRANSLATE_PDF_FONTS_DIRECTORY is not a directory` | Fonts directory missing |
| 1 | Library message | The translation failed in the library |
| 1 | `Failed: <ErrorType>` | Unexpected error; only the error type is shown |
| 130 | `Interrupted` | Ctrl+C or `SIGTERM` |

---

## 10. Calling the CLI from another program

The CLI is designed to be driven by other applications:

- Pass arguments as a **list**, never through a shell, and put `--` before
  file names and other untrusted values.
- Pass credentials through the **environment** of the child process.
- Read the **exit code** to decide what happened, and the JSON line on
  standard output for details.
- Set your own **timeout and memory limit**: the CLI sets none, and large
  documents can take a long time.
- To cancel, send `SIGTERM`: the CLI treats it like Ctrl+C, deletes its
  temporary files and exits with 130.

**Python:**

```python
import json
import os
import subprocess

result = subprocess.run(
    [
        "translate-pdf-cli",
        "translate",
        "--series",
        series_title,
        "--",
        input_path,
        output_path,
        "jpn",
        "eng",
    ],
    capture_output=True,
    text=True,
    timeout=3600,
    env={**os.environ, "APP_PASSWORD": database_password},
    check=False,
)
outcome = json.loads(result.stdout) if result.stdout else None
if result.returncode == 0:
    print("translated", outcome["pages"], "pages")
elif result.returncode == 2 and outcome is None:
    print("invalid arguments:", result.stderr)
else:
    print("failed with code", result.returncode, outcome["error"])
```

**Node.js:**

```javascript
import { execFile } from "node:child_process";

execFile(
  "translate-pdf-cli",
  ["translate", "--", inputPath, outputPath, "jpn", "eng"],
  { timeout: 3_600_000, env: { ...process.env } },
  (error, stdout, stderr) => {
    const outcome = stdout ? JSON.parse(stdout) : null;
    const code = error ? error.code : 0;
    console.log(code, outcome);
  },
);
```

**Shell, with `jq`:**

```bash
if outcome=$(translate-pdf-cli translate -- in.pdf out.pdf jpn eng); then
  echo "pages: $(jq .pages <<<"$outcome")"
else
  code=$?
  echo "exit $code: $(jq -r .error <<<"$outcome")" >&2
fi
```

---

## 11. Security and privacy behavior

- **No secrets on the command line.** Credentials are read only from
  environment variables.
- **No `.env` files.** Neither the CLI nor LiteLLM loads one; LiteLLM's price
  list is read locally instead of being downloaded at startup.
- **No document text in logs.** LiteLLM's loggers, which can include prompts,
  are disabled. Tracebacks are replaced with `(details redacted)`, and
  unexpected errors show only their type.
- **Error messages are safe to show.** Only messages written by the CLI or by
  translate-pdf, which name settings but never their values or document text,
  reach the JSON result.
- **Private output files.** New output PDFs are created readable and writable
  by their owner only (mode `0600` on POSIX). Existing files are never replaced
  without `--force`, and replacement is atomic.
- **Safe input handling.** The input is opened without following it into
  pipes or devices, size-limited while it is read, and checked for a PDF
  header.
- **Secure endpoints.** Public model endpoints must use HTTPS, and endpoint
  URLs cannot embed credentials.
- **No surprise fonts.** Fonts are loaded only from the bundled set and from
  `TRANSLATE_PDF_FONTS_DIRECTORY`, never from the working directory.
- **Clean interruption.** `SIGTERM` and Ctrl+C remove temporary files.

Keep in mind that `--artifacts` with `--keep-intermediate`, and the database
itself, store extracted and translated text.

---

## 12. Troubleshooting

**`Failed: OperationalError` or similar right after starting.**
The database cannot be reached. Check `DB_HOST`, `DB_PORT`, credentials and
TLS settings, and that the translate-pdf schema exists. Raise
`DB_CONNECT_TIMEOUT` for slow networks.

**Exit code 5 with `TRANSLATE_PDF_TRANSLATION_*: api_base must use HTTPS ...`.**
The endpoint is on a public host over plain HTTP, or contains credentials. Use
`https://`, or a private host name ending in `.lan`, `.local` or `.internal`.

**The run fails while contacting the model.**
Check that the endpoint is up (`curl http://localhost:11434/api/tags` for
Ollama), that the model has been pulled, and that the API key is set for the
role that uses it.

**`pymupdf`, `pymupdf4llm` or `rapidtess` fails on a language.**
These providers need Tesseract language data for `SOURCE`. Install it, or use
the default `rapidocr` provider, which does not need it.

**Text is missing on some pages.**
The page may not have been OCRed. Lower `--min-image-coverage`, raise
`--min-text-length`, or raise `--ocr-dpi`. Check with
`--skip-translation --debug-overlay` on a few pages.

**Translated text overflows or looks wrong.**
Try `--debug-overlay` to see the boxes, adjust `--box-padding` or
`--font-size`, or enable the `LAYOUT` and `FONT_SELECTION` models.

**Names are translated inconsistently.**
Register the series and its glossary terms, and pass `--series` explicitly.
Use `--no-cache` to retranslate pages already stored.

**A second run finishes instantly with `"cache_hit": true`.**
Stored results were reused. Pass `--no-cache` to translate again.

**Need help on a command.**
`translate-pdf-cli COMMAND --help` lists every option and language code.
