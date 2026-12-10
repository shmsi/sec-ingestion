"""Fetch and PDF steps that only share files, so they can run as separate tasks."""

import logging
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import unquote, urljoin

import requests

from sec_ingestion.pdf import open_browser, render_pdf
from sec_ingestion.sec_client import SecClient, find_cik
from settings import Settings

logger = logging.getLogger(__name__)

# The stored report has no address of its own; this one only resolves its image links.
LOCAL_FOLDER_URL = "https://report.invalid/filing/"


class ImageSourceParser(HTMLParser):
    def __init__(self) -> None:
        super().__init__()
        self.sources: list[str] = []

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        source = dict(attrs).get("src")
        if tag == "img" and source:
            self.sources.append(source)


def find_image_names(html: bytes) -> list[str]:
    """Return the names of the images stored next to a report, without duplicates."""
    parser = ImageSourceParser()
    parser.feed(html.decode("utf-8", errors="replace"))
    urls = [urljoin(LOCAL_FOLDER_URL, source) for source in parser.sources]
    names = [
        unquote(url.removeprefix(LOCAL_FOLDER_URL))
        for url in urls
        if url.startswith(LOCAL_FOLDER_URL)
    ]
    return list(dict.fromkeys(name for name in names if "/" not in name))


def fetch_report(ticker: str, settings: Settings, html_dir: Path) -> Path:
    """Store a company's latest 10-K with its images and return the HTML file's path."""
    with requests.Session() as session:
        client = SecClient(session, settings)
        cik = find_cik(client.fetch_companies(), ticker)
        report = client.fetch_latest_10k(ticker, cik)
        source_folder_url = report.url.rsplit("/", 1)[0]
        images = {
            name: client.fetch(f"{source_folder_url}/{name}")
            for name in find_image_names(report.html)
        }

    name = f"{ticker}-10k-{report.filing_date}"
    folder = html_dir / name
    folder.mkdir(parents=True, exist_ok=True)
    for image_name, content in images.items():
        (folder / image_name).write_bytes(content)
    path = folder / f"{name}.htm"
    path.write_bytes(report.html)
    logger.info("Stored %s with %d images", path, len(images))
    return path


def generate_pdf(html_path: Path, pdf_dir: Path) -> Path:
    """Render a report stored by fetch_report and return the PDF's path."""

    def read_image(url: str) -> bytes:
        name = unquote(url.removeprefix(LOCAL_FOLDER_URL))
        return (html_path.parent / name).read_bytes()

    with open_browser() as browser:
        pdf = render_pdf(
            browser,
            LOCAL_FOLDER_URL + html_path.name,
            html_path.read_bytes(),
            read_image,
        )

    pdf_dir.mkdir(parents=True, exist_ok=True)
    path = pdf_dir / f"{html_path.stem}.pdf"
    path.write_bytes(pdf)
    logger.info("Stored %s", path)
    return path
