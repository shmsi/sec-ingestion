import base64
from datetime import date
from pathlib import Path

import pytest
import requests
from pypdf import PdfReader

from sec_ingestion.pipeline import fetch_report, find_image_names, generate_pdf
from sec_ingestion.sec_client import Report, SecClient
from settings import Settings

PIXEL = base64.b64decode(
    "iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAADUlEQVR42mNk+M9QDwADhgGAWjR9awAAAABJRU5ErkJggg=="
)
HTML = b'<p>Annual report</p><img src="chart.png" width="50" height="50">'


@pytest.fixture
def settings(monkeypatch: pytest.MonkeyPatch) -> Settings:
    monkeypatch.setenv("UA", "Test test@example.com")
    monkeypatch.setenv("SEC_TICKERS_URL", "https://example.com/tickers.json")
    monkeypatch.setenv("SEC_SUBMISSIONS_URL", "https://example.com/submissions")
    monkeypatch.setenv("SEC_ARCHIVES_URL", "https://example.com/archives")
    return Settings(_env_file=None)


def test_find_image_names_keeps_only_files_next_to_the_report() -> None:
    html = b"""<IMG SRC="a.jpg"><img src="a.jpg"><img src="my%20chart.png">
        <img src="https://other.example/b.jpg"><img src="../../c.jpg">
        <img src="/d/e.jpg"><img src="data:image/png;base64,AAAA"><img>"""

    assert find_image_names(html) == ["a.jpg", "my chart.png"]


def test_fetch_report_stores_html_with_its_images(
    tmp_path: Path, settings: Settings, monkeypatch: pytest.MonkeyPatch
) -> None:
    fetched = []

    def fetch(_client: SecClient, url: str) -> bytes:
        fetched.append(url)
        return PIXEL

    monkeypatch.setattr(
        SecClient,
        "fetch_companies",
        lambda _client: {"0": {"cik_str": 1, "ticker": "AAA"}},
    )
    monkeypatch.setattr(
        SecClient,
        "fetch_latest_10k",
        lambda _client, _ticker, _cik: Report(
            url="https://example.com/archives/1/0261/report.htm",
            filing_date=date(2026, 2, 1),
            html=HTML,
        ),
    )
    monkeypatch.setattr(SecClient, "fetch", fetch)

    path = fetch_report("AAA", settings, tmp_path)

    assert path == tmp_path / "AAA-10k-2026-02-01" / "AAA-10k-2026-02-01.htm"
    assert path.read_bytes() == HTML
    assert (path.parent / "chart.png").read_bytes() == PIXEL
    assert fetched == ["https://example.com/archives/1/0261/chart.png"]


def test_generate_pdf_uses_only_stored_files(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, chromium: None
) -> None:
    def no_network(*_args: object, **_kwargs: object) -> None:
        raise AssertionError("The PDF step must not use the network")

    monkeypatch.setattr(requests.Session, "request", no_network)
    html_path = tmp_path / "html" / "AAA-10k.htm"
    html_path.parent.mkdir()
    html_path.write_bytes(HTML)
    (html_path.parent / "chart.png").write_bytes(PIXEL)

    path = generate_pdf(html_path, tmp_path / "pdf")

    assert path == tmp_path / "pdf" / "AAA-10k.pdf"
    page = PdfReader(path).pages[0]
    assert "Annual report" in page.extract_text()
    assert len(page.images) == 1


def test_generate_pdf_fails_when_a_stored_image_is_missing(
    tmp_path: Path, chromium: None
) -> None:
    html_path = tmp_path / "AAA-10k.htm"
    html_path.write_bytes(HTML)

    with pytest.raises(FileNotFoundError):
        generate_pdf(html_path, tmp_path)
