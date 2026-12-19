# Project Explanation

## Selected assignment option

This project implements **Option 1 — Investment Portfolio Management** from the
supplied assignment. The portfolio is supplied as JSON, the team researches current
market context, and the report writer produces the structured report requested by
the assignment.

## Roles and coordination

| Component | Role |
| --- | --- |
| `team_supervisor` | Selects one eligible specialist at a time and enforces the reader → researcher → writer order. |
| `read_portfolio_agent` | Validates the uploaded JSON and calculates cost-basis allocations and data-quality notes. |
| `search_agent` | Builds a query from the portfolio symbols/sectors and calls the LangChain Tavily tool. |
| `doc_writer_agent` | Uses Gemini to write the Markdown report from the supplied evidence. |
| FastAPI | Validates HTTP input, injects real or fake dependencies, and returns structured results. |
| Vanilla JS frontend | Sends the portfolio and question to the API and displays the workflow and report. |

Agents communicate through the typed `PortfolioAgentState`. The supervisor inspects
`completed_agents`, returns a structured `SupervisorDecision`, and LangGraph routes
the conditional edge to the selected specialist. Errors from the reader or searcher
are recorded in state rather than presented as verified evidence.

## Report outline

The report writer is instructed to use the assignment's sections:

1. Introduction on market landscape
2. Portfolio Overview
3. Investment Strategy
4. Performance Analysis
5. Recommendations
6. Conclusion
7. References

## API contract

`POST /api/reports` accepts multipart form fields:

- `question`: non-empty text.
- `portfolio`: the portfolio JSON file.

`GET /api/health` is a lightweight readiness check.

The production dependency `get_workflow()` builds real Gemini and Tavily clients and
fails with HTTP 503 if credentials are missing. Tests override that dependency with
fakes, so all HTTP behavior is exercised without network calls.

## Limitations

Cost-basis allocations are based on supplied purchase costs, not live valuations.
Search results may be incomplete; source URLs should be checked independently.
Nothing in this application executes trades or provides personalized advice.
