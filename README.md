# Portfolio Research Multi-Agent System

A step-by-step rebuild of Mini Project 3 from `project_3_AI Agents.pdf`. A LangGraph
supervisor coordinates a portfolio reader, a Tavily web researcher, and a Gemini
report writer. A FastAPI service exposes the workflow to a dependency-free vanilla
JavaScript frontend.

## Architecture

```text
Browser (web/index.html + web/app.js)
        |
        | POST /api/reports
        v
FastAPI (src/portfolio_agents/api.py)
        |
        v
LangGraph supervisor -> read_portfolio_agent
                     -> search_agent
                     -> doc_writer_agent
                     -> END
```

The portfolio analysis uses supplied purchase-cost totals. It does not fetch live
prices or claim to calculate current returns.

## Setup

Requires Python 3.11–3.13. Production use requires Google Gemini and Tavily API keys.

```powershell
py -3.11 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -e ".[test]"
Copy-Item .env.example .env
```

Edit `.env` and set `GOOGLE_API_KEY`, `TAVILY_API_KEY`, and optionally
`PORTFOLIO_MODEL` and `PORTFOLIO_SEARCH_RESULTS`. Never commit `.env`.

## Run the API and frontend

```powershell
python -m uvicorn portfolio_agents.api:app --reload
```

Open <http://127.0.0.1:8000/>, select `examples/portfolio.json`, enter a question,
and submit the form. Interactive API documentation is available at
<http://127.0.0.1:8000/docs>.

The API validates the upload before starting the agent team and returns:

- the generated Markdown report,
- the list of agents that completed,
- the deterministic portfolio analysis,
- the collected research sources,
- any non-fatal agent errors.

## Run the CLI

```powershell
python -m portfolio_agents --portfolio examples/portfolio.json --question "Review my portfolio's concentration and recent market risks" --output reports/portfolio-review.md
```

Omit `--output` to print the report to the console.

## Tests

```powershell
python -m pytest
```

Tests use injected fake models and search tools, so they need no credentials and
make no paid API calls. Coverage includes settings, portfolio validation, graph
routing, CLI behavior, FastAPI endpoints, and the served frontend.

## Development history

This repository was rebuilt from an empty root using small commits. Inspect the
chronological stages with:

```powershell
git log --reverse --oneline
```

## Responsible use

This is an educational research assistant, not a financial adviser. Verify source
links independently and do not treat AI-generated recommendations as personalized
financial advice.
