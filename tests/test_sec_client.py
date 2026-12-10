from datetime import date

import pytest

from sec_ingestion.sec_client import (
    Filing,
    ReportNotFoundError,
    find_cik,
    find_latest_10k,
)


def make_filings(*rows: tuple[str, str, str, str]) -> dict[str, list]:
    keys = ("form", "accessionNumber", "filingDate", "primaryDocument")
    return {key: [row[i] for row in rows] for i, key in enumerate(keys)}


def test_find_latest_10k_skips_other_forms_and_amendments() -> None:
    filings = make_filings(
        ("8-K", "a-4", "2026-04-01", "event.htm"),
        ("10-K/A", "a-3", "2026-03-01", "amended.htm"),
        ("10-K", "a-2", "2026-02-01", "latest.htm"),
        ("10-K", "a-1", "2025-02-01", "older.htm"),
    )

    assert find_latest_10k(filings) == Filing(
        accession_number="a-2",
        filing_date=date(2026, 2, 1),
        primary_document="latest.htm",
    )


def test_find_latest_10k_raises_when_there_is_none() -> None:
    with pytest.raises(ReportNotFoundError, match="No 10-K"):
        find_latest_10k(make_filings(("8-K", "a-1", "2026-04-01", "event.htm")))


def test_find_cik() -> None:
    companies = {"0": {"cik_str": 320193, "ticker": "AAPL", "title": "Apple Inc."}}

    assert find_cik(companies, "AAPL") == 320193
    with pytest.raises(ReportNotFoundError, match="NOPE"):
        find_cik(companies, "NOPE")
