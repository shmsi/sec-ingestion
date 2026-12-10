# SEC 10-K downloader

Command-line tool that downloads the latest 10-K (annual report) of one or more companies from SEC's EDGAR API and saves it as HTML or PDF.

## Setup

You need [uv](https://docs.astral.sh/uv/getting-started/installation/). It installs Python 3.12+ if you don't have it.

```bash
uv sync
uv run playwright install --only-shell chromium   # only needed for PDF output
cp .env.example .env
```

On Linux, add `--with-deps` to the `playwright install` command to install the system libraries Chromium needs.

Then set `UA` in `.env` to your name and email. SEC requires contact details and rejects requests without them.

## Usage

Run commands from the repository root, where `.env` is. To get the reports of Apple, Meta, Alphabet, Amazon, Netflix and Goldman Sachs as PDF:

```bash
uv run sec-ingestion AAPL META GOOGL AMZN NFLX GS --output pdf
```

Files are saved as `downloads/<TICKER>-10k-<filing date>.pdf`.

| Option | Description | Default |
|---|---|---|
| `-o`, `--output` | `html` or `pdf` | `html` |
| `--output-dir` | Folder to save the reports in | `downloads` |

If a ticker fails, the others are still downloaded, and the command exits with code 1.

## Configuration

Settings are read from environment variables or `.env`. Environment variables take precedence.

| Variable | Description |
|---|---|
| `UA` | Your name and contact email, sent to SEC as the User-Agent |
| `SEC_TICKERS_URL` | SEC's list of tickers and company IDs (CIKs) |
| `SEC_SUBMISSIONS_URL` | Base URL of the filing history API |
| `SEC_ARCHIVES_URL` | Base URL of the filed documents |
| `SEC_PREDECESSOR_CIKS` | Optional. Maps the CIK of a reorganized company to the one it replaced, for use until the new company files a 10-K. Entries from the environment and `.env` are combined. |
| `LOG_LEVEL` | Optional. `DEBUG`, `INFO` (default), `WARNING`, `ERROR` or `CRITICAL` |

## How it works

1. Look up the company's CIK by ticker.
2. Find the most recent filing of type `10-K` in its filing history. Amendments (`10-K/A`) are ignored.
3. Download the main document.
4. For PDF output, render the document and its images with headless Chromium.

```
src/
  main.py               command-line interface
  settings.py           configuration
  sec_ingestion/
    sec_client.py       EDGAR API client
    pdf.py              HTML to PDF rendering
tests/
```

Design choices:

- **Request rate:** requests run one at a time with a pause before each, which keeps them under SEC's limit of 10 per second.
- **Page scale:** filings contain their own page breaks, and at full size their pages overflow onto a second sheet. Rendering at 75% keeps each original page on one sheet.
- **Isolated rendering:** JavaScript is off, and the browser can only load images from the filing's own folder.
- **Missing images:** if an image cannot be downloaded, the ticker fails instead of producing an incomplete PDF.

## Limitations

- Failed requests are not retried.
- Only the recent filing history is searched. SEC keeps at least one year or 1,000 filings there, so a company that files late could be missed.
- Exhibits are not included, only the main 10-K document.

## Development

```bash
uv run pytest
uv run ruff check .
uv run ruff format .
uv run ty check .
```

The tests don't use the network. PDF tests are skipped if Chromium is not installed.

## AI usage

This project was built with Claude Code. The prompts are in [PROMPT_LOG.md](PROMPT_LOG.md), recorded by the hook in `.claude/`.
