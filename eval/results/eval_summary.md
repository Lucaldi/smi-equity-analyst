# Evaluation Single-Agent (A) vs. Multi-Agent (B)

Titel: ABBN.SW, CFR.SW, NESN.SW, NOVN.SW, UBSG.SW · 3 Läufe pro Titel und Variante · Modell gpt-4o-mini

| Kriterium | A Single-Agent | B Multi-Agent | Ziel |
|---|---|---|---|
| H3 Faktentreue (belegte Zahlen) | 94% (68/72) | 100% (94/94) | B > A |
| H4 Konsistenz (gleiches Rating in allen Läufen) | 80% | 80% | ≥ 80 % |
| Qualität (Judge, 1–5) | 4.16 | 3.98 | – |
| – Vollständigkeit / Begründung / Struktur | 4.3 / 4.3 / 3.9 | 4.2 / 4.1 / 3.6 | – |
| H5 Laufzeit Ø / max [s] | 12.3 / 22.4 | 14.0 / 18.8 | < 300 s |
| H5 Kosten Ø / max [CHF] | 0.0003 / 0.0003 | 0.0007 / 0.0007 | < 0.50 CHF |
| LLM-Aufrufe Ø / Tokens Ø | 1.0 / 1295 | 3.2 / 3313 | – |

**H1 Extraktion Geschäftsbericht:** 41/49 Kennzahlen ≤ 2 % Abweichung zu yfinance (84%; Titel mit PDF: NESN.SW, NOVN.SW, ABBN.SW, CFR.SW; Ziel ≥ 90 %).

Laufzeit A = LLM-Aufruf + Datenbeschaffung (Kennzahlen, News) aus dem Trace von B im selben Lauf.
Judge-Kosten sind in den Kosten nicht enthalten.

## Ratings pro Titel

| Titel | A | B |
|---|---|---|
| ABBN.SW | {'Halten': 3} | {'Kaufen': 3} |
| CFR.SW | {'Halten': 3} | {'Halten': 2, 'Kaufen': 1} |
| NESN.SW | {'Halten': 3} | {'Halten': 3} |
| NOVN.SW | {'Halten': 3} | {'Kaufen': 3} |
| UBSG.SW | {'Halten': 2, 'Kaufen': 1} | {'Halten': 3} |

## Nicht belegte Zahlen (Beispiele)

- ABBN.SW Lauf 1 A: «8,5» in: …lide Profitabilität hinweist. Der Umsatz wuchs um 8,5% im Vergleich zum Vorjahr. Di…
- ABBN.SW Lauf 2 A: «8,5» in: …lide Profitabilität hinweist. Der Umsatz wuchs um 8,5% im Vergleich zum Vorjahr. Di…
- ABBN.SW Lauf 3 A: «8,5» in: …arke Profitabilität hinweist. Der Umsatz wuchs um 8,5% im Vergleich zum Vorjahr. Di… | «0,55» in: …dung ist moderat mit einer Verschuldungsquote von 0,55. Das Kurs-Gewinn-Verhältnis (…
