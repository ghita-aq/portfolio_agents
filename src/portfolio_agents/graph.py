"""LangGraph supervisor workflow for the portfolio research team."""

from __future__ import annotations

import json
from typing import Any, Literal, TypedDict

from langchain_core.language_models.chat_models import BaseChatModel
from langchain_core.messages import HumanMessage, SystemMessage
from langgraph.graph import END, START, StateGraph
from pydantic import BaseModel

from portfolio_agents.config import Settings
from portfolio_agents.portfolio import analyze_portfolio, load_portfolio


class PortfolioAgentState(TypedDict, total=False):
    """State shared by the supervisor and specialist agents."""

    request: str
    portfolio_path: str
    completed_agents: list[str]
    next_agent: str
    step_count: int
    portfolio_analysis: dict[str, Any]
    search_results: list[dict[str, Any]]
    report: str
    errors: list[str]


class SupervisorDecision(BaseModel):
    """Structured decision returned by the supervisor model."""

    next_agent: Literal[
        "read_portfolio_agent",
        "search_agent",
        "doc_writer_agent",
        "finish",
    ]


def _response_text(response: Any) -> str:
    content = getattr(response, "content", response)
    if isinstance(content, str):
        return content
    if isinstance(content, list):
        return "\n".join(
            str(item.get("text", "")) if isinstance(item, dict) else str(item)
            for item in content
        )
    return str(content)


def _mark_complete(state: PortfolioAgentState, agent: str) -> dict[str, list[str]]:
    completed = list(state.get("completed_agents", []))
    if agent not in completed:
        completed.append(agent)
    return {"completed_agents": completed}


def _append_error(state: PortfolioAgentState, message: str) -> dict[str, list[str]]:
    errors = list(state.get("errors", []))
    errors.append(message)
    return {"errors": errors}


def build_real_agents(settings: Settings) -> tuple[Any, Any, Any]:
    """Create the real chat model, structured supervisor, and Tavily tool."""

    if not settings.google_api_key:
        raise ValueError("Set GOOGLE_API_KEY before starting the portfolio agents")
    if not settings.tavily_api_key:
        raise ValueError("Set TAVILY_API_KEY before starting the portfolio agents")

    from langchain_google_genai import ChatGoogleGenerativeAI
    from langchain_tavily import TavilySearch

    model = ChatGoogleGenerativeAI(
        model=settings.model,
        google_api_key=settings.google_api_key,
        temperature=0,
    )
    supervisor_model = model.with_structured_output(SupervisorDecision)
    search_tool = TavilySearch(
        tavily_api_key=settings.tavily_api_key,
        max_results=settings.search_results,
        topic="finance",
    )
    return model, supervisor_model, search_tool


def build_graph(
    model: Any,
    supervisor_model: Any,
    search_tool: Any,
) -> Any:
    """Compile the supervisor graph from injected agent dependencies."""

    def team_supervisor(state: PortfolioAgentState) -> dict[str, Any]:
        completed = set(state.get("completed_agents", []))
        eligible = []
        if "read_portfolio_agent" not in completed:
            eligible.append("read_portfolio_agent")
        elif "search_agent" not in completed:
            eligible.append("search_agent")
        elif "doc_writer_agent" not in completed:
            eligible.append("doc_writer_agent")

        if not eligible or state.get("step_count", 0) >= 6:
            return {"next_agent": "finish"}

        decision = supervisor_model.invoke(
            [
                SystemMessage(
                    content=(
                        "You coordinate a portfolio research team. Select exactly one "
                        "eligible specialist. The reader must run before research; the "
                        "writer runs after both. Do not do specialist work yourself."
                    )
                ),
                HumanMessage(
                    content=json.dumps(
                        {
                            "user_request": state.get("request", ""),
                            "completed_agents": sorted(completed),
                            "eligible_agents": eligible,
                        }
                    )
                ),
            ]
        )
        next_agent = getattr(decision, "next_agent", None)
        if isinstance(decision, dict):
            next_agent = decision.get("next_agent")
        if next_agent not in eligible:
            next_agent = eligible[0]
        return {
            "next_agent": next_agent,
            "step_count": state.get("step_count", 0) + 1,
        }

    def read_portfolio_agent(state: PortfolioAgentState) -> dict[str, Any]:
        try:
            positions = load_portfolio(state["portfolio_path"])
            updates: dict[str, Any] = {
                "portfolio_analysis": analyze_portfolio(positions),
                **_mark_complete(state, "read_portfolio_agent"),
            }
        except (KeyError, ValueError) as error:
            updates = {
                **_append_error(state, f"Portfolio reader: {error}"),
                **_mark_complete(state, "read_portfolio_agent"),
            }
        return updates

    def search_agent(state: PortfolioAgentState) -> dict[str, Any]:
        analysis = state.get("portfolio_analysis", {})
        symbols = sorted(
            position["symbol"] for position in analysis.get("positions", [])
        )
        sectors = sorted(analysis.get("sector_cost_basis_allocations_percent", {}))
        query = (
            "Recent financial news, market outlook, and material risks for "
            f"{', '.join(symbols) or 'the portfolio'}; sectors: "
            f"{', '.join(sectors) or 'unspecified'}. "
            f"User question: {state.get('request', '')}"
        )
        try:
            raw_results = search_tool.invoke({"query": query})
            if isinstance(raw_results, dict):
                raw_results = raw_results.get("results", [])
            if not isinstance(raw_results, list):
                raw_results = []
            results = [
                {
                    key: item.get(key)
                    for key in ("title", "url", "content", "score")
                    if item.get(key) is not None
                }
                for item in raw_results
                if isinstance(item, dict)
            ]
            return {"search_results": results, **_mark_complete(state, "search_agent")}
        except Exception as error:
            return {
                "search_results": [],
                **_append_error(state, f"Search agent: {error}"),
                **_mark_complete(state, "search_agent"),
            }

    def doc_writer_agent(state: PortfolioAgentState) -> dict[str, Any]:
        sources = state.get("search_results") or [{"note": "No web sources were retrieved."}]
        prompt = {
            "user_question": state.get("request", ""),
            "portfolio_analysis": state.get("portfolio_analysis", {}),
            "research_sources": sources,
            "team_errors": state.get("errors", []),
        }
        response = model.invoke(
            [
                SystemMessage(
                    content=(
                        "Write a concise, evidence-aware portfolio report in Markdown using "
                        "these exact headings: Introduction on market landscape, Portfolio "
                        "Overview, Investment Strategy, Performance Analysis, Recommendations, "
                        "Conclusion, References. Use only supplied facts, cite research URLs, "
                        "explain that cost-basis allocations are not live performance, and state "
                        "that this is educational information, not personalized advice."
                    )
                ),
                HumanMessage(content=json.dumps(prompt, ensure_ascii=False)),
            ]
        )
        return {
            "report": _response_text(response),
            **_mark_complete(state, "doc_writer_agent"),
        }

    workflow = StateGraph(PortfolioAgentState)
    workflow.add_node("team_supervisor", team_supervisor)
    workflow.add_node("read_portfolio_agent", read_portfolio_agent)
    workflow.add_node("search_agent", search_agent)
    workflow.add_node("doc_writer_agent", doc_writer_agent)
    workflow.add_edge(START, "team_supervisor")
    workflow.add_conditional_edges(
        "team_supervisor",
        lambda state: state.get("next_agent", "finish"),
        {
            "read_portfolio_agent": "read_portfolio_agent",
            "search_agent": "search_agent",
            "doc_writer_agent": "doc_writer_agent",
            "finish": END,
        },
    )
    for agent_name in ("read_portfolio_agent", "search_agent", "doc_writer_agent"):
        workflow.add_edge(agent_name, "team_supervisor")
    return workflow.compile()
