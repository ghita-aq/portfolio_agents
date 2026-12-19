from portfolio_agents.__main__ import main


def test_cli_prints_generated_report(monkeypatch, capsys, tmp_path):
    monkeypatch.setattr(
        "portfolio_agents.__main__.Settings.from_env",
        lambda: type("Settings", (), {})(),
    )
    monkeypatch.setattr(
        "portfolio_agents.__main__.build_real_agents",
        lambda _settings: ("model", "supervisor", "search"),
    )
    monkeypatch.setattr(
        "portfolio_agents.__main__.build_graph",
        lambda *_args: type(
            "Graph",
            (),
            {"invoke": lambda self, state: {"report": "# CLI Report"}},
        )(),
    )

    exit_code = main(["--portfolio", str(tmp_path / "p.json"), "--question", "Risk?"])

    assert exit_code == 0
    assert "# CLI Report" in capsys.readouterr().out


def test_cli_saves_report_to_requested_path(monkeypatch, tmp_path):
    monkeypatch.setattr(
        "portfolio_agents.__main__.Settings.from_env",
        lambda: type("Settings", (), {})(),
    )
    monkeypatch.setattr(
        "portfolio_agents.__main__.build_real_agents",
        lambda _settings: ("model", "supervisor", "search"),
    )
    monkeypatch.setattr(
        "portfolio_agents.__main__.build_graph",
        lambda *_args: type(
            "Graph",
            (),
            {"invoke": lambda self, state: {"report": "# Saved"}},
        )(),
    )
    output = tmp_path / "reports" / "report.md"

    exit_code = main(
        [
            "--portfolio",
            str(tmp_path / "p.json"),
            "--question",
            "Risk?",
            "--output",
            str(output),
        ]
    )

    assert exit_code == 0
    assert output.read_text(encoding="utf-8") == "# Saved\n"
