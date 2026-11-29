# Entwicklungsprotokoll

Ein Eintrag pro Schritt. Grundlage für die Kapitel «Lösungsansatz» und «Reflexion».

---

## Schritt 0 – Setup (23.11.2026)
- **Ziel:** Repo, Struktur, Entwicklungsumgebung (VS Code)
- **Entscheid:** Struktur gemäss SCOPE.md; Docling für PDF-Tabellen; Start mit einem Titel (Nestlé)
- **Ergebnis:** Repo auf GitHub angelegt (Initial commit), Grundstruktur mit Modul-Skeletten
  (`agents/`, `tools/`, `graph/`, `eval/`, `nlp/`), Config (`smi_tickers.yaml`, `ir_sources.yaml`),
  `.gitignore`, `.env.example`, `pytest.ini` und Config-Test. Sentiment-Plan überarbeitet:
  kein Training/Fine-tuning; Standard im News-Agent ist ein LLM via API (OpenAI oder Claude,
  wählbar über `.env`). Vergleich für H2: V1 FinBERT (`ProsusAI/finbert`, nur Inferenz),
  V2 OpenAI Zero-shot, V3 Claude Zero-shot, V4 optional Few-shot. Testset: ca. 150 eigene
  SMI-Headlines statt Financial PhraseBank (FinBERT darauf trainiert → Data Leakage).
  Alles läuft lokal auf CPU; Docling-Ergebnisse und Sentiment-Vorhersagen als JSON-Cache in
  `data/cache/`. `nlp/train_sentiment.ipynb` (Colab) durch `nlp/compare_sentiment.py` ersetzt.
- **Probleme:** Ursprünglicher Plan (TF-IDF-Baseline, FinBERT fine-getuned auf Financial
  PhraseBank, Training in Colab) zu aufwendig für den Zeitrahmen und methodisch heikel
  (Testdaten = FinBERT-Trainingsdaten).

## Schritt 1 – News-Quellen und Sentiment-Testset (24.11.2026)
- **Ziel:** ca. 150 SMI-Headlines als Testset für H2, aus seriösen Quellen
- **Entscheid:** News aus yfinance (ohne Bewertungs-Blogs) plus Tavily auf einer festen Liste
  englischsprachiger Qualitätsmedien. Dieselbe Funktion (`tools/news_fetcher.fetch_news`) für
  News-Agent und Testset.
- **Ergebnis:** 146 Headlines aus 33 Quellen in `nlp/label_smi_headlines.csv`, alle 20 Titel
  vertreten. Labeling-Werkzeug `nlp/label_tool.py`, Richtlinie `nlp/LABELING.md`.
  8 Offline-Tests für den News-Fetcher.
- **Probleme:**
  - yfinance allein: viele Headlines zu fremden Firmen (z. B. bei Givaudan alle) und 28 %
    Simply-Wall-St.-Teaser. Gelöst mit Relevanzfilter und Quellen-Ausschluss.
  - Finnhub-Gratiszugang liefert keine Schweizer News (403), ADR-Kürzel nur Yahoo-Duplikate.
  - Tavily: Titel mit Quellen-Anhängseln, gekürzte Titel, Kursseiten statt Meldungen; Treffer
    schwanken zwischen Läufen. Gelöst mit Titelbereinigung und Duplikaterkennung; die CSV ist
    der massgebende Stand.

## Schritt 2 – Labels und Eingrenzung des Sentiment-Vergleichs (28.11.2026)
- **Ziel:** gelabeltes Testset für H2
- **Entscheid:** Claude wird aus Kostengründen nicht verglichen; H2 vergleicht FinBERT (V1) mit
  OpenAI Zero-shot (V2), optional OpenAI Few-shot (V3). Kriterium H2: V2 Macro-F1 ≥ V1.
- **Ergebnis:** 146/146 gelabelt: 44 positive, 66 neutral, 36 negative. Labeling-Werkzeug um
  Kontrollmodi erweitert (`--list`, `--review`, `--blind`).

## Schritt 3 – Sentiment-Classifier und Vergleich H2 (28.11.2026)
- **Ziel:** H2 messen: FinBERT (V1) vs. OpenAI Zero-shot (V2), optional Few-shot (V3)
- **Entscheid:** gemeinsame LLM-Schicht `tools/llm.py` (Tokens, Kosten, Latenz pro Aufruf),
  damit H2 und H5 dieselbe Kostenmessung nutzen. Cache pro Variante und Lauf in
  `data/cache/sentiment/`. Few-shot-Beispiele bewusst nicht aus dem Testset (kein Leakage).
  3 Läufe pro Variante für die Konsistenz, `temperature=0`.
- **Ergebnis:** Macro-F1 V1 0.747, V2 0.789 ± 0.004, V3 0.760 ± 0.013 → H2 erfüllt (V2 ≥ V1).
  Konsistenz V1 100 %, V2 98 %, V3 97 %. Latenz V1 0.02 s, V2 0.73 s pro Headline.
  Kosten V2 ca. 0.00002 CHF pro Headline. Resultate in `eval/results/sentiment/`.
- **Probleme:** Alle Varianten stufen neutrale Headlines oft als positiv ein (V2: 25 von 66).
  Few-shot verschlechtert leicht statt zu verbessern.

## Schritt 4 – Fundamental-Agent, News-Agent, Supervisor, Graph (28.11.2026)
- **Ziel:** `python main.py --ticker NESN.SW --trace` end-to-end
- **Entscheid:**
  - Geschäftsbericht: Seiten der Konzernrechnung per Titel oben auf der Seite und Einheitenangabe
    finden (schliesst das Inhaltsverzeichnis aus), nur diese Seiten mit Docling parsen (ohne OCR),
    Tabellen als JSON in `data/cache/docling/`. Mapping per Regex auf ein Standardschema, das auch
    `tools/kennzahlen.py` (yfinance) liefert. PDF-Werte haben Vorrang, Marktdaten aus yfinance.
  - Marktdaten werden in die Berichtswährung umgerechnet (viele SMI-Titel berichten in USD).
  - Scores 0–10 je Dimension regelbasiert in Python (`tools/multiples.SCORE_RULES`); das LLM
    interpretiert nur eine einheitliche Faktentabelle (`agents/facts.py`).
  - LangGraph: Fundamental- und News-Agent parallel, Supervisor wartet auf beide. Fehler eines
    Spezialisten landen in `errors`, der Supervisor arbeitet mit dem Rest.
  - Trace pro Knoten (Start, Tool-Aufrufe, LLM-Aufrufe, Ergebnis, Dauer, Kosten) im Terminal mit
    `--trace` und als JSON in `eval/results/traces/`.
- **Ergebnis:** Nestlé: 13 Kennzahlen aus dem PDF (S. 6, 8, 9, 10), 11/13 innerhalb 2 % von
  yfinance. Docling erstmals ca. 40 s, danach aus dem Cache ca. 1 s. Analyse 23 s, 16 LLM-Aufrufe,
  0.001 CHF, Rating «Halten». 14 Offline-Tests.
- **Probleme:**
  - Abweichungen PDF ↔ yfinance sind Definitionsunterschiede, keine Parse-Fehler: yfinance zählt
    beim Capex immaterielle Anlagen mit (4 527 + 384 = 4 911), bei den flüssigen Mitteln fehlen
    300 Mio. gesperrte Mittel.
  - LLM schreibt trotz Anweisung «ß» → im Memo deterministisch ersetzt.

## Schritt 5 – Evaluation Single- vs. Multi-Agent (28.11.2026)
- **Ziel:** H1, H3, H4, H5 und Qualität messen
- **Entscheid:**
  - 5 Titel mit unterschiedlichem Profil (Nestlé mit PDF, Novartis in USD, UBS als Bank, ABB,
    Richemont mit Geschäftsjahr per März), je 3 Läufe pro Variante.
  - Variante A bekommt pro Lauf dieselben Rohdaten wie B (Kennzahlen, Headlines), damit
    Unterschiede vom Systemaufbau kommen und nicht von schwankenden News-Treffern.
  - Faktencheck (`eval/fact_check.py`): jede Zahl im Memo gegen die in Python berechneten Werte,
    mit Toleranz gemäss der Rundung im Memo; nicht belegte Zahlen mit Kontext gespeichert.
  - LLM-as-a-Judge mit gpt-4o (stärker als der Generator), blind zur Variante.
- **Ergebnis:** Faktentreue A 83 % (45/54), B 100 % (68/68) → H3 erfüllt. Konsistenz A und B
  100 % → H4 erfüllt. Laufzeit B Ø 14 s, max 20 s; Kosten B Ø 0.0007 CHF → H5 erfüllt.
  Judge A 3.98, B 3.82 (B schwächer bei Struktur). H1 85 % (11/13, nur Nestlé) → knapp verfehlt.
- **Probleme:**
  - Erster Durchgang: Faktencheck kannte einfache Verhältniszahlen (Verschuldungsgrad in %,
    Schulden/Bilanzsumme) nicht und markierte drei korrekt gerechnete Werte von A als falsch.
    Ergänzt und Evaluation neu gestartet. Die verbleibenden 9 Fehler von A sind echte Rechen-
    bzw. Rundungsfehler (z. B. Novartis Wachstum 9.5 % statt 9.57 %, UBS 37.5 % statt 372.5 %).
  - Alle 30 Memos lauten «Halten», auch Novartis mit Gesamtscore 8.3: Das LLM deutet neutrale
    News (Score 0.0) als Unsicherheit und stuft trotz Regel im Prompt herunter. Die hohe
    Konsistenz ist deshalb teilweise Zurückhaltung des Modells, nicht Trennschärfe.

## Schritt 6 – Weitere Geschäftsberichte für H1 (28.11.2026)
- **Ziel:** H1 auf mehr als einen Titel stützen
- **Entscheid:**
  - Novartis (Form 20-F, IFRS), ABB (Financial Report, US-GAAP), Richemont (Geschäftsjahr per
    31.03.2026, EUR) ergänzt. UBS: Link führt auf eine HTML-Seite, kein PDF → nur yfinance.
  - Seitensuche: Titel ganz oben (≤ 100 Zeichen) und direkt danach die Einheit; schliesst
    Inhaltsverzeichnis, Fliesstext («the Company's Consolidated Balance Sheets») und
    Kurzfassungen («condensed») aus.
  - Richemont-PDF besteht aus Doppelseiten (Textebene enthält beide Hälften) → Seiten in
    `ir_sources.yaml` von Hand (`pages:`), PDF manuell heruntergeladen (`file:`).
  - Mapping um IFRS-/US-GAAP-Beschriftungen und Abschnittszeilen ohne eigenen Wert erweitert
    (EPS bei ABB/Richemont, Eigenkapital-Summenzeile bei Richemont).
  - Eigenes Skript `eval/h1_extraction.py` (ohne LLM).
- **Ergebnis:** 41/49 Kennzahlen ≤ 2 % (84 %) → H1-Ziel (90 %) verfehlt. Alle 8 Abweichungen
  sind Definitionsunterschiede zwischen Geschäftsbericht und yfinance: Finanzschulden ohne vs.
  mit Leasing (Novartis, ABB, Richemont), Capex nur Sachanlagen vs. inkl. immaterieller Anlagen
  (Nestlé, Novartis, Richemont), Net Sales vs. Total Revenues (Novartis), flüssige Mittel mit vs.
  ohne gesperrte Mittel (Nestlé). Keine Parse-Fehler gefunden.
- **Probleme:** Definitionen bewusst nicht an yfinance angepasst, um das Ziel nicht künstlich
  zu erreichen; das 2-%-Kriterium misst damit teilweise Definitionsunterschiede.

## Schritt 7 – Evaluation mit PDF-Daten wiederholt (29.11.2026)
- **Ziel:** Resultate H3–H5 auf den aktuellen Stand bringen (Novartis, ABB und Richemont nutzen
  neu Kennzahlen aus dem Geschäftsbericht statt aus yfinance)
- **Entscheid:** gleicher Aufbau wie Schritt 5 (5 Titel × 3 Läufe, Judge gpt-4o); alte Traces
  entfernt, damit Traces, Memos und Zusammenfassung zum selben Lauf gehören.
- **Ergebnis:** Faktentreue A 93 % (38/41), B 100 % (70/70) → H3 erfüllt. Konsistenz A 100 %,
  B 80 % → H4 knapp erfüllt (Novartis bei B: 2× Kaufen, 1× Halten; Overall-Score 8.3).
  Judge A 4.00, B 3.91. Laufzeit Ø A 14.8 s, B 15.2 s, Kosten Ø B 0.0007 CHF → H5 erfüllt.
- **Probleme:** Erstmals ein Kaufen-Rating (Novartis); die Schwankung zeigt, dass das Rating an
  der Schwelle vom LLM abhängt. Die Fehler von A sind seltener als im ersten Lauf, aber weiterhin
  selbst gerechnete Werte (z. B. Wachstum 8.5 % bei ABB).

## Schritt 8 – Rating regelbasiert, festere Memo-Gliederung (29.11.2026)
- **Ziel:** Schwächen von B aus Schritt 7 beheben: Rating schwankte durch das LLM (Novartis),
  Judge bewertete die Struktur tiefer (3.5) wegen Wiederholungen zwischen den Abschnitten.
- **Entscheid:**
  - `compute_rating` im Supervisor (Python): Gesamtscore ≥ 6.5 Kaufen, ≤ 4 Verkaufen, sonst
    Halten; Sentiment-Score ≥ +0.4 bzw. ≤ −0.4 verschiebt um eine Stufe. Das LLM begründet nur noch.
  - Gemeinsame Gliederung für A und B (gleiches Ausgabeformat): summary 2 Sätze, fundamental_view
    je ein Satz zu Profitabilität, Wachstum, Bilanz, Bewertung; keine Wiederholungen und Floskeln.
- **Ergebnis:** Faktentreue A 94 % (68/72), B 100 % (94/94) → H3 erfüllt. Konsistenz A und B je
  80 % → H4 erfüllt. Judge A 4.16, B 3.98 (Struktur A 3.9, B 3.6). B vergibt jetzt Kaufen für ABB
  und Novartis; A bleibt fast immer bei Halten.
- **Probleme:** Die verbleibende Schwankung von B (Richemont) kommt nicht vom Rating, sondern von
  den Daten: Die News-Suche lieferte in einem Lauf 5 statt 4 Headlines, der Sentiment-Score wechselte
  von −0.5 auf −0.2 und damit über die Schwelle. Bei wenigen Headlines ist der Score instabil.

## Schritt 9 – News-Ausfall abfangen, Trace-Anzeige (29.11.2026)
- **Ziel:** Ein Ausfall von Yahoo Finance soll den News-Agent nicht ganz stoppen; Traces sollen
  ohne Lesen des Roh-JSON nachvollziehbar sein.
- **Entscheid:**
  - `fetch_news` ruft yfinance und Tavily je einzeln mit Fehlerbehandlung auf. Fällt eine Quelle
    aus, wird mit der anderen weitergearbeitet. Liefert keine Quelle Meldungen und ist mindestens
    eine fehlgeschlagen, wird der Fehler weitergereicht, damit im Memo der Ausfall steht und nicht
    fälschlich «keine News gefunden».
  - `python -m graph.show_trace [Datei]` (ohne Argument der neueste Trace): gruppiert nach Agent,
    pro Agent Start, Dauer, LLM-Aufrufe und Kosten, darunter Tools mit verständlichem Namen und
    Ergebnis (ohne Argumente), LLM-Aufrufe mit Zweck und Tokens, Ergebnis und Fehler. Nur
    Standardbibliothek, läuft ab Python 3.11.
- **Ergebnis:** 7 neue Offline-Tests, insgesamt 28 Tests grün (auch unter Python 3.11 geprüft).
- **Probleme:** Im Lauf NESN.SW (21:04) meldete yfinance `YAHOO! FINANCE IS CURRENTLY DOWN!`;
  der News-Agent brach ab, das Memo entstand nur aus Fundamentaldaten. Kurz darauf lieferte
  dieselbe Abfrage wieder 20 Headlines, es war also eine kurze Störung des News-Endpunkts.
  Ohne `TAVILY_API_KEY` ist yfinance die einzige Quelle, dann hilft die Ausweichlogik nicht.
