"""Environment-backed runtime settings."""

from __future__ import annotations

import os
from dataclasses import dataclass

from dotenv import load_dotenv


@dataclass(frozen=True)
class Settings:
    """Credentials and tuning values used by the real agents."""

    google_api_key: str
    tavily_api_key: str
    model: str = "gemini-3.5-flash-lite"
    search_results: int = 5

    @classmethod
    def from_env(cls) -> "Settings":
        """Load ``.env`` if present and build settings from environment variables."""

        load_dotenv()
        raw_search_results = os.getenv("PORTFOLIO_SEARCH_RESULTS", "5")
        try:
            search_results = int(raw_search_results)
        except ValueError as error:
            raise ValueError("PORTFOLIO_SEARCH_RESULTS must be an integer") from error
        return cls(
            google_api_key=os.getenv("GOOGLE_API_KEY", ""),
            tavily_api_key=os.getenv("TAVILY_API_KEY", ""),
            model=os.getenv("PORTFOLIO_MODEL", "gemini-3.5-flash-lite"),
            search_results=max(1, min(search_results, 10)),
        )
