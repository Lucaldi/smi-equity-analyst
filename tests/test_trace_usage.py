"""Tests für LLM-Zählung pro Agent, Live-Anzeige und Rating-Begründung (offline)."""
import contextvars
import threading
from concurrent.futures import ThreadPoolExecutor

from agents.supervisor import explain_rating
from graph.show_trace import live_lines
from tools import llm


def _response():
    return llm.LLMResponse(content="{}", model="gpt-4o-mini", input_tokens=10, output_tokens=5, latency_s=0.1)


def test_usage_scope_counts_only_own_calls_in_parallel():
    """Parallele Agenten dürfen sich die LLM-Aufrufe nicht gegenseitig zurechnen."""
    results = {}

    def agent(name, n):
        with llm.usage_scope() as scope:
            with ThreadPoolExecutor(4) as pool:   # wie im Sentiment-Classifier
                futures = [pool.submit(contextvars.copy_context().run, llm.METER.add, _response())
                           for _ in range(n)]
                [f.result() for f in futures]
        results[name] = scope.calls

    threads = [threading.Thread(target=agent, args=a) for a in (("fundamental", 1), ("news", 14))]
    [t.start() for t in threads]
    [t.join() for t in threads]
    assert results == {"fundamental": 1, "news": 14}


def test_nested_scopes():
    with llm.usage_scope() as outer:
        llm.METER.add(_response())
        with llm.usage_scope() as inner:
            llm.METER.add(_response())
    assert (outer.calls, inner.calls) == (2, 1)


def test_live_lines():
    tool = live_lines({"t_s": 1.6, "node": "fundamental", "kind": "tool", "tool": "collect_kennzahlen",
                       "args": ["GEHEIMES_ARGUMENT"], "result": {"fiscal_year": 2025},
                       "duration_s": 1.558, "llm_calls": 0})
    assert tool[0] == "   1.60 s  Fundamental-Agent  Tool Kennzahlen sammeln (Geschäftsbericht + yfinance) (1.56 s)"
    assert tool[1].strip() == "-> fiscal_year: 2025"
    assert "GEHEIMES_ARGUMENT" not in "\n".join(tool)

    def text(event):
        return live_lines({"t_s": 0.0, "node": "news", **event})[0].split("News-Agent", 1)[1].strip()

    assert text({"kind": "start"}) == "▶ gestartet"
    assert text({"kind": "llm", "purpose": "Themen", "model": "gpt-4o-mini", "tokens_in": 706,
                 "tokens_out": 133, "latency_s": 2.3}) == "LLM Themen (gpt-4o-mini, 706 in / 133 out Tokens, 2.30 s)"
    assert text({"kind": "result", "summary": {"score": -0.15}}) == "Ergebnis score: -0.15"
    assert text({"kind": "error", "error": "X('down')"}) == "Fehler X('down')"
    assert text({"kind": "end", "duration_s": 16.159, "llm_calls": 15, "cost_chf": 0.0007}) == \
        "■ fertig (16.16 s, 15 LLM-Aufrufe, 0.00070 CHF)"


def test_explain_rating():
    assert explain_rating(4.3, -0.15) == ("Gesamtscore 4.3 zwischen 4.0 und 6.5 → Halten; "
                                          "Sentiment -0.15 innerhalb ±0.4 → keine Verschiebung")
    assert "eine Stufe schlechter" in explain_rating(7.0, -0.5)
    assert explain_rating(None, 0.1).startswith("Kein Gesamtscore")
