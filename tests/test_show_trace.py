"""Tests für die Trace-Anzeige (offline, mit synthetischem Trace)."""
import json
import os

import pytest

from graph.show_trace import format_trace, format_value, latest_trace, main

TRACE = {
    "ticker": "NESN.SW",
    "started_at": "2026-11-29T21:04:38",
    "duration_s": 14.434,
    "usage": {"calls": 2, "cost_chf": 0.00049},
    "memo": {"rating": "Halten", "conviction": "mittel"},
    "errors": ["News-Agent: YFDataException: down"],
    "events": [
        {"t_s": 0.018, "node": "fundamental", "kind": "start"},
        {"t_s": 0.025, "node": "news", "kind": "start"},
        {"t_s": 0.886, "node": "news", "kind": "error", "error": "YFDataException('down')"},
        {"t_s": 0.887, "node": "news", "kind": "end", "duration_s": 0.862, "llm_calls": 0, "cost_chf": 0.0},
        {"t_s": 1.577, "node": "fundamental", "kind": "tool", "tool": "collect_kennzahlen",
         "args": ["GEHEIMES_ARGUMENT"], "result": {"fiscal_year": 2025}, "duration_s": 1.558},
        {"t_s": 1.578, "node": "fundamental", "kind": "tool", "tool": "score_dimensions",
         "args": [{}], "result": "{\"overall\": 4.3}", "duration_s": 0.0},
        {"t_s": 9.856, "node": "fundamental", "kind": "llm", "purpose": "Interpretation Kennzahlen",
         "model": "gpt-4o-mini", "tokens_in": 618, "tokens_out": 347, "latency_s": 8.28},
        {"t_s": 9.857, "node": "fundamental", "kind": "end", "duration_s": 9.84, "llm_calls": 1,
         "cost_chf": 0.00024},
        {"t_s": 9.86, "node": "supervisor", "kind": "start"},
        {"t_s": 9.86, "node": "supervisor", "kind": "tool", "tool": "compute_rating",
         "args": [4.3, None], "result": "Halten", "duration_s": 0.0},
        {"t_s": 14.42, "node": "supervisor", "kind": "result",
         "summary": {"rating": "Halten", "conviction": "mittel"}},
        {"t_s": 14.42, "node": "supervisor", "kind": "end", "duration_s": 4.564, "llm_calls": 0,
         "cost_chf": 0.0},
    ],
}


def test_agents_grouped_in_fixed_order():
    out = format_trace(TRACE)
    assert out.index("Fundamental-Agent") < out.index("News-Agent") < out.index("Supervisor")


def test_agent_header_and_details():
    out = format_trace(TRACE)
    assert "Start 0.02 s · Dauer 9.84 s · 1 LLM-Aufruf · 0.00024 CHF" in out
    assert "Kennzahlen sammeln" in out and "fiscal_year: 2025" in out
    assert "overall: 4.3" in out                       # als JSON-Text gespeichertes Ergebnis
    assert "Interpretation Kennzahlen" in out and "618 in / 347 out Tokens" in out
    assert "Ergebnis rating: Halten, conviction: mittel" in out


def test_errors_shown_and_args_hidden():
    out = format_trace(TRACE)
    assert "News-Agent  [FEHLER]" in out and "YFDataException('down')" in out
    assert "Hinweise:" in out
    assert "GEHEIMES_ARGUMENT" not in out


def test_unfinished_agent():
    trace = {"ticker": "X", "events": [{"t_s": 0.1, "node": "news", "kind": "start"}]}
    assert "nicht abgeschlossen" in format_trace(trace)


def test_format_value():
    assert format_value({"a": {"b": 1}, "c": None}) == "a: {b: 1}, c: –"
    assert format_value("x" * 300).endswith("…")


def test_latest_trace_and_main(tmp_path, capsys):
    old, new = tmp_path / "A_old.json", tmp_path / "B_new.json"
    old.write_text(json.dumps({"ticker": "OLD", "events": []}), encoding="utf-8")
    new.write_text(json.dumps(TRACE), encoding="utf-8")
    os.utime(old, (1, 1))
    assert latest_trace(tmp_path) == new
    assert main([str(new)]) == 0
    assert "Trace NESN.SW" in capsys.readouterr().out


def test_latest_trace_empty_dir(tmp_path):
    with pytest.raises(FileNotFoundError):
        latest_trace(tmp_path)
