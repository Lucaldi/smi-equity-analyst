# SMI Equity Analyst – Multi-Agenten-System zur Unternehmensanalyse

**Projektbericht** · CAS Agentic AI & Deep Learning (FHNW) Luca Lüdi
Repository: `smi-equity-analyst` · Video: [Link einfügen]

## 1. Einsatz von GenAI

| Wofür | Werkzeug | Umfang und Kontrolle |
|---|---|---|
| Themenwahl, Scope, messbare Kriterien (H1–H5) | Vorschläge diskutiert, Entscheide selbst getroffen; mehrere Vorschläge verworfen (z. B. Fine-tuning, Streichung der PDF-Extraktion) |
| Code | Claude Code (VS Code) | Grossteil des Codes generiert, schrittweise nach meinen Vorgaben; jeder Schritt getestet, im `DEVLOG.md` protokolliert und committet |
| Labels des Sentiment-Testsets | Labels für 146 Headlines, durch Claude analysieren lassen und mit einer blinden Stichprobe (25 Headlines) kontrolliert|
| Laufzeit des Systems | OpenAI gpt-4o-mini (Agenten, Sentiment), gpt-4o (Judge) | Bestandteil des untersuchten Systems |
| Bericht | Gliederung und Entwurf auf Basis von `DEVLOG.md` und den Resultaten |

## 2. Problemstellung

Eine fundierte Aktienanalyse verbindet zwei Informationsquellen: Kennzahlen und die Nachrichtenlage, eigentlich auch die Risk-Analyse, aber das ist ausserhalb dieses Scopes. Ein einzelnes Sprachmodell kann beides lesen und ein Memo schreiben, neigt aber dazu, Zahlen selbst zu rechnen, zu runden oder zu erfinden, für eine Anlageentscheidung inakzeptabel.

Dieses Projekt untersucht, ob ein Multi-Agenten-System mit spezialisierten Agenten, deterministischen Tools und klarer Aufgabenteilung bessere Analysen liefert als ein einzelner LLM-Aufruf, und welche NLP-Methode sich für die Bewertung von Finanznews eignet.

**Leitfrage:** Liefert ein spezialisiertes Multi-Agenten-System faktentreuere und konsistentere Unternehmensanalysen von SMI-Titeln als ein einzelner LLM-Aufruf mit denselben Daten und welche NLP-Methode eignet sich am besten für das News-Sentiment?

**Motivation** Ich interessiere mich seit längerem für die Börse und Fundamentalanalyse. Im CAS wollte ich Agentic AI nicht an einem Spielbeispiel, sondern an einer realen, überprüfbaren Aufgabe anwenden. Die Aktienanalyse eignet sich dafür besonders. Sie verlangt das Zusammenspiel von strukturierten Zahlen und unstrukturiertem Text, und Fehler sind messbar, weil sich jede Zahl im Memo gegen die Quelle prüfen lässt. Die Beschränkung auf den SMI hält den Umfang im Rahmen und bringt typisch schweizerische Schwierigkeiten mit (verschiedene Rechnungslegungsstandards, Berichtswährungen CHF, USD und EUR, abweichende Geschäftsjahre, keine gesammelten Geschäftsberichte).

## 3. Scope

**In Scope**
- Universum: 20 SMI-Titel (Analyse lauffähig für alle, Evaluation auf 5 Titeln)
- Kennzahlen aus Geschäftsberichten (PDF, Docling) für 4 Titel, sonst `yfinance`
- News der letzten 90 Tage (yfinance und Tavily auf Qualitätsmedien, nur Englisch)
- Drei Agenten (Fundamental, News, Supervisor) in LangGraph
- Sentiment pro Headline: Vergleich FinBERT vs. OpenAI, ohne eigenes Training
- Evaluation mit fünf messbaren Kriterien (H1–H5), Betrieb lokal auf CPU

**Bewusst ausgeschlossen**
- Kursprognosen, Handelssignale, Backtesting: Ob ein Rating «richtig» ist, wird nicht geprüft
- Training oder Fine-tuning von Modellen
- Frontend, Datenbank, Halbjahresberichte
- Automatisches Auffinden der Geschäftsberichte (Links manuell in `config/ir_sources.yaml`)
- Nicht-englische News; Claude als Sentiment-Variante (Kosten)

## 4. Untersuchungsfragen und Kriterien

| # | Frage | Metrik | Ziel |
|---|---|---|---|
| H1 | Extrahiert der Fundamental-Agent die Kennzahlen korrekt aus den Geschäftsberichten? | Anteil Kennzahlen ≤ 2 % Abweichung zu yfinance | ≥ 90 % |
| H2 | Welches Modell bewertet News-Sentiment am besten? | Macro-F1 auf 146 eigenen SMI-Headlines | OpenAI ≥ FinBERT |
| H3 | Ist das MAS faktentreuer als ein Single-Agent? | Anteil belegter Zahlen im Memo | B > A |
| H4 | Liefert das System konsistente Urteile? | Gleiches Rating in 3 Läufen pro Titel | ≥ 80 % |
| H5 | Ist das System praxistauglich? | Laufzeit und Kosten pro Analyse | < 300 s, < 0.50 CHF |

Zusätzlich: Qualität der Memos mit LLM-as-a-Judge (1–5, ohne Zielwert).

## 5. Datenlage

### 5.1 Kennzahlen
- yfinance: Jahreszahlen (Erfolgsrechnung, Bilanz, Cashflow) und Marktdaten für alle 20 Titel. Kostenlos, aber Definitionen nicht dokumentiert (z. B. Capex inkl. immaterieller Anlagen) und teilweise lückenhaft.
- Geschäftsberichte (PDF): Nestlé (IFRS, CHF), Novartis (Form 20-F, IFRS, USD), ABB (US-GAAP, USD), Richemont (IFRS, EUR, Geschäftsjahr per 31.03.).

### 5.2 News
- yfinance-News plus Tavily auf einer festen Liste englischer Qualitätsmedien (Reuters, Bloomberg, FT u. a.)
- Probleme und Bereinigung: yfinance lieferte viele Headlines zu fremden Firmen (Givaudan: alle) und 28 % Simply-Wall-St.-Teaser → Relevanzfilter und Quellen-Ausschluss. Finnhub liefert keine Schweizer News.

### 5.3 Sentiment-Testset
- 146 Headlines zu allen 20 SMI-Titeln aus 33 Quellen (`nlp/label_smi_headlines.csv`)
- Verteilung: 44 positiv (30 %), 66 neutral (45 %), 36 negativ (25 %) → leichtes Ungleichgewicht, deshalb Macro-F1
- Labelregel (`nlp/LABELING.md`): «Wie wirkt die Meldung voraussichtlich auf den Kurs des genannten Titels?»
- Limitation: kleines Testset, nur Englisch

## 6. Lösungsansatz

### 6.1 Architektur

```
                 ┌────────────────────────┐
   Ticker ─────▶ │      Supervisor        │ ──▶ Investment Memo (JSON + Markdown)
                 │ Rating regelbasiert,   │
                 │ LLM begründet          │
                 └───────▲────────▲───────┘
                         │        │
              ┌──────────┴──┐  ┌──┴──────────┐
              │ Fundamental │  │    News     │     (parallel)
              └──────┬──────┘  └──────┬──────┘
   Tools: Geschäftsbericht (Docling),   News-Fetcher (yfinance, Tavily),
          yfinance, Multiples, Scores   Sentiment-Classifier
```

Alles, was rechenbar ist, rechnet Python. das LLM interpretiert und formuliert nur. LLMs sind bei Arithmetik unzuverlässig und nicht deterministisch.

- **Framework LangGraph:** typisierter State, Fundamental- und News-Agent laufen parallel, der Supervisor wartet auf beide. Fehler eines Agenten landen im State, der Supervisor arbeitet mit dem Rest.
- **Trace:** Jeder Knoten protokolliert Start, Tool- und LLM-Aufrufe, Ergebnis, Dauer und Kosten (Terminal mit `--trace`, JSON in `eval/results/traces/`).
- **Cache:** Docling-Ergebnisse und Sentiment-Vorhersagen als JSON → Wiederholungsläufe reproduzierbar und ohne Zusatzkosten.

### 6.2 Fundamental-Agent
1. Seiten der Konzernrechnung im PDF finden: Titel oben auf der Seite und Einheitenangabe (schliesst Inhaltsverzeichnis, Fliesstext und Kurzfassungen aus); bei schwierigen PDFs Seiten von Hand (`pages:`)
2. Nur diese Seiten mit Docling parsen. Begründung: Finanztabellen scheitern bei normalem Text-Chunking (RAG), Docling erkennt die Tabellenstruktur mit einem eigenen Modell, läuft lokal und kostenlos.
3. Mapping per Regex auf ein Standardschema (IFRS- und US-GAAP-Bezeichnungen)
4. PDF-Werte haben Vorrang, yfinance ist Fallback; Abweichung > 2 % wird geflaggt; Marktdaten in Berichtswährung umgerechnet
5. Multiples und Scores 0–10 pro Dimension (Profitabilität, Wachstum, Bilanz, Bewertung) regelbasiert (`tools/multiples.SCORE_RULES`)
6. Das LLM interpretiert eine einheitliche Faktentabelle

### 6.3 News-Agent und Sentiment-Modelle
Headlines abrufen und filtern, Sentiment pro Headline durch den Classifier, Score in Python aggregiert, das LLM fasst nur Themen zusammen.

| Variante | Modell | Begründung |
|---|---|---|
| V1 | FinBERT (`ProsusAI/finbert`) | Domänenspezifisches BERT (auf Finanztexten vortrainiert, auf Finanz-Sentiment fine-getuned); lokal, schnell, deterministisch, kostenlos |
| V2 | gpt-4o-mini Zero-shot | Grosses Generalmodell, versteht Kontext und Firmenbezug; kostet pro Aufruf |
| V3 | gpt-4o-mini Few-shot | Prüft, ob Beispiele im Prompt helfen |

Je 3 Läufe pro Variante, `temperature=0`.

### 6.4 Supervisor
- Rating regelbasiert: Gesamtscore ≥ 6.5 → Kaufen, ≤ 4 → Verkaufen, sonst Halten; Sentiment-Score ≥ +0.4 bzw. ≤ −0.4 verschiebt um eine Stufe
- Das LLM begründet das Rating in einer festen Gliederung (Zusammenfassung, Fundamentalsicht, Nachrichtenlage, Widersprüche, Risiken)
- Diese Regel wurde erst nach dem ersten Evaluationslauf eingeführt: Das LLM vergab zuvor für alle 30 Memos «Halten», auch bei Gesamtscore 8.3.

### 6.5 Evaluation
- Variante A: ein LLM-Aufruf mit denselben Rohdaten wie B im selben Lauf (Kennzahlen, Headlines), rechnet und bewertet selbst. Gleiche Memo-Gliederung wie B.
- Variante B: das MAS
- 5 Titel mit unterschiedlichem Profil: Nestlé (PDF, CHF), Novartis (USD), UBS (Bank, ohne PDF), ABB (US-GAAP), Richemont (EUR, Geschäftsjahr per März); je 3 Läufe pro Variante
- Faktencheck (`eval/fact_check.py`): jede Zahl im Memo gegen die in Python berechneten Werte, Toleranz gemäss Rundung im Memo
- Judge: gpt-4o (stärker als der Generator), blind zur Variante, Raster Vollständigkeit / Begründung / Struktur (1–5)

## 7. Resultate

### H1 – Extraktion aus Geschäftsberichten
41 von 49 Kennzahlen (84 %) ≤ 2 % Abweichung → Ziel 90 % verfehlt.

| Titel | ≤ 2 % / geprüft |
|---|---|
| Nestlé | 11 / 13 |
| Novartis | 9 / 12 |
| ABB | 11 / 12 |
| Richemont | 10 / 12 |

Alle 8 Abweichungen sind Definitionsunterschiede, keine Parse-Fehler (manuell anhand der Fundstelle im PDF geprüft):
- Finanzschulden ohne vs. mit Leasing (Novartis 5 %, ABB 9 %, Richemont 67 %)
- Capex nur Sachanlagen vs. inkl. immaterieller Anlagen (Nestlé: 4 527 + 384 = 4 911 Mio.; Novartis 60 %, Richemont 11 %)
- Net Sales vs. Total Revenues (Novartis 3.8 %)
- Flüssige Mittel mit vs. ohne gesperrte Mittel (Nestlé 7 %)

Docling: erster Lauf ca. 40 s pro Bericht, danach aus dem Cache ca. 1 s.

### H2 – Sentiment

| Variante | Macro-F1 | Accuracy | Konsistenz | Latenz / Headline | Kosten / Headline |
|---|---|---|---|---|---|
| V1 FinBERT | 0.747 | 0.740 | 100 % | 0.02 s | 0 |
| V2 OpenAI Zero-shot | 0.789 ± 0.004 | 0.772 | 98 % | 0.73 s | 0.00002 CHF |
| V3 OpenAI Few-shot | 0.760 ± 0.013 | 0.740 | 97 % | 0.68 s | 0.00004 CHF |

→ H2 erfüllt (V2 ≥ V1).

Fehlerbild (Confusion Matrices, `eval/results/sentiment/confusion_matrices.png`): Alle Varianten erkennen positive und negative Headlines gut (F1 negativ bis 0.93), scheitern aber an neutral → positiv (V1: 20, V2: 25, V3: 29 von 66 neutralen). FinBERT verwechselt zusätzlich neutral → negativ (11), die LLMs kaum (2).

### H3–H5 – Single-Agent vs. Multi-Agent

| Kriterium | A Single-Agent | B Multi-Agent | Ziel | |
|---|---|---|---|---|
| H3 Faktentreue | 94 % (68/72) | **100 %** (94/94) | B > A | ✅ |
| H4 Konsistenz | 80 % | 80 % | ≥ 80 % | ✅ |
| Qualität (Judge 1–5) | **4.16** | 3.98 | – | |
| H5 Laufzeit Ø / max | 12.3 / 22.4 s | 14.0 / 18.8 s | < 300 s | ✅ |
| H5 Kosten Ø | 0.0003 CHF | 0.0007 CHF | < 0.50 CHF | ✅ |
| LLM-Aufrufe / Tokens Ø | 1 / 1 295 | 3.2 / 3 313 | – | |

Ratings: B vergibt «Kaufen» für ABB und Novartis, A fast immer «Halten». Die Fehler von A sind selbst gerechnete oder gerundete Werte (z. B. ABB Umsatzwachstum «8.5 %»; in einem früheren Lauf UBS «37.5 %» statt 372.5 %).

Grafik: `eval/results/eval_comparison.png` · Beispiel-Memos: `eval/results/memos/` · Traces: `eval/results/traces/`

## 8. Diskussion

**H1 – Was misst die 2-%-Regel?** Das Ziel wurde verfehlt, aber nicht wegen schlechter Extraktion: yfinance ist keine Ground Truth, sondern eine weitere Quelle mit eigenen, undokumentierten Definitionen. Ich habe die Definitionen bewusst nicht an yfinance angepasst, um das Ziel nicht künstlich zu erreichen. Das Kriterium hätte gegen von Hand erfasste Werte aus dem Bericht gemessen werden müssen. Positiv: Der Agent liefert mit Fundstelle (Seite, Zeile) nachvollziehbare Zahlen, und die Abweichungsflags machen Definitionsunterschiede überhaupt erst sichtbar. Die Seitensuche bleibt fragil (Richemont nur mit manueller Seitenangabe); auf alle 20 Titel skaliert wäre pro Titel Handarbeit nötig.

**H2 – Kaum Unterschied, klare Abwägung.** Das LLM ist leicht besser, aber innerhalb der Unsicherheit. FinBERT ist rund 30× schneller, kostenlos und vollständig deterministisch. Für ein System, das Reproduzierbarkeit betont, spricht das für FinBERT. Der Kontextvorteil des LLM zeigt sich hier nicht messbar. Few-shot verschlechtert leicht: Die Beispiele verschieben die Grenze weiter Richtung positiv.
Die Schwäche neutral ↔ positiv liegt nicht nur bei den Modellen: Bei meiner blinden Kontrolle wichen 4 von 5 Fällen genau an dieser Grenze ab, und zwar in dieselbe Richtung (neutral → positiv). Die Klasse ist inhärent unscharf (Ist eine abgeschlossene Übernahme gut oder bereits eingepreist?). Mit 80 % menschlicher Übereinstimmung liegen die Modelle (74–77 % Accuracy) nahe an der erreichbaren Obergrenze dieses Testsets.

**H3 – Faktentreue ist eine Architekturfrage.** B ist zu fast 100 % faktentreu, weil das LLM keine Zahlen mehr rechnet, sondern sie aus der Faktentabelle übernimmt. Das bestätigt das Designprinzip. Einschränkung: Der Faktencheck prüft gegen dieselben Daten, die B erhält; er misst Treue zur Quelle, nicht die Richtigkeit der Quelle (siehe H1).

**Judge vs. Faktentreue.** Der Judge bewertet A besser, obwohl A Zahlen falsch rechnet. Ein LLM-Judge belohnt flüssigen, vollständig wirkenden Text, prüft aber keine Fakten. Zudem stammen Judge und Generator vom selben Anbieter (möglicher Self-Preference-Bias). Für Finanzanalysen ist ein LLM-Judge allein daher ungeeignet; er muss mit einem deterministischen Faktencheck kombiniert werden.

**H4 – Konsistenz ist nicht gleich Qualität.** Im ersten Lauf waren beide Varianten zu 100 % konsistent, weil das LLM immer «Halten» wählte – Zurückhaltung statt Trennschärfe. Nach Einführung des regelbasierten Ratings ist B trennschärfer (Kaufen bei hohem Score), und die verbleibende Schwankung (Richemont) kommt aus den Daten: Die News-Suche lieferte einmal 5 statt 4 Headlines, der Sentiment-Score sprang über die Schwelle. Bei wenigen Headlines ist der Score instabil. Ob «Kaufen» oder «Halten» richtig ist, bleibt offen, da Backtesting ausgeschlossen war.

**H5 – Praxistauglich.** Unter 0.001 CHF und rund 15 s pro Analyse; das MAS kostet etwa doppelt so viel wie A, absolut vernachlässigbar.

**Generalisierbarkeit und Limitationen**
- 5 Titel × 3 Läufe sind eine kleine Stichprobe; Resultate sind Tendenzen, keine Beweise
- Nur englische News, keine SIX-Ad-hoc-Meldungen auf Deutsch/Französisch
- Ein Generator-Modell (gpt-4o-mini); andere Modelle können sich anders verhalten
- Scores und Rating-Schwellen sind gesetzt, nicht empirisch kalibriert
- Keine Aussage über Anlageerfolg

**Ausblick:** Ground Truth für H1 von Hand erfassen; grösseres, von Hand gelabeltes Testset mit deutschen und französischen Headlines; Gewichtung der Headlines nach Quelle und Aktualität; Backtest der Ratings; Halbjahresberichte.

## 9. Reflexion

**Themenfindung.** Der Weg zum Thema war lang. Ich habe zuerst den Default-Datensatz (10kGNAD) angeschaut, dann eine Mail-Klassifikation für die Pensionskasse SBB erwogen und schliesslich Finanz-Sentiment und ein Multi-Agenten-System verglichen. Die PK-SBB-Idee scheiterte realistisch an Datenschutz und fehlenden Labels. Das hätte ich früher erkennen können. Den Ausschlag für das MAS gab, dass mich das Thema persönlich interessiert und dass Agentic AI im CAS den Schwerpunkt bildet. Rückblickend hat mich das Hin und Her rund drei Wochen gekostet.

**Scope und messbare Kriterien.** Die Rückmeldung von Joel, den Scope klar abzugrenzen und messbare Kriterien festzulegen, war entscheidend. Ohne H1–H5 wäre das Projekt eine Demo geblieben. Mit festen Zielwerten musste ich mich auch Ergebnissen stellen, die nicht meinen Erwartungen entsprachen (H1 verfehlt, Judge bevorzugt den Single-Agent). Ich habe gelernt, dass diese verpassten Ziele mehr aussagen als wenn alles reibungslos funktioniert hätte.

**Zeitmanagement.** Ich habe kontinuierlich daran gearbeitet, aber ehrlicherweise wurden auch viel im letzten Weekend umgesetzt. Ich bin folgendermassen vorgegangen: Zuerst ein Titel end-to-end, dann skalieren, nach jedem Schritt ein Commit. So gab es immer einen lauffähigen Stand. Für eine grössere Stichprobe und eine Ground Truth für H1 blieb keine Zeit. Bei einem nächsten Projekt würde ich den technischen Durchstich (ein Titel, alle Agenten) in der ersten Woche machen und die verbleibende Zeit für Evaluation und Verbesserungen nutzen.

**Was mich überrascht hat.**
- Das LLM vergab im ersten Lauf für alle 30 Memos «Halten», auch bei klar guten Kennzahlen. Hohe Konsistenz kann also schlicht Zurückhaltung sein. Erst das regelbasierte Rating machte das System trennschärfer.
- Der LLM-Judge bewertete die Variante mit den falschen Zahlen besser. Eine automatische Qualitätsbewertung ersetzt keine Faktenprüfung.
- yfinance ist keine Ground Truth. Alle Abweichungen in H1 waren Definitionsunterschiede, keine Lesefehler.
- Bei meinem eigenen Blind-Labeling lag ich genau dort daneben, wo auch die Modelle scheitern (neutral vs. positiv). Ein Teil des «Modellfehlers» ist Unschärfe der Aufgabe.

**Arbeit mit Claude Code.** Claude Code hat die Umsetzung stark beschleunigt. Meine Rolle verschob sich vom Programmieren zum Spezifizieren, Prüfen und Entscheiden: Architektur, Kriterien, welche Varianten verglichen werden, und wann ein Ergebnis plausibel ist. Gleichzeitig habe ich dadurch einzelne Codeteile weniger tief verstanden, als wenn ich sie selbst geschrieben hätte.

**Fachlicher Lernfortschritt.**
- Aufbau eines Agentensystems mit LangGraph: typisierter State, parallele Knoten, Fehlerbehandlung, Tracing
- Arbeitsteilung zwischen LLM und deterministischem Code: Das LLM interpretiert, Python rechnet. Das war der wirksamste Hebel für Faktentreue.
- Evaluation von Agenten: Faktencheck, Konsistenz, LLM-as-a-Judge und deren Grenzen

**Praxisbezug.** Die wichtigsten Erkenntnisse sind übertragbar, auch auf meine Arbeit bei der Pensionskasse SBB. Zahlen nie vom Sprachmodell rechnen lassen, jede Aussage auf eine Quelle zurückführen und Agenten mit messbaren Kriterien statt nach Eindruck beurteilen. Für den Einsatz in einem echten Analyseprozess fehlen vor allem eine geprüfte Datenbasis, mehrsprachige News und ein Backtest der Ratings.

## 10. Ausführung und Video

- Installation und Anwendung: `README.md`
- Analyse mit sichtbaren Agentenschritten: `python main.py --ticker NESN.SW --trace`
- Evaluation: `python -m eval.run_eval`, `python -m eval.h1_extraction`, `python -m nlp.compare_sentiment`
- Video: [Link einfügen] – zeigt einen Lauf mit Trace und das resultierende Memo
- Benötigt: `OPENAI_API_KEY` (optional `TAVILY_API_KEY`); Geschäftsberichte werden über die Links in `config/ir_sources.yaml` geladen, Richemont manuell (siehe README)

## Literatur
- Karpathy, A. (2019). *A Recipe for Training Neural Networks.*
- Lones, M. A. (2024). *How to avoid machine learning pitfalls: a guide for academic researchers.*
- Araci, D. (2019). *FinBERT: Financial Sentiment Analysis with Pre-trained Language Models.*
- Malo, P. et al. (2014). *Good debt or bad debt: Detecting semantic orientations in economic texts* (Financial PhraseBank).
- Zheng, L. et al. (2023). *Judging LLM-as-a-Judge with MT-Bench and Chatbot Arena.*
- Docling: Auer, C. et al. (2024). *Docling Technical Report.* IBM Research.
