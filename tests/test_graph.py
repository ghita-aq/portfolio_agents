import json

from portfolio_agents.graph import build_graph


class FakeSupervisor:
    def invoke(self, messages):
        prompt = json.loads(messages[-1].content)
        return {"next_agent": prompt["eligible_agents"][0]}


class FakeModel:
    def invoke(self, messages):
        return "# Portfolio Review\n\nReport generated from supplied evidence."


class FakeSearchTool:
    def __init__(self):
        self.queries: list[str] = []

    def invoke(self, arguments):
        self.queries.append(arguments["query"])
        return {
            "results": [
                {
                    "title": "Example market source",
                    "url": "https://example.com/market",
                    "content": "A sample research result.",
                    "score": 0.9,
                }
            ]
        }


def test_graph_runs_specialists_in_order_and_returns_report(tmp_path):
    portfolio_path = tmp_path / "portfolio.json"
    portfolio_path.write_text(
        json.dumps(
            [
                {
                    "symbol": "AAA",
                    "sector": "Technology",
                    "quantity": 2,
                    "purchase_price": 50,
                    "total_invested": 100,
                    "purchase_date": "2024-01-01",
                }
            ]
        ),
        encoding="utf-8",
    )
    search = FakeSearchTool()
    graph = build_graph(FakeModel(), FakeSupervisor(), search)

    result = graph.invoke(
        {
            "request": "Review the portfolio",
            "portfolio_path": str(portfolio_path),
            "completed_agents": [],
            "step_count": 0,
        }
    )

    assert result["completed_agents"] == [
        "read_portfolio_agent",
        "search_agent",
        "doc_writer_agent",
    ]
    assert result["portfolio_analysis"]["total_invested"] == 100
    assert search.queries and "AAA" in search.queries[0]
    assert "# Portfolio Review" in result["report"]


def test_graph_records_portfolio_errors_without_stopping(tmp_path):
    search = FakeSearchTool()
    graph = build_graph(FakeModel(), FakeSupervisor(), search)

    result = graph.invoke(
        {
            "request": "Review the portfolio",
            "portfolio_path": str(tmp_path / "missing.json"),
            "completed_agents": [],
            "step_count": 0,
        }
    )

    assert any("Portfolio reader" in error for error in result["errors"])
    assert result["report"]
