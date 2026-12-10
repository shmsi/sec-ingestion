FROM apache/airflow:3.4.0-python3.12

USER root
WORKDIR /opt/sec-ingestion
ENV PLAYWRIGHT_BROWSERS_PATH=/opt/playwright \
    UV_PROJECT_ENVIRONMENT=/opt/sec-ingestion/.venv \
    UV_PYTHON_DOWNLOADS=never

# Playwright's bundled Node.js needs libatomic1, and --with-deps does not install it.
RUN apt-get update \
    && apt-get install -y --no-install-recommends libatomic1 \
    && rm -rf /var/lib/apt/lists/*

COPY pyproject.toml uv.lock ./
RUN uv sync --frozen --no-dev --no-install-project \
    && .venv/bin/playwright install --with-deps --only-shell chromium

COPY src ./src
RUN uv sync --frozen --no-dev

USER airflow
WORKDIR /opt/airflow
