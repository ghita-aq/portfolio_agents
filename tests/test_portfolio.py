import json

import pytest

from portfolio_agents.portfolio import analyze_portfolio, load_portfolio, parse_portfolio


VALID_POSITION = {
    "symbol": "AAA",
    "sector": "Technology",
    "quantity": 2,
    "purchase_price": 50,
    "total_invested": 100,
    "purchase_date": "2024-01-01",
}


def test_analyze_portfolio_calculates_cost_basis_allocations(tmp_path):
    path = tmp_path / "portfolio.json"
    path.write_text(
        json.dumps(
            [
                VALID_POSITION,
                {
                    **VALID_POSITION,
                    "symbol": "BBB",
                    "sector": "Healthcare",
                    "purchase_price": 100,
                },
            ]
        ),
        encoding="utf-8",
    )

    result = analyze_portfolio(load_portfolio(path))

    assert result["position_count"] == 2
    assert result["total_invested"] == 200
    assert result["sector_cost_basis_allocations_percent"] == {
        "Healthcare": 50.0,
        "Technology": 50.0,
    }
    assert "not current market values" in result["valuation_note"]


def test_analyze_portfolio_flags_inconsistent_purchase_costs():
    result = analyze_portfolio(parse_portfolio([{**VALID_POSITION, "total_invested": 200}]))

    assert result["data_quality_notes"]
    assert "AAA" in result["data_quality_notes"][0]


@pytest.mark.parametrize(
    "payload",
    [
        {},
        [],
        [{"symbol": "AAA"}],
        [{**VALID_POSITION, "quantity": -1}],
        [{**VALID_POSITION, "unexpected": True}],
    ],
)
def test_parse_portfolio_rejects_invalid_data(payload):
    with pytest.raises(ValueError):
        parse_portfolio(payload)


def test_load_portfolio_reports_unreadable_file(tmp_path):
    with pytest.raises(ValueError, match="Could not read portfolio JSON"):
        load_portfolio(tmp_path / "missing.json")
