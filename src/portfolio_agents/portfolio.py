"""Portfolio parsing and deterministic cost-basis analysis."""

from __future__ import annotations

import json
from collections import defaultdict
from datetime import date
from pathlib import Path

from pydantic import BaseModel, ConfigDict, Field, ValidationError


class PortfolioPosition(BaseModel):
    """One validated portfolio position."""

    model_config = ConfigDict(extra="forbid")

    symbol: str = Field(min_length=1)
    sector: str = Field(min_length=1)
    quantity: float = Field(gt=0)
    purchase_price: float = Field(gt=0)
    total_invested: float = Field(gt=0)
    purchase_date: date


def parse_portfolio(raw_data: object) -> list[PortfolioPosition]:
    """Validate JSON-decoded portfolio data."""

    if not isinstance(raw_data, list) or not raw_data:
        raise ValueError("Portfolio JSON must be a non-empty array of positions")
    try:
        return [PortfolioPosition.model_validate(item) for item in raw_data]
    except ValidationError as error:
        raise ValueError(f"Portfolio contains invalid positions: {error}") from error


def load_portfolio(path: str | Path) -> list[PortfolioPosition]:
    """Read and validate a portfolio JSON file."""

    try:
        raw_data = json.loads(Path(path).read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as error:
        raise ValueError(f"Could not read portfolio JSON: {error}") from error
    return parse_portfolio(raw_data)


def analyze_portfolio(positions: list[PortfolioPosition]) -> dict[str, object]:
    """Summarize supplied purchase costs; this is not a live-market valuation."""

    total_invested = sum(position.total_invested for position in positions)
    if total_invested <= 0:  # Defensive guard for direct callers.
        raise ValueError("Total invested must be greater than zero")

    sector_totals: dict[str, float] = defaultdict(float)
    data_quality_notes: list[str] = []
    position_summaries: list[dict[str, object]] = []

    for position in positions:
        sector_totals[position.sector] += position.total_invested
        implied_cost = position.quantity * position.purchase_price
        tolerance = max(0.01, position.total_invested * 0.005)
        if abs(implied_cost - position.total_invested) > tolerance:
            data_quality_notes.append(
                f"{position.symbol}: quantity × purchase price differs from "
                "total_invested; the supplied total_invested value is used."
            )
        position_summaries.append(
            {
                **position.model_dump(mode="json"),
                "cost_basis_allocation_percent": round(
                    position.total_invested / total_invested * 100, 2
                ),
            }
        )

    return {
        "position_count": len(positions),
        "total_invested": round(total_invested, 2),
        "positions": position_summaries,
        "sector_cost_basis_allocations_percent": {
            sector: round(amount / total_invested * 100, 2)
            for sector, amount in sorted(sector_totals.items())
        },
        "data_quality_notes": data_quality_notes,
        "valuation_note": "Allocations use supplied purchase-cost totals, not current market values.",
    }
