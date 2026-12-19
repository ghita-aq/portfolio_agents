"""FastAPI interface for the portfolio research workflow."""

from __future__ import annotations

import json
import tempfile
from pathlib import Path
from typing import Any

from fastapi import Depends, FastAPI, File, HTTPException, UploadFile
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field
from starlette.concurrency import run_in_threadpool

from portfolio_agents.config import Settings
from portfolio_agents.graph import build_graph, build_real_agents
from portfolio_agents.portfolio import analyze_portfolio, parse_portfolio


class ReportResponse(BaseModel):
    """Result returned to the browser or any HTTP client."""

    question: str
    report: str
    completed_agents: list[str]
    portfolio_analysis: dict[str, Any]
    search_results: list[dict[str, Any]]
    errors: list[str] = Field(default_factory=list)


def get_workflow() -> Any:
    """Production dependency: requires real Gemini and Tavily credentials."""

    try:
        model, supervisor_model, search_tool = build_real_agents(Settings.from_env())
    except ValueError as error:
        raise HTTPException(status_code=503, detail=str(error)) from error
    return build_graph(model, supervisor_model, search_tool)


app = FastAPI(
    title="Portfolio Research API",
    version="0.1.0",
    description="LangGraph portfolio research with a FastAPI HTTP interface.",
)

@app.get("/api/health")
def health() -> dict[str, str]:
    return {"status": "ok"}


@app.post("/api/reports", response_model=ReportResponse)
async def create_report(
    question: str = File(min_length=1),
    portfolio: UploadFile = File(...),
    workflow: Any = Depends(get_workflow),
) -> ReportResponse:
    """Validate an uploaded portfolio, run the agent team, and return its report."""

    raw_content = await portfolio.read()
    try:
        positions = parse_portfolio(json.loads(raw_content.decode("utf-8")))
    except (UnicodeDecodeError, json.JSONDecodeError, ValueError) as error:
        raise HTTPException(status_code=422, detail=f"Invalid portfolio JSON: {error}") from error

    with tempfile.TemporaryDirectory() as directory:
        portfolio_path = Path(directory) / "portfolio.json"
        portfolio_path.write_text(json.dumps([p.model_dump(mode="json") for p in positions]), encoding="utf-8")
        state = await run_in_threadpool(
            workflow.invoke,
            {
                "request": question,
                "portfolio_path": str(portfolio_path),
                "completed_agents": [],
                "step_count": 0,
            },
        )

    report = state.get("report", "")
    if not report:
        raise HTTPException(
            status_code=502,
            detail={"message": "No report was produced", "errors": state.get("errors", [])},
        )
    return ReportResponse(
        question=question,
        report=report,
        completed_agents=state.get("completed_agents", []),
        portfolio_analysis=state.get("portfolio_analysis", analyze_portfolio(positions)),
        search_results=state.get("search_results", []),
        errors=state.get("errors", []),
    )


# Mount last so explicit API routes take precedence over the static frontend.
static_directory = Path(__file__).resolve().parent.parent.parent / "web"
if static_directory.is_dir():
    app.mount("/", StaticFiles(directory=static_directory, html=True), name="web")
