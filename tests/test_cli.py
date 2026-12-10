import json
from pathlib import Path

import pytest
import requests
from click.testing import CliRunner

from sec_ingestion.cli import main

TICKERS_URL = "https://example.com/tickers.json"
PAGES = {
    TICKERS_URL: {
        "0": {"cik_str": 1, "ticker": "AAA"},
        "1": {"cik_str": 2, "ticker": "BBB"},
        "2": {"cik_str": 3, "ticker": "NEW"},
    },
    **{
        f"https://example.com/submissions/CIK000000000{cik}.json": {
            "filings": {
                "recent": {
                    "form": ["10-K"],
                    "accessionNumber": ["0-26-1"],
                    "filingDate": ["2026-02-01"],
                    "primaryDocument": ["report.htm"],
                }
            }
        }
        for cik in (1, 2)
    },
    "https://example.com/submissions/CIK0000000003.json": {
        "name": "New Parent",
        "cik": "0000000003",
        "filings": {
            "recent": {
                "form": ["8-K12B"],
                "accessionNumber": ["0-26-9"],
                "filingDate": ["2026-07-01"],
                "primaryDocument": ["event.htm"],
            }
        },
    },
    "https://example.com/archives/1/0261/report.htm": "report A",
    "https://example.com/archives/2/0261/report.htm": "report B",
}


@pytest.fixture(autouse=True)
def requested_urls(monkeypatch: pytest.MonkeyPatch) -> list[str]:
    urls: list[str] = []

    def fake_get(
        _session: requests.Session, url: str, **_kwargs: object
    ) -> requests.Response:
        urls.append(url)
        response = requests.Response()
        response.url = url
        response.status_code = 200 if url in PAGES else 404
        page = PAGES.get(url, "")
        response._content = (
            page if isinstance(page, str) else json.dumps(page)
        ).encode()
        return response

    monkeypatch.setattr(requests.Session, "get", fake_get)
    monkeypatch.setenv("UA", "Test test@example.com")
    monkeypatch.setenv("SEC_TICKERS_URL", TICKERS_URL)
    monkeypatch.setenv("SEC_SUBMISSIONS_URL", "https://example.com/submissions")
    monkeypatch.setenv("SEC_ARCHIVES_URL", "https://example.com/archives")
    monkeypatch.setenv("SEC_PREDECESSOR_CIKS", "{}")
    monkeypatch.setenv("SEC_REQUEST_INTERVAL_SECONDS", "0")
    return urls


def test_downloads_each_ticker_once(tmp_path: Path, requested_urls: list[str]) -> None:
    result = CliRunner().invoke(
        main, ["aaa", "BBB", "AAA", "--output-dir", str(tmp_path)]
    )

    assert result.exit_code == 0, result.output
    assert (
        tmp_path / "AAA-10k-2026-02-01" / "AAA-10k-2026-02-01.htm"
    ).read_text() == "report A"
    assert (
        tmp_path / "BBB-10k-2026-02-01" / "BBB-10k-2026-02-01.htm"
    ).read_text() == "report B"
    assert requested_urls.count(TICKERS_URL) == 1
    assert len(requested_urls) == len(set(requested_urls))


def test_one_failure_does_not_stop_the_rest(tmp_path: Path) -> None:
    result = CliRunner().invoke(main, ["NOPE", "BBB", "--output-dir", str(tmp_path)])

    assert result.exit_code == 1
    assert "Unknown ticker: NOPE" in result.output
    assert "1 of 2 failed: NOPE" in result.output
    assert (tmp_path / "BBB-10k-2026-02-01" / "BBB-10k-2026-02-01.htm").exists()


def test_requires_a_ticker() -> None:
    assert CliRunner().invoke(main, []).exit_code == 2


def test_pdf_output_explains_how_to_install_a_missing_browser(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setenv("PLAYWRIGHT_BROWSERS_PATH", str(tmp_path))

    result = CliRunner().invoke(main, ["AAA", "--output", "pdf"])

    assert result.exit_code == 1
    assert "playwright install" in result.output


def test_rejects_unknown_output_format() -> None:
    assert CliRunner().invoke(main, ["AAA", "--output", "docx"]).exit_code == 2


def test_uses_the_predecessor_when_a_new_company_has_no_10k(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setenv("SEC_PREDECESSOR_CIKS", '{"3": 1, "2": 1}')

    result = CliRunner().invoke(main, ["NEW", "BBB", "--output-dir", str(tmp_path)])

    assert result.exit_code == 0, result.output
    assert (
        tmp_path / "NEW-10k-2026-02-01" / "NEW-10k-2026-02-01.htm"
    ).read_text() == "report A"
    assert (
        tmp_path / "BBB-10k-2026-02-01" / "BBB-10k-2026-02-01.htm"
    ).read_text() == "report B"


def test_explains_a_missing_10k_after_a_reorganization() -> None:
    result = CliRunner().invoke(main, ["NEW"])

    assert result.exit_code == 1
    assert "New Parent (CIK 3)" in result.output
    assert "SEC_PREDECESSOR_CIKS" in result.output


def test_pdf_output_saves_only_the_pdf(tmp_path: Path, chromium: None) -> None:
    result = CliRunner().invoke(
        main, ["AAA", "--output", "pdf", "--output-dir", str(tmp_path)]
    )

    assert result.exit_code == 0, result.output
    assert [path.name for path in tmp_path.rglob("*")] == ["AAA-10k-2026-02-01.pdf"]
