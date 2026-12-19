import pytest

from portfolio_agents.config import Settings


def test_settings_from_env_reads_and_clamps_values(monkeypatch):
    monkeypatch.setattr("portfolio_agents.config.load_dotenv", lambda: None)
    monkeypatch.setenv("GOOGLE_API_KEY", "google-key")
    monkeypatch.setenv("TAVILY_API_KEY", "tavily-key")
    monkeypatch.setenv("PORTFOLIO_MODEL", "test-model")
    monkeypatch.setenv("PORTFOLIO_SEARCH_RESULTS", "99")

    settings = Settings.from_env()

    assert settings.google_api_key == "google-key"
    assert settings.tavily_api_key == "tavily-key"
    assert settings.model == "test-model"
    assert settings.search_results == 10


def test_settings_rejects_non_integer_search_results(monkeypatch):
    monkeypatch.setattr("portfolio_agents.config.load_dotenv", lambda: None)
    monkeypatch.setenv("PORTFOLIO_SEARCH_RESULTS", "many")

    with pytest.raises(ValueError, match="must be an integer"):
        Settings.from_env()
