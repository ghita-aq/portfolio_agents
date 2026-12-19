from fastapi.testclient import TestClient

from portfolio_agents.api import app


def test_static_frontend_is_served_from_api():
    with TestClient(app) as client:
        response = client.get("/")

    assert response.status_code == 200
    assert "Portfolio Research Team" in response.text
    assert '<script src="/app.js"></script>' in response.text


def test_frontend_assets_are_available():
    with TestClient(app) as client:
        assert client.get("/app.js").status_code == 200
        assert client.get("/styles.css").status_code == 200
