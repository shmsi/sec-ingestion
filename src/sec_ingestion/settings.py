from typing import Annotated, Literal

from pydantic import BeforeValidator, Field, HttpUrl
from pydantic_settings import BaseSettings, SettingsConfigDict

LogLevel = Literal["DEBUG", "INFO", "WARNING", "ERROR", "CRITICAL"]


class Settings(BaseSettings):
    """Configuration from environment variables, falling back to .env in the working directory."""

    model_config = SettingsConfigDict(
        env_file=".env",
        extra="ignore",
        # Validation errors would otherwise print the contact email in UA.
        hide_input_in_errors=True,
    )

    user_agent: str = Field(validation_alias="UA", min_length=1)
    sec_tickers_url: HttpUrl
    sec_submissions_url: HttpUrl
    sec_archives_url: HttpUrl
    # SEC allows 10 requests per second in total, across everything running in parallel.
    sec_request_interval_seconds: float = Field(default=0.1, ge=0)
    sec_predecessor_ciks: dict[int, int] = {}
    log_level: Annotated[LogLevel, BeforeValidator(str.upper)] = "INFO"
