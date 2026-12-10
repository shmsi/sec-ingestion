import logging
from contextlib import nullcontext
from pathlib import Path

import click
import requests
from playwright.sync_api import Browser
from playwright.sync_api import Error as PlaywrightError
from pydantic import ValidationError

from sec_ingestion.pdf import open_browser, render_pdf
from sec_ingestion.sec_client import ReportNotFoundError, SecClient, find_cik
from settings import Settings

logger = logging.getLogger(__name__)

LOG_FORMAT = "%(asctime)s %(levelname)s %(name)s: %(message)s"


def save_report(
    client: SecClient, ticker: str, cik: int, output_dir: Path, browser: Browser | None
) -> Path:
    """Save a company's latest 10-K, as PDF if a browser is given and HTML otherwise."""
    report = client.fetch_latest_10k(ticker, cik)
    if browser:
        extension = "pdf"
        content = render_pdf(browser, report.url, report.html, client.fetch)
    else:
        extension = "htm"
        content = report.html

    output_dir.mkdir(parents=True, exist_ok=True)
    path = output_dir / f"{ticker}-10k-{report.filing_date}.{extension}"
    path.write_bytes(content)
    return path


def download_reports(
    client: SecClient, tickers: list[str], output_dir: Path, browser: Browser | None
) -> list[str]:
    """Save the latest 10-K for each ticker and return the tickers that failed."""
    try:
        companies = client.fetch_companies()
    except requests.RequestException as err:
        raise click.ClickException(f"Cannot fetch SEC's ticker list: {err}") from err

    failed = []
    for ticker in tickers:
        try:
            cik = find_cik(companies, ticker)
            path = save_report(client, ticker, cik, output_dir, browser)
        except (ReportNotFoundError, requests.RequestException, PlaywrightError) as err:
            failed.append(ticker)
            logger.debug("Download failed for %s", ticker, exc_info=True)
            click.secho(f"✗ {ticker}: {err}", fg="red", err=True)
        else:
            click.secho(f"✓ {ticker}: {path}", fg="green")
    return failed


@click.command(context_settings={"help_option_names": ["-h", "--help"]})
@click.argument("tickers", nargs=-1, required=True)
@click.option(
    "-o",
    "--output",
    "output_format",
    type=click.Choice(["html", "pdf"], case_sensitive=False),
    default="html",
    show_default=True,
    help="File format to save the reports in.",
)
@click.option(
    "--output-dir",
    type=click.Path(file_okay=False, path_type=Path),
    default=Path("downloads"),
    show_default=True,
    help="Directory to save the reports in.",
)
def main(tickers: tuple[str, ...], output_format: str, output_dir: Path) -> None:
    """Download the latest 10-K report for each of TICKERS.

    Example: uv run sec-ingestion AAPL META GOOGL --output pdf
    """
    try:
        settings = Settings()
    except ValidationError as err:
        raise click.ClickException(f"Check your .env file. {err}") from err

    logging.basicConfig(level=settings.log_level, format=LOG_FORMAT)

    unique_tickers = list(dict.fromkeys(ticker.upper() for ticker in tickers))
    try:
        with (
            requests.Session() as session,
            open_browser() if output_format == "pdf" else nullcontext() as browser,
        ):
            client = SecClient(session, settings)
            failed = download_reports(client, unique_tickers, output_dir, browser)
    except PlaywrightError as err:
        raise click.ClickException(
            "Cannot start the browser. Install it with: "
            f"uv run playwright install --only-shell chromium\n{err}"
        ) from err

    if failed:
        raise click.ClickException(
            f"{len(failed)} of {len(unique_tickers)} failed: {', '.join(failed)}"
        )


if __name__ == "__main__":
    main()
