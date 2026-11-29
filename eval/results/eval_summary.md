# Evaluation Single-Agent (A) vs. Multi-Agent (B)

Titel: ABBN.SW, CFR.SW, NESN.SW, NOVN.SW, UBSG.SW · 3 Läufe pro Titel und Variante · Modell gpt-4o-mini

| Kriterium | A Single-Agent | B Multi-Agent | Ziel |
|---|---|---|---|
| H3 Faktentreue (belegte Zahlen) | 93% (38/41) | 100% (70/70) | B > A |
| H4 Konsistenz (gleiches Rating in allen Läufen) | 100% | 80% | ≥ 80 % |
| Qualität (Judge, 1–5) | 4.00 | 3.91 | – |
| – Vollständigkeit / Begründung / Struktur | 4.0 / 4.0 / 4.0 | 4.1 / 4.1 / 3.5 | – |
| H5 Laufzeit Ø / max [s] | 14.8 / 22.1 | 15.2 / 21.3 | < 300 s |
| H5 Kosten Ø / max [CHF] | 0.0003 / 0.0003 | 0.0007 / 0.0008 | < 0.50 CHF |
| LLM-Aufrufe Ø / Tokens Ø | 1.0 / 1200 | 3.9 / 3383 | – |

**H1 Extraktion Geschäftsbericht:** 41/49 Kennzahlen ≤ 2 % Abweichung zu yfinance (84%; Titel mit PDF: NESN.SW, NOVN.SW, ABBN.SW, CFR.SW; Ziel ≥ 90 %).

Laufzeit A = LLM-Aufruf + Datenbeschaffung (Kennzahlen, News) aus dem Trace von B im selben Lauf.
Judge-Kosten sind in den Kosten nicht enthalten.

## Ratings pro Titel

| Titel | A | B |
|---|---|---|
| ABBN.SW | {'Halten': 3} | {'Halten': 3} |
| CFR.SW | {'Halten': 3} | {'Halten': 3} |
| NESN.SW | {'Halten': 3} | {'Halten': 3} |
| NOVN.SW | {'Halten': 3} | {'Kaufen': 2, 'Halten': 1} |
| UBSG.SW | {'Halten': 3} | {'Halten': 3} |

## Nicht belegte Zahlen (Beispiele)

- ABBN.SW Lauf 1 A: «8,5» in: …22 Milliarden USD erzielt, was einem Wachstum von 8,5% im Vergleich zum Vorjahr ent…
- ABBN.SW Lauf 2 A: «8,5» in: …22 Milliarden USD erzielt, was einem Wachstum von 8,5% im Vergleich zum Vorjahr ent…
- ABBN.SW Lauf 3 A: «8,5» in: …22 Milliarden USD erzielt, was einem Wachstum von 8,5 % im Vergleich zum Vorjahr en…
