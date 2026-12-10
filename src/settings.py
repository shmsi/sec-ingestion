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
    sec_predecessor_ciks: dict[int, int] = {}
    log_level: Annotated[LogLevel, BeforeValidator(str.upper)] = "INFO"
