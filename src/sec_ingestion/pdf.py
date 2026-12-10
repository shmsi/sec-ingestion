import logging
from collections.abc import Callable, Generator
from contextlib import contextmanager

import requests
from playwright.sync_api import Browser, Route, sync_playwright

logger = logging.getLogger(__name__)

LOAD_TIMEOUT_MS = 120_000
# Filings set their own page breaks; larger values make those pages overflow onto a second sheet.
PAGE_SCALE = 0.75
PAGE_MARGIN = "0.25in"


@contextmanager
def open_browser() -> Generator[Browser]:
    """Run a headless Chromium for the duration of the context."""
    with sync_playwright() as playwright:
        browser = playwright.chromium.launch()
        try:
            yield browser
        finally:
            browser.close()


def render_pdf(
    browser: Browser, url: str, html: bytes, fetch: Callable[[str], bytes]
) -> bytes:
    """Render a filing's HTML as a PDF, including its images.

    Args:
        url: Address the HTML came from, used to resolve its image links.
        fetch: Downloads an image; only called for files in the filing's own folder.

    Raises:
        requests.RequestException: If an image cannot be downloaded.
    """
    filing_folder = url.rsplit("/", 1)[0] + "/"
    failures: list[requests.RequestException] = []

    def serve(route: Route) -> None:
        request = route.request
        if request.url == url:
            route.fulfill(body=html, content_type="text/html")
        elif request.resource_type == "image" and request.url.startswith(filing_folder):
            try:
                route.fulfill(body=fetch(request.url))
            except requests.RequestException as err:
                failures.append(err)
                route.abort()
        else:
            logger.warning("Blocked request to %s", request.url)
            route.abort()

    # SEC's CDN injects a bot-detection script into the HTML.
    with browser.new_context(java_script_enabled=False) as context:
        page = context.new_page()
        page.route("**/*", serve)
        page.goto(url, timeout=LOAD_TIMEOUT_MS)
        if failures:
            raise failures[0]
        return page.pdf(
            format="Letter",
            print_background=True,
            scale=PAGE_SCALE,
            margin={
                "top": PAGE_MARGIN,
                "right": PAGE_MARGIN,
                "bottom": PAGE_MARGIN,
                "left": PAGE_MARGIN,
            },
        )
