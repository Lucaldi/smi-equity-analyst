"""Supervisor-Agent: führt die Teilanalysen zu einem Investment Memo zusammen."""
from __future__ import annotations

import json

from agents.facts import SCORE_LABELS, fact_table
from graph.state import AnalysisState
from graph.trace import get_tracer
from tools import llm

NODE = "supervisor"
RATINGS = ("Kaufen", "Halten", "Verkaufen")

# Regelbasiertes Rating (Python, nicht LLM): Gesamtscore 0–10 bestimmt die Stufe,
# eine klar positive/negative Nachrichtenlage verschiebt um eine Stufe.
BUY_SCORE, SELL_SCORE = 6.5, 4.0
NEWS_SHIFT = 0.4   # |Sentiment-Score| ab dem die Nachrichtenlage das Rating verschiebt

# Gemeinsame Gliederung für Supervisor und Single-Agent (gleiches Ausgabeformat für die Evaluation)
MEMO_FIELDS = """ "conviction": "hoch" | "mittel" | "tief",
 "summary": "2 Sätze: Rating und der wichtigste Grund dafür",
 "fundamental_view": "4 Sätze, je einer zu Profitabilität, Wachstum, Bilanz und Bewertung, jeweils mit Kennzahl",
 "news_view": "2 Sätze: Nachrichtenlage und die wichtigsten Themen",
 "conflicts": "1–2 Sätze: Widerspruch zwischen Fundamentaldaten und News und wie er gewichtet wird; sonst 'Keine wesentlichen Widersprüche.'",
 "risks": ["2–4 konkrete Risiken, je höchstens 12 Wörter"]"""
MEMO_SCHEMA = '{"rating": "Kaufen" | "Halten" | "Verkaufen",\n' + MEMO_FIELDS + "}"
MEMO_STYLE = """- Jeder Abschnitt bringt neue Information: keine Wiederholung zwischen summary und den übrigen
  Abschnitten, keine Floskeln («insgesamt», «es ist wichtig», «abwartende Haltung»).
- Kurze, sachliche Sätze."""

SYSTEM_PROMPT = f"""Du bist leitender Aktienanalyst und schreibst ein kurzes Investment Memo zu einem SMI-Titel.
Du bekommst die Ergebnisse zweier Spezialisten: Fundamentalanalyse (Faktentabelle mit regelbasierten
Scores 0–10 und Interpretation) und Newsanalyse (Sentiment-Score −1 bis +1, Themen).
Regeln:
- Verwende ausschliesslich Zahlen aus den Unterlagen, exakt wie angegeben. Rechne nichts neu.
- Werte mit 'n/a' sind nicht verfügbar: nicht nennen, nicht schätzen.
- Das Rating ist vorgegeben (regelbasiert aus Gesamtscore und Sentiment). Übernimm es und begründe es
  aus den Fakten; ändere es nicht.
{MEMO_STYLE}
- Deutsch (Schweizer Schreibweise, ss statt ß).
Antworte als JSON:
{{{MEMO_FIELDS}}}"""


def compute_rating(overall: float | None, sentiment: float | None) -> str | None:
    """Kaufen/Halten/Verkaufen aus Gesamtscore (0–10) und Sentiment-Score (−1 bis +1); ohne Score None."""
    if overall is None:
        return None
    level = 0 if overall >= BUY_SCORE else 2 if overall <= SELL_SCORE else 1   # Index in RATINGS
    if sentiment is not None and sentiment >= NEWS_SHIFT:
        level = max(level - 1, 0)
    elif sentiment is not None and sentiment <= -NEWS_SHIFT:
        level = min(level + 1, 2)
    return RATINGS[level]


def explain_rating(overall: float | None, sentiment: float | None) -> str:
    """Begründung von compute_rating in einem Satz (für Trace und Erklärung)."""
    if overall is None:
        return "Kein Gesamtscore verfügbar → kein Rating"
    if overall >= BUY_SCORE:
        base = f"Gesamtscore {overall} ≥ {BUY_SCORE} → Kaufen"
    elif overall <= SELL_SCORE:
        base = f"Gesamtscore {overall} ≤ {SELL_SCORE} → Verkaufen"
    else:
        base = f"Gesamtscore {overall} zwischen {SELL_SCORE} und {BUY_SCORE} → Halten"
    if sentiment is None:
        shift = "kein Sentiment → keine Verschiebung"
    elif abs(sentiment) >= NEWS_SHIFT:
        direction = "besser" if sentiment > 0 else "schlechter"
        shift = f"Sentiment {sentiment} ausserhalb ±{NEWS_SHIFT} → eine Stufe {direction}"
    else:
        shift = f"Sentiment {sentiment} innerhalb ±{NEWS_SHIFT} → keine Verschiebung"
    return f"{base}; {shift}"


def render_memo(memo: dict, state: AnalysisState) -> str:
    """Memo als Markdown (Terminal-Ausgabe und Datei)."""
    f, n = state.get("fundamental") or {}, state.get("news") or {}
    scores = f.get("scores") or {}
    lines = [
        f"# Investment Memo: {state.get('company')} ({state['ticker']})", "",
        f"**Rating:** {memo.get('rating', 'n/a')} · **Überzeugung:** {memo.get('conviction', 'n/a')}",
        f"*Rating regelbasiert: Gesamtscore ≥ {BUY_SCORE} Kaufen, ≤ {SELL_SCORE} Verkaufen; "
        f"Sentiment ≥ ±{NEWS_SHIFT} verschiebt um eine Stufe.*", "",
        memo.get("summary", ""), "",
        "## Fundamentaldaten", memo.get("fundamental_view", ""), "",
        "Scores: " + ", ".join(f"{SCORE_LABELS[k]} {scores.get(k, 'n/a')}" for k in SCORE_LABELS), "",
        "## News", memo.get("news_view", ""), "",
    ]
    if n:
        c = n.get("counts", {})
        lines.append(f"Sentiment-Score {n.get('sentiment_score')} ({c.get('positive', 0)} positiv, "
                     f"{c.get('neutral', 0)} neutral, {c.get('negative', 0)} negativ); "
                     f"Themen: {', '.join(n.get('themes', []))}")
        lines.append("")
    lines += ["## Widersprüche", memo.get("conflicts", ""), "", "## Risiken"]
    lines += [f"- {r}" for r in memo.get("risks", [])]
    if state.get("errors"):
        lines += ["", "## Hinweise", *[f"- {e}" for e in state["errors"]]]
    return ("\n".join(lines) + "\n").replace("ß", "ss")   # Schweizer Schreibweise


def _parse_memo(content: str, rating_required: bool = True) -> dict:
    try:
        memo = json.loads(content)
    except json.JSONDecodeError:
        return {"rating": None, "summary": content}
    if rating_required and memo.get("rating") not in RATINGS:
        memo["rating"] = None   # ungültiges Rating nicht raten
    return memo


def run_supervisor(state: AnalysisState) -> dict:
    """Synthetisiert Fundamental- und News-Ergebnis, löst Widersprüche auf und erstellt das Memo.

    Gibt {"memo": dict} zurück.
    """
    tracer = get_tracer()
    f, n = state.get("fundamental"), state.get("news")
    with tracer.node(NODE):
        overall = ((f or {}).get("scores") or {}).get("overall")
        sentiment = (n or {}).get("sentiment_score")
        rating = tracer.tool(NODE, "compute_rating", compute_rating, overall, sentiment,
                             summarize=lambda r: {"rating": r, "begründung": explain_rating(overall, sentiment)})
        parts = [f"Unternehmen: {state.get('company')} ({state['ticker']})",
                 f"Vorgegebenes Rating: {rating or 'nicht bestimmbar (kein Gesamtscore)'}"]
        if f:
            parts += ["## Fundamentalanalyse", fact_table(f["metrics"], f["multiples"], f["scores"]),
                      "Interpretation: " + json.dumps(f["rationale"], ensure_ascii=False)]
        else:
            parts.append("## Fundamentalanalyse\nnicht verfügbar")
        if n:
            parts += ["## Newsanalyse",
                      f"Sentiment-Score: {n['sentiment_score']} (Headlines: {n['counts']})",
                      f"Themen: {', '.join(n['themes'])}", f"Einschätzung: {n['rationale']}"]
        else:
            parts.append("## Newsanalyse\nnicht verfügbar")
        if state.get("errors"):
            parts.append("Hinweise: " + "; ".join(state["errors"]))

        response = llm.chat([{"role": "system", "content": SYSTEM_PROMPT},
                             {"role": "user", "content": "\n\n".join(parts)}], json_mode=True)
        tracer.llm_call(NODE, response, purpose="Memo")
        memo = _parse_memo(response.content, rating_required=False)
        memo["rating"] = rating   # Rating aus Python, nicht vom LLM
        tracer.result(NODE, {"rating": memo.get("rating"), "conviction": memo.get("conviction")})
    return {"memo": memo}
