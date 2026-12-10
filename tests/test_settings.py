from pathlib import Path

import pytest
from pydantic import ValidationError

from sec_ingestion.settings import Settings

ENVIRONMENT = {
    "UA": "Test test@example.com",
    "SEC_TICKERS_URL": "https://example.com/tickers.json",
    "SEC_SUBMISSIONS_URL": "https://example.com/submissions",
    "SEC_ARCHIVES_URL": "https://example.com/archives",
}


@pytest.fixture(autouse=True)
def environment(monkeypatch: pytest.MonkeyPatch) -> None:
    for name, value in ENVIRONMENT.items():
        monkeypatch.setenv(name, value)


def test_environment_overrides_env_file(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    env_file = tmp_path / ".env"
    env_file.write_text("UA=from-file\n")

    assert Settings(_env_file=env_file).user_agent == ENVIRONMENT["UA"]

    monkeypatch.delenv("UA")
    assert Settings(_env_file=env_file).user_agent == "from-file"


@pytest.mark.parametrize("name", ENVIRONMENT)
def test_missing_variable_is_rejected_without_leaking_values(
    monkeypatch: pytest.MonkeyPatch, name: str
) -> None:
    monkeypatch.delenv(name)

    with pytest.raises(ValidationError) as error:
        Settings(_env_file=None)

    assert "test@example.com" not in str(error.value)


def test_log_level_defaults_to_info_and_ignores_case(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.delenv("LOG_LEVEL", raising=False)
    assert Settings(_env_file=None).log_level == "INFO"

    monkeypatch.setenv("LOG_LEVEL", "debug")
    assert Settings(_env_file=None).log_level == "DEBUG"


def test_unknown_log_level_is_rejected(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("LOG_LEVEL", "LOUD")

    with pytest.raises(ValidationError, match="log_level|LOG_LEVEL"):
        Settings(_env_file=None)
