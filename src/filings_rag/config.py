"""Settings loaded from environment variables or a local .env file."""

from pathlib import Path

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict

# v1 coverage: about 20 large US companies in three sectors (see docs/spec.md).
DEFAULT_TICKERS: tuple[str, ...] = (
    # Technology
    "AAPL",
    "MSFT",
    "GOOGL",
    "AMZN",
    "NVDA",
    "META",
    "ORCL",
    # Banks
    "JPM",
    "BAC",
    "WFC",
    "C",
    "GS",
    "MS",
    # Retail
    "WMT",
    "COST",
    "TGT",
    "HD",
    "LOW",
    "KR",
    "DG",
)
DEFAULT_FISCAL_YEARS: tuple[int, ...] = (2021, 2022, 2023, 2024, 2025)


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    sec_user_agent: str = Field(
        ...,
        description="Identifies this client to the SEC, e.g. 'my-project me@example.com'.",
    )
    data_dir: Path = Path("data")
    sec_max_requests_per_second: float = Field(8.0, le=10.0)

    @property
    def cache_dir(self) -> Path:
        return self.data_dir / "edgar_cache"
