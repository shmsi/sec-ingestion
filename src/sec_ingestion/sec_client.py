import logging
import time
from datetime import date
from typing import Self

import requests
from pydantic import BaseModel, ConfigDict

from sec_ingestion.settings import Settings

logger = logging.getLogger(__name__)

TIMEOUT_SECONDS = 30
# Filed when a new company takes over the registration of an existing one.
SUCCESSOR_FORM = "8-K12B"


class ReportNotFoundError(Exception):
    """No 10-K can be found for the requested ticker."""


class Filing(BaseModel):
    model_config = ConfigDict(frozen=True)

    accession_number: str
    filing_date: date
    primary_document: str


class Report(BaseModel):
    model_config = ConfigDict(frozen=True)

    url: str
    filing_date: date
    html: bytes


def find_cik(companies: dict[str, dict], ticker: str) -> int:
    """Return the CIK for a ticker from SEC's company_tickers.json content."""
    for company in companies.values():
        if company["ticker"] == ticker:
            return company["cik_str"]
    raise ReportNotFoundError(f"Unknown ticker: {ticker}")


def find_latest_10k(filings: dict[str, list]) -> Filing:
    """Return the most recently filed 10-K, ignoring amendments (10-K/A)."""
    rows = zip(
        filings["form"],
        filings["accessionNumber"],
        filings["filingDate"],
        filings["primaryDocument"],
        strict=True,
    )
    reports = [
        Filing(
            accession_number=accession_number,
            filing_date=filing_date,
            primary_document=primary_document,
        )
        for form, accession_number, filing_date, primary_document in rows
        if form == "10-K"
    ]
    if not reports:
        raise ReportNotFoundError("No 10-K among the recent filings")
    return max(reports, key=lambda report: report.filing_date)


def describe_missing_10k(submissions: dict) -> str:
    """Explain why a company has no 10-K, pointing out a recent reorganization."""
    message = (
        f"No 10-K among the recent filings of {submissions['name']} "
        f"(CIK {int(submissions['cik'])})"
    )
    if SUCCESSOR_FORM in submissions["filings"]["recent"]["form"]:
        message += (
            f". It filed an {SUCCESSOR_FORM}, so it probably replaced another company: "
            "add that company's CIK to SEC_PREDECESSOR_CIKS"
        )
    return message


class SecClient:
    """Client for SEC's EDGAR endpoints, used as a context manager."""

    def __init__(self, settings: Settings) -> None:
        self._session = requests.Session()
        self._settings = settings

    def __enter__(self) -> Self:
        return self

    def __exit__(self, *_exc_info: object) -> None:
        self._session.close()

    def _get(self, url: str) -> requests.Response:
        time.sleep(self._settings.sec_request_interval_seconds)
        response = self._session.get(
            url,
            headers={"User-Agent": self._settings.user_agent},
            timeout=TIMEOUT_SECONDS,
        )
        response.raise_for_status()
        return response

    def fetch_companies(self) -> dict[str, dict]:
        """Fetch SEC's list of companies with their tickers and CIKs."""
        return self._get(str(self._settings.sec_tickers_url)).json()

    def _fetch_submissions(self, cik: int) -> dict:
        return self._get(
            f"{self._settings.sec_submissions_url}/CIK{cik:010d}.json"
        ).json()

    def fetch_latest_10k(self, ticker: str, cik: int) -> Report:
        """Fetch a company's latest 10-K."""
        submissions = self._fetch_submissions(cik)
        try:
            filing = find_latest_10k(submissions["filings"]["recent"])
        except ReportNotFoundError as err:
            predecessor = self._settings.sec_predecessor_ciks.get(cik)
            if predecessor is None:
                raise ReportNotFoundError(describe_missing_10k(submissions)) from err
            logger.warning(
                "%s has no 10-K under CIK %d, using its predecessor %d",
                ticker,
                cik,
                predecessor,
            )
            cik = predecessor
            filing = find_latest_10k(self._fetch_submissions(cik)["filings"]["recent"])
        logger.info(
            "Latest 10-K for %s is %s, filed %s",
            ticker,
            filing.accession_number,
            filing.filing_date,
        )
        accession = filing.accession_number.replace("-", "")
        url = f"{self._settings.sec_archives_url}/{cik}/{accession}/{filing.primary_document}"
        return Report(url=url, filing_date=filing.filing_date, html=self.fetch(url))

    def fetch(self, url: str) -> bytes:
        """Fetch the raw content of a file in SEC's archives."""
        return self._get(url).content
