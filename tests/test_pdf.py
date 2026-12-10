import base64
from collections.abc import Iterator
from io import BytesIO

import pytest
import requests
from playwright.sync_api import Browser
from playwright.sync_api import Error as PlaywrightError
from pypdf import PdfReader

from sec_ingestion.pdf import open_browser, render_pdf

FILING_URL = "https://example.com/archives/1/0261/report.htm"
PIXEL = base64.b64decode(
    "iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAADUlEQVR42mNk+M9QDwADhgGAWjR9awAAAABJRU5ErkJggg=="
)


@pytest.fixture(scope="module")
def browser() -> Iterator[Browser]:
    try:
        with open_browser() as running_browser:
            yield running_browser
    except PlaywrightError as err:
        pytest.skip(f"Chromium is not available: {err}")


def test_renders_text_images_and_page_breaks(browser: Browser) -> None:
    html = b"""<p>First page</p><img src="chart.png" width="50" height="50">
        <hr style="page-break-after:always"><p>Second page</p>"""

    pdf = PdfReader(BytesIO(render_pdf(browser, FILING_URL, html, lambda _url: PIXEL)))

    assert [page.extract_text().strip() for page in pdf.pages] == [
        "First page",
        "Second page",
    ]
    assert len(pdf.pages[0].images) == 1


def test_only_fetches_images_from_the_filing_folder(browser: Browser) -> None:
    fetched = []

    def fetch(url: str) -> bytes:
        fetched.append(url)
        return PIXEL

    html = b"""<img src="chart.png"><img src="https://other.example/track.png">
        <script src="/bot-check.js"></script>"""
    render_pdf(browser, FILING_URL, html, fetch)

    assert fetched == ["https://example.com/archives/1/0261/chart.png"]


def test_missing_image_is_an_error(browser: Browser) -> None:
    def fetch(_url: str) -> bytes:
        raise requests.HTTPError("404")

    with pytest.raises(requests.HTTPError):
        render_pdf(browser, FILING_URL, b'<img src="chart.png">', fetch)
