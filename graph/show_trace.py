"""Gespeicherten Trace übersichtlich anzeigen, gruppiert nach Agent.

Aufruf:
    python -m graph.show_trace [Datei]     # ohne Argument: neuester Trace in eval/results/traces/
"""
from __future__ import annotations

import json
import sys
from pathlib import Path
from typing import Any

# Nur Standardbibliothek: die Anzeige braucht weder LLM-Client noch API-Keys.
# Gleicher Ordner wie graph.trace.TRACE_DIR, aber unabhängig vom Arbeitsverzeichnis.
TRACE_DIR = Path(__file__).resolve().parent.parent / "eval" / "results" / "traces"

AGENT_NAMES = {
    "fundamental": "Fundamental-Agent",
    "news": "News-Agent",
    "supervisor": "Supervisor",
    "single": "Single-Agent",
}
AGENT_ORDER = list(AGENT_NAMES)

TOOL_NAMES = {
    "collect_kennzahlen": "Kennzahlen sammeln (Geschäftsbericht + yfinance)",
    "compute_multiples": "Kennzahlen und Multiples berechnen",
    "score_dimensions": "Scores pro Dimension berechnen",
    "fetch_news": "News abrufen und filtern",
    "classify_sentiment": "Sentiment pro Headline bestimmen",
    "compute_rating": "Rating regelbasiert bestimmen",
}

MAX_VALUE_LEN = 200   # einzelner Wert (z. B. LLM-Zusammenfassung) wird danach gekürzt
WRAP_WIDTH = 100      # längere Ergebnisse: eine Zeile pro Schlüssel


def latest_trace(directory: Path = TRACE_DIR) -> Path:
    """Neueste Trace-Datei (nach Änderungszeit); FileNotFoundError, wenn keine vorhanden."""
    files = sorted(directory.glob("*.json"), key=lambda p: p.stat().st_mtime)
    if not files:
        raise FileNotFoundError(f"Keine Traces in {directory}")
    return files[-1]


def load_trace(path: Path) -> dict:
    return json.loads(path.read_text(encoding="utf-8"))


def _parse(value: Any) -> Any:
    """Ergebnisse, die als JSON-Text gespeichert wurden, wieder in Objekte umwandeln."""
    if isinstance(value, str) and value[:1] in "{[":
        try:
            return json.loads(value)
        except ValueError:
            return value
    return value


def format_value(value: Any, limit: int = MAX_VALUE_LEN, nested: bool = False) -> str:
    """Kompakte, lesbare Darstellung: dict als «schlüssel: wert, …», Listen kommagetrennt."""
    value = _parse(value)
    if isinstance(value, dict):
        text = ", ".join(f"{k}: {format_value(v, limit, nested=True)}" for k, v in value.items())
        if nested:
            text = "{" + text + "}"
    elif isinstance(value, list):
        text = "[" + ", ".join(format_value(v, limit, nested=True) for v in value) + "]"
    elif value is None:
        text = "–"
    else:
        text = str(value)
    return text if len(text) <= limit else text[: limit - 1] + "…"


def format_lines(value: Any, width: int = WRAP_WIDTH) -> list[str]:
    """Kurze Ergebnisse auf einer Zeile, längere dicts mit einer Zeile pro Schlüssel."""
    value = _parse(value)
    inline = format_value(value)
    if isinstance(value, dict) and len(inline) > width:
        return [f"{k}: {format_value(v)}" for k, v in value.items()]
    return [inline]


def _plural(n: int, one: str, many: str) -> str:
    return f"{n} {one if n == 1 else many}"


def _group(events: list[dict]) -> dict[str, list[dict]]:
    groups: dict[str, list[dict]] = {}
    for event in events:
        groups.setdefault(event.get("node", "?"), []).append(event)
    known = [n for n in AGENT_ORDER if n in groups]
    return {n: groups[n] for n in known + [n for n in groups if n not in known]}


def format_agent(node: str, events: list[dict]) -> list[str]:
    start = next((e for e in events if e["kind"] == "start"), None)
    end = next((e for e in events if e["kind"] == "end"), None)
    head = [f"Start {start['t_s']:.2f} s" if start else "Start ?"]
    if end:
        head += [f"Dauer {end.get('duration_s', 0):.2f} s",
                 _plural(end.get("llm_calls", 0), "LLM-Aufruf", "LLM-Aufrufe"),
                 f"{end.get('cost_chf', 0):.5f} CHF"]
    else:
        head.append("nicht abgeschlossen")
    failed = any(e["kind"] == "error" for e in events)
    title = AGENT_NAMES.get(node, node) + ("  [FEHLER]" if failed else "")
    lines = [f"== {title} ".ljust(40, "=") + "  " + " · ".join(head)]

    for e in events:
        kind = e["kind"]
        if kind == "tool":
            name = TOOL_NAMES.get(e.get("tool", ""), e.get("tool", "?"))
            lines.append(f"  Tool     {name} ({e.get('duration_s', 0):.2f} s)")
            lines += [f"           -> {line}" for line in format_lines(e.get("result"))]
        elif kind == "llm":
            lines.append(f"  LLM      {e.get('purpose') or '?'} · {e.get('model', '?')} · "
                         f"{e.get('tokens_in', 0)} in / {e.get('tokens_out', 0)} out Tokens · "
                         f"{e.get('latency_s', 0):.2f} s")
        elif kind == "result":
            result = format_lines(e.get("summary"))
            lines.append(f"  Ergebnis {result[0]}")
            lines += [f"           {line}" for line in result[1:]]
        elif kind == "error":
            lines.append(f"  FEHLER   {e.get('error', '?')}")
    return lines


def format_trace(trace: dict, path: Path | None = None) -> str:
    events = trace.get("events", [])
    usage = trace.get("usage") or {}
    head = [trace.get("ticker", "?"), trace.get("started_at", "?"),
            f"{trace.get('duration_s', 0):.2f} s"]
    if usage:
        head += [_plural(usage.get("calls", 0), "LLM-Aufruf", "LLM-Aufrufe"),
                 f"{usage.get('cost_chf', 0):.5f} CHF"]
    lines = ["Trace " + " · ".join(head)]
    if path:
        lines.append(f"Datei: {path}")
    memo = trace.get("memo") or {}
    if memo.get("rating"):
        lines.append(f"Rating: {memo['rating']} · Überzeugung: {memo.get('conviction', '–')}")
    for node, node_events in _group(events).items():
        lines += ["", *format_agent(node, node_events)]
    if trace.get("errors"):
        lines += ["", "Hinweise:", *(f"  - {err}" for err in trace["errors"])]
    return "\n".join(lines)


def main(argv: list[str] | None = None) -> int:
    argv = sys.argv[1:] if argv is None else argv
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")   # Windows-Konsole
    try:
        path = Path(argv[0]) if argv else latest_trace()
        trace = load_trace(path)
    except (FileNotFoundError, ValueError) as exc:
        print(f"Fehler: {exc}", file=sys.stderr)
        return 1
    print(format_trace(trace, path))
    return 0


if __name__ == "__main__":
    sys.exit(main())
