"""Command-line entry point for generating a report from local files."""

from __future__ import annotations

import argparse
from pathlib import Path

from portfolio_agents.config import Settings
from portfolio_agents.graph import build_graph, build_real_agents


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Generate a portfolio research report")
    parser.add_argument("--portfolio", required=True, help="Path to portfolio JSON")
    parser.add_argument("--question", required=True, help="Question for the research team")
    parser.add_argument("--output", help="Optional Markdown report destination")
    args = parser.parse_args(argv)

    model, supervisor_model, search_tool = build_real_agents(Settings.from_env())
    result = build_graph(model, supervisor_model, search_tool).invoke(
        {
            "request": args.question,
            "portfolio_path": args.portfolio,
            "completed_agents": [],
            "step_count": 0,
        }
    )
    report = result.get("report", "")
    if not report:
        for error in result.get("errors", []):
            print(error)
        print("The agent team could not produce a report.")
        return 1

    if args.output:
        output_path = Path(args.output)
        output_path.parent.mkdir(parents=True, exist_ok=True)
        output_path.write_text(report.rstrip() + "\n", encoding="utf-8")
        print(f"Report saved to {output_path}")
    else:
        print(report)
    return 0
