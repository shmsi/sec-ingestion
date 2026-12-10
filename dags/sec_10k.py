from datetime import timedelta

from airflow.sdk import Param, dag, task, task_group

PIPELINE_PYTHON = "/opt/sec-ingestion/.venv/bin/python"
# Taken from the run, not the clock, so that retries write to the same folder.
RUN_FOLDER = "{{ dag_run.run_after.strftime('%Y-%m-%dT%H-%M-%SZ') }}"
HTML_DIR = f"/data/htm/{RUN_FOLDER}"
PDF_DIR = f"/data/pdf/{RUN_FOLDER}"
# With SEC_REQUEST_INTERVAL_SECONDS=0.5 in compose.yaml, 4 tasks make at most 8 requests
# per second in total. SEC allows 10.
MAX_PARALLEL_FETCHES = 4
MAX_PARALLEL_RENDERS = 4


@task
def list_tickers(params: dict | None = None) -> list[str]:
    """Return the requested tickers in upper case, without duplicates."""
    assert params is not None
    return list(dict.fromkeys(ticker.strip().upper() for ticker in params["tickers"]))


@task.external_python(
    python=PIPELINE_PYTHON, max_active_tis_per_dag=MAX_PARALLEL_FETCHES
)
def fetch_html(ticker: str, html_dir: str) -> str:
    import logging
    from pathlib import Path

    from sec_ingestion.pipeline import fetch_report
    from sec_ingestion.sec_client import SecClient, find_cik
    from sec_ingestion.settings import Settings

    settings = Settings()
    logging.basicConfig(level=settings.log_level)
    with SecClient(settings) as client:
        cik = find_cik(client.fetch_companies(), ticker)
        return str(fetch_report(client, ticker, cik, Path(html_dir)))


@task.external_python(
    python=PIPELINE_PYTHON, max_active_tis_per_dag=MAX_PARALLEL_RENDERS
)
def generate_pdf(html_path: str, pdf_dir: str) -> str:
    import logging
    from pathlib import Path

    from sec_ingestion.pdf import open_browser
    from sec_ingestion.pipeline import generate_pdf

    logging.basicConfig(level=logging.INFO)
    with open_browser() as browser:
        return str(generate_pdf(browser, Path(html_path), Path(pdf_dir)))


@task_group
def process_report(ticker: str) -> None:
    generate_pdf(fetch_html(ticker, HTML_DIR), PDF_DIR)


@dag(
    schedule=None,
    catchup=False,
    default_args={
        "retries": 3,
        "retry_delay": timedelta(seconds=30),
        "retry_exponential_backoff": True,
    },
    params={
        "tickers": Param(
            ["AAPL", "META", "GOOGL", "AMZN", "NFLX", "GS"],
            type="array",
            items={"type": "string"},
            minItems=1,
        )
    },
)
def sec_10k() -> None:
    """Download the latest 10-K of each ticker and convert it to PDF."""
    # Mapping the group, not each task, keeps one failed ticker from blocking the others.
    process_report.expand(ticker=list_tickers())


sec_10k()
