# Notes From Author 

This project is built by me using claude code (Opus 5.5). I used AI because it simply does not make sense to code by hand 
anymore. I directed AI to use the tools I prefer (such as Pydantic, Airflow, Docker, click, uv, ruff etc, for the latter two instructions come from my global CLAUDE.md).
In the past, I have built far more complex data pipelines and python programs manually. 

I made sure that I understand everything in the repo and take full responsibility for it. 

See the prompt log for details.

# SEC 10-K downloader

Command-line tool that downloads the latest 10-K (annual report) of one or more companies from SEC's EDGAR API and saves it as HTML or PDF. The same steps also run as an [Airflow pipeline](#airflow-pipeline).

## Submission note

**What I built**

- A command-line tool that finds the latest 10-K of each given ticker and saves it as HTML or PDF. It works for all six companies in the assignment.
- An Airflow pipeline that runs the same steps in parallel, with retries and within SEC's rate limit.
- Tests that run without network access, and CI on every push.

**What I skipped**

- Retries in the command-line tool. The Airflow pipeline has them.
- Searching SEC's older filing history, which matters only if a company has no 10-K among its recent filings.
- Selecting individual sections of a report, such as Item 1A. I started on it, then dropped it in favor of the schema idea below.
- Detecting reorganized companies automatically. They need an entry in `SEC_PREDECESSOR_CIKS`, as ExxonMobil does.
- A production deployment: the Airflow setup is a local demo, and files are stored in local folders.

**What I would do next**

1. Check daily for new 10-Ks and process only those, using SEC's accession number to recognize filings we already have. Each company files once a year, but on different dates.
2. Store the reports in S3 and expose them to other teams through an API.
3. Retry only temporary errors, so that a mistyped ticker fails immediately.
4. Test the Docker image and the DAG in CI.
5. Extract the reports into a fixed schema, with an AI agent for the text and SEC's `companyfacts` API for the figures, to generate different kinds of reports.

## Setup

You need [uv](https://docs.astral.sh/uv/getting-started/installation/). It installs Python 3.12+ if you don't have it.

```bash
uv sync
uv run playwright install --only-shell chromium   # only needed for PDF output
cp .env.example .env
```

On Linux, add `--with-deps` to the `playwright install` command to install the system libraries Chromium needs.

> [!IMPORTANT]
> **Set your user agent before running anything.** Open `.env` and replace the placeholder in `UA` with your own name and email:
>
> ```
> UA="Jane Doe jane.doe@example.com"
> ```
>
> SEC requires contact details on every request. Without them, downloads fail with `403 Forbidden`, and SEC's error page misleadingly says "Request Rate Threshold Exceeded".

## Usage

Run commands from the repository root, where `.env` is. To get the reports of Apple, Meta, Alphabet, Amazon, Netflix and Goldman Sachs as PDF:

```bash
uv run sec-ingestion AAPL META GOOGL AMZN NFLX GS --output pdf
```

PDFs are saved as `downloads/<TICKER>-10k-<filing date>.pdf`. HTML reports get a folder of the same name, which also holds their images.

| Option | Description | Default |
|---|---|---|
| `-o`, `--output` | `htm` or `pdf` | `htm` |
| `--output-dir` | Folder to save the reports in | `downloads` |

If a ticker fails, the others are still downloaded, and the command exits with code 1.

## Airflow pipeline

The `sec_10k` DAG runs the fetch and the PDF conversion as separate tasks for each ticker:

```
list_tickers -> [ fetch_html -> generate_pdf ]  x  each ticker
```

Start it with Docker Compose, after creating `.env` as described in [Setup](#setup):

```bash
docker compose up --build -d
```

Open http://localhost:8080, trigger `sec_10k`, and change the tickers in the form if you like. Or use the command line:

```bash
docker compose exec airflow airflow dags trigger sec_10k --conf '{"tickers": ["AAPL", "KO"]}'
```

The two steps only share files, stored in two mounted folders with one subfolder per run (start time in UTC):

```
data/htm/2026-12-10T21-06-53Z/AAPL-10k-2026-11-03/   HTML and its images
data/pdf/2026-12-10T21-06-53Z/AAPL-10k-2026-11-03.pdf
```

- **Parallelism:** up to 4 tickers are fetched and 4 converted at a time.
- **Rate limit:** each fetch task waits 0.5 seconds before every request, so 4 tasks stay under 8 requests per second. If you change `MAX_PARALLEL_FETCHES` in the DAG, adjust `SEC_REQUEST_INTERVAL_SECONDS` in `compose.yaml` too.
- **Retries:** failed tasks are retried 3 times with increasing delays. A ticker that still fails doesn't stop the others, but the run is marked as failed.
- **PDF step:** it only reads stored files and never calls SEC, so it can be rerun on its own.

On Linux, run `echo "AIRFLOW_UID=$(id -u)" >> .env` first, so the container can write to `data/`.

This setup is a local demo without a login. In production, the two folders would be S3 buckets and Airflow would run as a proper deployment.

Stop it with `docker compose down`, or `docker compose down -v` to also delete the run history.

## Configuration

Settings are read from environment variables or `.env`. Environment variables take precedence.

| Variable | Description |
|---|---|
| `UA` | Your name and contact email, sent to SEC as the User-Agent |
| `SEC_TICKERS_URL` | SEC's list of tickers and company IDs (CIKs) |
| `SEC_SUBMISSIONS_URL` | Base URL of the filing history API |
| `SEC_ARCHIVES_URL` | Base URL of the filed documents |
| `SEC_PREDECESSOR_CIKS` | Optional. Maps the CIK of a reorganized company to the one it replaced, for use until the new company files a 10-K. Entries from the environment and `.env` are combined. |
| `SEC_REQUEST_INTERVAL_SECONDS` | Optional. Pause before each request, `0.1` by default |
| `LOG_LEVEL` | Optional. `DEBUG`, `INFO` (default), `WARNING`, `ERROR` or `CRITICAL` |

## How it works

1. Look up the company's CIK by ticker.
2. Find the most recent filing of type `10-K` in its filing history. Amendments (`10-K/A`) are ignored.
3. Download the main document.
4. For PDF output, render the document and its images with headless Chromium.

```
src/sec_ingestion/
  cli.py                command-line interface
  pipeline.py           fetch and PDF steps, used by the CLI and Airflow
  sec_client.py         EDGAR API client
  pdf.py                HTML to PDF rendering
  settings.py           configuration
dags/
  sec_10k.py            Airflow DAG
tests/
```

Design choices:

- **Request rate:** the command-line tool sends requests one at a time with a pause before each, which keeps them under SEC's limit of 10 per second.
- **Page scale:** filings contain their own page breaks, and at full size their pages overflow onto a second sheet. Rendering at 75% keeps each original page on one sheet.
- **Isolated rendering:** JavaScript is off, and the browser can only load images from the filing's own folder.
- **Missing images:** if an image cannot be downloaded, the ticker fails instead of producing an incomplete PDF.

## Limitations

- The command-line tool does not retry failed requests. The Airflow pipeline does.
- Since there are no retries in CMD, it coudl error out with rate limiting if many tickers are passed as argument, but Airflow handles it properly.
- Only the recent filing history is searched. SEC keeps at least one year or 1,000 filings there, so a company that files late could be missed.


## Development

```bash
uv run pytest
uv run ruff check .
uv run ruff format .
uv run ty check .
```

The tests don't use the network. PDF tests are skipped if Chromium is not installed.

## Continuous integration

[GitHub Actions](.github/workflows/ci.yaml) runs on every push, on a clean Linux machine:

1. Install the locked dependencies (`uv sync --locked`, which fails if `uv.lock` is out of date) and Chromium.
2. Check linting and formatting with Ruff.
3. Check types with ty.
4. Run all tests, including the PDF tests.

It needs no secrets, because the tests don't contact SEC. The Docker image and the Airflow DAG are not covered by CI.

