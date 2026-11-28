"""H1: Extrahiert der Fundamental-Agent die Kennzahlen korrekt aus den Geschäftsberichten?

Für alle Titel mit Eintrag in config/ir_sources.yaml: Kennzahlen aus dem PDF (Docling) gegen
yfinance. Metrik: Anteil Kennzahlen mit Abweichung ≤ 2 %. Kein LLM beteiligt.

Aufruf:
    python -m eval.h1_extraction
Resultate: eval/results/h1_extraction.md und .csv
"""
from __future__ import annotations

import csv
from pathlib import Path

from main import _quiet
from tools import ir_reports
from tools.kennzahlen import collect_kennzahlen

RESULTS = Path("eval/results")


def main() -> None:
    _quiet()
    rows = []
    for ticker, source in ir_reports.load_sources().items():
        if not ir_reports.has_report(source):
            print(f"{ticker}: kein verwertbarer Eintrag, übersprungen")
            continue
        result = collect_kennzahlen(ticker)
        if not result["validation"]:
            print(f"{ticker}: Geschäftsbericht nicht verwertbar (siehe Warnung), übersprungen")
            continue
        sources = result["report"]["sources"]
        for key, v in result["validation"].items():
            rows.append({"ticker": ticker, "fiscal_year": source["fiscal_year"], "metric": key,
                         "report": v["report"], "yfinance": v["yfinance"],
                         "deviation": None if v["deviation"] is None else round(v["deviation"], 5),
                         "ok": v["ok"], "source": sources.get(key, "")})
        checked = [r for r in rows if r["ticker"] == ticker and r["ok"] is not None]
        print(f"{ticker}: {sum(r['ok'] for r in checked)}/{len(checked)} ≤ 2 %")

    RESULTS.mkdir(parents=True, exist_ok=True)
    with open(RESULTS / "h1_extraction.csv", "w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)

    checked = [r for r in rows if r["ok"] is not None]
    ok = sum(r["ok"] for r in checked)
    tickers = sorted({r["ticker"] for r in rows})
    lines = ["# H1 – Extraktion Geschäftsberichte vs. yfinance", "",
             f"**{ok}/{len(checked)} Kennzahlen ≤ 2 % Abweichung ({ok / len(checked):.0%}); Ziel ≥ 90 %.**", "",
             "| Titel | ≤ 2 % | geprüft | nur in einer Quelle |", "|---|---|---|---|"]
    for t in tickers:
        tr = [r for r in rows if r["ticker"] == t]
        tc = [r for r in tr if r["ok"] is not None]
        lines.append(f"| {t} | {sum(r['ok'] for r in tc)} | {len(tc)} | "
                     f"{', '.join(r['metric'] for r in tr if r['ok'] is None) or '–'} |")
    lines += ["", "## Abweichungen > 2 %", "", "| Titel | Kennzahl | PDF | yfinance | Abweichung | Fundstelle |",
              "|---|---|---|---|---|---|"]
    for r in checked:
        if not r["ok"]:
            lines.append(f"| {r['ticker']} | {r['metric']} | {r['report'] / 1e9:.3f} Mrd. | {r['yfinance'] / 1e9:.3f} Mrd. | "
                         f"{r['deviation']:.1%} | {r['source']} |")
    (RESULTS / "h1_extraction.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(f"Total {ok}/{len(checked)} → {RESULTS}/h1_extraction.md")


if __name__ == "__main__":
    main()
