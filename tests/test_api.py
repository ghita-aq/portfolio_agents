import json

from fastapi.testclient import TestClient

from portfolio_agents.api import app, get_workflow

VALID_PORTFOLIO = [
    {
        "symbol": "AAA",
        "sector": "Technology",
        "quantity": 2,
        "purchase_price": 50,
        "total_invested": 100,
        "purchase_date": "2024-01-01",
    }
]


class FakeWorkflow:
    def __init__(self):
        self.states: list[dict] = []

    def invoke(self, state):
        self.states.append(state)
        return {
            "report": "# API Report\n\nGenerated via injected agents.",
            "completed_agents": [
                "read_portfolio_agent",
                "search_agent",
                "doc_writer_agent",
            ],
            "portfolio_analysis": {"total_invested": 100},
            "search_results": [{"title": "Source", "url": "https://example.com"}],
            "errors": [],
        }


def test_health_endpoint():
    with TestClient(app) as client:
        response = client.get("/api/health")
    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


def test_create_report_with_fake_agents():
    workflow = FakeWorkflow()
    app.dependency_overrides[get_workflow] = lambda: workflow
    try:
        with TestClient(app) as client:
            response = client.post(
                "/api/reports",
                data={"question": "Review risks"},
                files={
                    "portfolio": (
                        "portfolio.json",
                        json.dumps(VALID_PORTFOLIO),
                        "application/json",
                    )
                },
            )
    finally:
        app.dependency_overrides.clear()

    assert response.status_code == 200
    body = response.json()
    assert body["question"] == "Review risks"
    assert "# API Report" in body["report"]
    assert body["portfolio_analysis"]["total_invested"] == 100
    assert workflow.states[0]["request"] == "Review risks"


def test_create_report_rejects_invalid_uploaded_portfolio():
    workflow = FakeWorkflow()
    app.dependency_overrides[get_workflow] = lambda: workflow
    try:
        with TestClient(app) as client:
            response = client.post(
                "/api/reports",
                data={"question": "Review risks"},
                files={"portfolio": ("portfolio.json", "{}", "application/json")},
            )
    finally:
        app.dependency_overrides.clear()

    assert response.status_code == 422
    assert "Invalid portfolio JSON" in response.json()["detail"]
