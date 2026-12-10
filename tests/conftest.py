from collections.abc import Iterator

import pytest
from playwright.sync_api import Browser
from playwright.sync_api import Error as PlaywrightError

from sec_ingestion.pdf import open_browser


@pytest.fixture(scope="session")
def chromium() -> None:
    """Skip the test if Chromium is not installed."""
    try:
        with open_browser():
            pass
    except PlaywrightError as err:
        pytest.skip(f"Chromium is not available: {err}")


@pytest.fixture(scope="module")
def browser(chromium: None) -> Iterator[Browser]:
    with open_browser() as running_browser:
        yield running_browser
