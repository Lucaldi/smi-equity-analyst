# SMI Equity Analyst – Multi-Agenten-System zur Unternehmensanalyse

Projektbericht · CAS Agentic AI & Deep Learning (FHNW) · Luca Lüdi
Repository: `smi-equity-analyst` · Video: [Video ansehen in Teams](https://teams.microsoft.com/l/meetingrecap?driveId=b%21K2Ju7Xo5K0mtKQJrU90ENHCtPBhQLlNCi0FaAfUgDGknEPDfGZIwQbSV9KMBRgdI&driveItemId=01UMSATEF7EXU6FHYDDZB27LFAQXEF5BYG&sitePath=https%3A%2F%2Ffhnw365-my.sharepoint.com%2F%3Av%3A%2Fg%2Fpersonal%2Fluca_luedi_students_fhnw_ch%2FIQC_JeninwMeQ6-soIXIXocGAbZoxQy3jRmR5Cu6_5etnkM&fileUrl=https%3A%2F%2Ffhnw365-my.sharepoint.com%2Fpersonal%2Fluca_luedi_students_fhnw_ch%2FDocuments%2FAufnahmen%2FBesprechung+mit+Luca+L%C3%BCdi+%28s%29-20261129_214550-Besprechungsaufzeichnung.mp4%3Fweb%3D1&threadId=19%3Ameeting_NDc0NjA3MWUtMTk2YS00YTI5LWJmNWQtMTYyOWM3YTM4MTk2%40thread.v2&organizerId=f1cb478e-647e-4f00-b94c-6cba0fbace1e&tenantId=9d1a5fc8-321e-4101-ae63-530730711ac2&callId=1d2b7f93-b402-4ec5-9e0c-985cf763b81b&threadType=Meeting&meetingType=MeetNow&subType=RecapSharingLink_RecapCore&recapType=RecordingAndTranscript)

## 1. Einsatz von GenAI

| Wofür | Werkzeug | Umfang und Kontrolle |
|---|---|---|
| Themenwahl, Scope, messbare Kriterien (H1–H5) | Claude (Chat) | Vorschläge diskutiert, Entscheide selbst getroffen; mehrere Vorschläge verworfen (z. B. Fine-tuning, Streichung der PDF-Extraktion) |
| Code | Claude Code (VS Code) | Grossteil des Codes generiert, schrittweise nach meinen Vorgaben; jeder Schritt getestet, im `DEVLOG.md` protokolliert und committet |
| Labelwerkzeug | Claude Code | `nlp/label_tool.py` generiert; die 146 Labels habe ich selbst von Hand gesetzt (siehe 5.3). Den Commit mit den Labels hat Claude Code erstellt, daher die Commit-Nachricht «Testset gelabelt (Claude)» |
| Laufzeit des Systems | OpenAI gpt-4o-mini (Agenten, Sentiment), gpt-4o (Judge) | Bestandteil des untersuchten Systems |
| Bericht | Claude | Gliederung und Entwurf auf Basis von `DEVLOG.md` und den Resultaten; von mir überarbeitet und ergänzt |

## 2. Problemstellung

Eine fundierte Aktienanalyse verbindet zwei Informationsquellen: Kennzahlen und die Nachrichtenlage, eigentlich auch die Risk-Analyse, aber das ist ausserhalb dieses Scopes. Ein einzelnes Sprachmodell kann beides lesen und ein Memo schreiben, neigt aber dazu, Zahlen selbst zu rechnen, zu runden oder zu erfinden, für eine Anlageentscheidung inakzeptabel.

Dieses Projekt untersucht, ob ein Multi-Agenten-System mit spezialisierten Agenten, deterministischen Tools und klarer Aufgabenteilung bessere Analysen liefert als ein einzelner LLM-Aufruf, und welche NLP-Methode sich für die Bewertung von Finanznews eignet.

Leitfrage: Liefert ein spezialisiertes Multi-Agenten-System faktentreuere und konsistentere Unternehmensanalysen von SMI-Titeln als ein einzelner LLM-Aufruf mit denselben Daten und welche NLP-Methode eignet sich am besten für das News-Sentiment?

Motivation: Ich interessiere mich seit längerem für die Börse und Fundamentalanalyse. Im CAS wollte ich Agentic AI nicht an einem Spielbeispiel, sondern an einer realen, überprüfbaren Aufgabe anwenden. Die Aktienanalyse eignet sich dafür besonders. Sie verlangt das Zusammenspiel von strukturierten Zahlen und unstrukturiertem Text, und Fehler sind messbar, weil sich jede Zahl im Memo gegen die Quelle prüfen lässt. Die Beschränkung auf den SMI hält den Umfang im Rahmen und bringt typisch schweizerische Schwierigkeiten mit (verschiedene Rechnungslegungsstandards, Berichtswährungen CHF, USD und EUR, abweichende Geschäftsjahre, keine gesammelten Geschäftsberichte).

## 3. Scope

In Scope
- Universum: 20 SMI-Titel (Analyse lauffähig für alle, Evaluation auf 5 Titeln)
- Kennzahlen aus Geschäftsberichten (PDF, Docling) für 4 Titel, sonst `yfinance`
- News der letzten 90 Tage (yfinance und Tavily auf Qualitätsmedien, nur Englisch)
- Drei Agenten (Fundamental, News, Supervisor) in LangGraph
- Sentiment pro Headline: Vergleich FinBERT vs. OpenAI, ohne eigenes Training
- Evaluation mit fünf messbaren Kriterien (H1–H5), Betrieb lokal auf CPU

Bewusst ausgeschlossen
- Kursprognosen, Handelssignale, Backtesting: Ob ein Rating «richtig» ist, wird nicht geprüft
- Training oder Fine-tuning von Modellen
- Frontend, Datenbank, Halbjahresberichte
- Automatisches Auffinden der Geschäftsberichte (Links manuell in `config/ir_sources.yaml`)
- Nicht-englische News; Claude als Sentiment-Variante (Kosten)

## 4. Untersuchungsfragen und Kriterien

| # | Frage | Metrik | Ziel |
|---|---|---|---|
| H1 | Extrahiert die PDF-Pipeline (Docling und Regex-Mapping, ohne LLM) die Kennzahlen korrekt aus den Geschäftsberichten? | Anteil Kennzahlen ≤ 2 % Abweichung zu yfinance | ≥ 90 % |
| H2 | Welches Modell bewertet News-Sentiment am besten? | Macro-F1 auf 146 SMI-Headlines | OpenAI ≥ FinBERT |
| H3 | Ist das MAS faktentreuer als ein Single-Agent? | Anteil belegter Zahlen im Memo | B > A |
| H4 | Liefert das System konsistente Urteile? | Gleiches Rating in 3 Läufen pro Titel | ≥ 80 % |
| H5 | Ist das System praxistauglich? | Laufzeit und Kosten pro Analyse | < 300 s, < 0.50 CHF |

Zusätzlich: Qualität der Memos mit LLM-as-a-Judge (1–5, ohne Zielwert).

## 5. Datenlage

### 5.1 Kennzahlen
- yfinance: Jahreszahlen (Erfolgsrechnung, Bilanz, Cashflow) und Marktdaten für alle 20 Titel. Kostenlos, aber Definitionen nicht dokumentiert (z. B. Capex inkl. immaterieller Anlagen) und teilweise lückenhaft.
- Geschäftsberichte (PDF): Nestlé (IFRS, CHF), Novartis (Form 20-F, IFRS, USD), ABB (US-GAAP, USD), Richemont (IFRS, EUR, Geschäftsjahr per 31.03.). UBS ohne PDF (Link liefert HTML, Bankbilanz mit anderer Struktur), deshalb nur yfinance.

### 5.2 News
- yfinance-News plus Tavily auf einer festen Liste englischer Qualitätsmedien (Reuters, Bloomberg, FT u. a.)
- Probleme und Bereinigung: yfinance lieferte viele Headlines zu fremden Firmen (Givaudan: alle) und 28 % Simply-Wall-St.-Teaser → Relevanzfilter und Quellen-Ausschluss. Finnhub liefert keine Schweizer News.

### 5.3 Sentiment-Testset
- 146 Headlines zu allen 20 SMI-Titeln aus 33 Quellen (`nlp/label_smi_headlines.csv`)
- Verteilung: 44 positiv (30 %), 66 neutral (45 %), 36 negativ (25 %) → leichtes Ungleichgewicht, deshalb Macro-F1
- Labelregel (`nlp/LABELING.md`): «Wie wirkt die Meldung voraussichtlich auf den Kurs des genannten Titels?»
- Entstehung der Labels: Alle 146 Headlines habe ich selbst von Hand mit dem Labelwerkzeug (`nlp/label_tool.py`) gemäss Labelregel gelabelt, ohne Vorschläge eines der verglichenen Modelle. Die Labels stammen damit von einer einzigen Person.
- Kontrolle der Selbstkonsistenz: Einen Tag später habe ich 25 zufällige Headlines ohne Einsicht in meine ersten Labels ein zweites Mal gelabelt (`label_tool --blind`, `nlp/label_check.csv`). Übereinstimmung: 20 von 25 (80 %, 95 %-Konfidenzintervall nach Wilson 61–91 %), Cohen's κ = 0.68. Das ist die Übereinstimmung von mir mit mir selbst (Intra-Rater), nicht zwischen zwei unabhängigen Labelern; die Übereinstimmung zwischen verschiedenen Personen wäre vermutlich tiefer.
- Richtung der 5 Abweichungen (erstes Label → zweites Label): 3× neutral → positiv, 1× neutral → negativ, 1× positiv → negativ. Im zweiten Durchgang war ich also eher bereit, eine Meldung als positiv zu werten.
- Warum nicht Financial PhraseBank? FinBERT wurde darauf trainiert; ein Test darauf wäre Data Leakage zugunsten von FinBERT.
- Limitationen: kleines Testset, nur Englisch, Labels von einer einzigen Person.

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

Alles, was rechenbar ist, rechnet Python, das LLM interpretiert und formuliert nur. LLMs sind bei Arithmetik unzuverlässig und nicht deterministisch.

- Framework LangGraph: typisierter State, Fundamental- und News-Agent laufen parallel, der Supervisor wartet auf beide. Fehler eines Agenten landen im State, der Supervisor arbeitet mit dem Rest.
- Trace: Jeder Knoten protokolliert Start, Tool- und LLM-Aufrufe, Ergebnis, Dauer und Kosten (Terminal mit `--trace`, JSON in `eval/results/traces/`).
- Cache: Docling-Ergebnisse und Sentiment-Vorhersagen als JSON → Wiederholungsläufe reproduzierbar und ohne Zusatzkosten.

Einordnung: Der Ablauf ist fest vorgegeben, die Tools werden immer aufgerufen, und das Rating ist regelbasiert. Das System ist damit eher ein agentischer Workflow mit LLM-Schritten als ein System autonomer Agenten, die selbst planen und Werkzeuge wählen. Das ist bewusst so gewählt: Für eine Finanzanalyse sind Nachvollziehbarkeit und Faktentreue wichtiger als Autonomie, und gerade die feste Struktur erklärt die gute Faktentreue (siehe Kapitel 8).

### 6.2 Fundamental-Agent
1. Seiten der Konzernrechnung im PDF finden: Titel oben auf der Seite und Einheitenangabe (schliesst Inhaltsverzeichnis, Fliesstext und Kurzfassungen aus); bei schwierigen PDFs Seiten von Hand (`pages:`)
2. Nur diese Seiten mit Docling parsen. Begründung: Finanztabellen scheitern bei normalem Text-Chunking (RAG), Docling erkennt die Tabellenstruktur mit einem eigenen Modell, läuft lokal und kostenlos.
3. Mapping per Regex auf ein Standardschema (IFRS- und US-GAAP-Bezeichnungen)
4. PDF-Werte haben Vorrang, yfinance ist Fallback; Abweichung > 2 % wird geflaggt; Marktdaten in Berichtswährung umgerechnet
5. Multiples und Scores 0–10 pro Dimension (Profitabilität, Wachstum, Bilanz, Bewertung) regelbasiert (`tools/multiples.SCORE_RULES`)
6. Das LLM interpretiert eine einheitliche Faktentabelle

Schritte 1–5 sind deterministisch; das LLM kommt erst in Schritt 6 zum Einsatz.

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
- Diese Regel wurde erst nach dem ersten Evaluationslauf eingeführt: Das LLM vergab zuvor für alle 30 Memos «Halten», auch bei Gesamtscore 8.3. Die Regel ist damit nach Sichtung der Resultate auf denselben 5 Titeln entstanden, auf denen sie anschliessend evaluiert wurde (Konsequenz siehe Kapitel 8, H4).

### 6.5 Evaluation
- Variante A: ein LLM-Aufruf mit denselben Rohdaten wie B im selben Lauf (Kennzahlen, Headlines), rechnet und bewertet selbst. Gleiche Memo-Gliederung wie B.
- Variante B: das MAS
- 5 Titel mit unterschiedlichem Profil: Nestlé (PDF, CHF), Novartis (USD), UBS (Bank, ohne PDF), ABB (US-GAAP), Richemont (EUR, Geschäftsjahr per März); je 3 Läufe pro Variante
- Faktencheck (`eval/fact_check.py`): jede Zahl im Memo gegen die in Python berechneten Werte, Toleranz gemäss Rundung im Memo
- Judge: gpt-4o (stärker als der Generator), blind zur Variante, Raster Vollständigkeit / Begründung / Struktur (1–5)
- A und B unterscheiden sich in zwei Punkten gleichzeitig: Aufteilung auf mehrere Agenten und deterministische Vorberechnung der Kennzahlen. Der Vergleich kann diese beiden Effekte nicht trennen (siehe Kapitel 8, H3).

## 7. Resultate

### H1 – Extraktion aus Geschäftsberichten
Strikt gemessen: 41 von 49 Kennzahlen (84 %) ≤ 2 % Abweichung → Ziel 90 % verfehlt.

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

Nachträglich, nach Abgleich der Definitionen (nicht vorab als Kriterium festgelegt): Werden diese 8 Fälle als korrekt extrahiert gezählt, ergeben sich 49 von 49 Kennzahlen. Die eigentliche Frage «Wird korrekt aus dem PDF gelesen?» ist damit für die 4 Berichte zu bejahen; das vorab definierte Kriterium bleibt verfehlt.

Docling: erster Lauf ca. 40 s pro Bericht, danach aus dem Cache ca. 1 s.

### H2 – Sentiment

| Variante | Macro-F1 | 95 %-KI (Bootstrap) | Accuracy | Konsistenz | Latenz / Headline | Kosten / Headline |
|---|---|---|---|---|---|---|
| V1 FinBERT | 0.747 | 0.68–0.82 | 0.740 | 100 % | 0.02 s | 0 |
| V2 OpenAI Zero-shot | 0.789 | 0.72–0.85 | 0.772 | 98 % | 0.73 s | 0.00002 CHF |
| V3 OpenAI Few-shot | 0.760 | 0.71–0.83 | 0.740 | 97 % | 0.68 s | 0.00004 CHF |

Macro-F1 als Mittel über 3 Läufe (Streuung zwischen den Läufen: V2 ± 0.004, V3 ± 0.013). Die Konfidenzintervalle beschreiben die Stichprobenunsicherheit des Testsets (5 000 Bootstrap-Stichproben über die 146 Headlines, Lauf 1).

Differenz V2 − V1: 95 %-Konfidenzintervall −0.04 bis +0.13; in 17 % der Bootstrap-Stichproben ist FinBERT gleich gut oder besser. H2 ist formal erfüllt (V2 ≥ V1), der Unterschied ist aber nicht belastbar.

Fehlerbild (Confusion Matrices, `eval/results/sentiment/confusion_matrices.png`): Alle Varianten erkennen positive und negative Headlines gut (F1 negativ bis 0.93), scheitern aber an neutral → positiv (V1: 20, V2: 25, V3: 29 von 66 neutralen). FinBERT verwechselt zusätzlich neutral → negativ (11), die LLMs kaum (2).

### H3–H5 – Single-Agent vs. Multi-Agent

| Kriterium | A Single-Agent | B Multi-Agent | Ziel | |
|---|---|---|---|---|
| H3 Faktentreue | 94 % (68/72) | 100 % (94/94) | B > A | ✅ |
| H4 Konsistenz | 80 % (4/5 Titel) | 80 % (4/5 Titel) | ≥ 80 % | ✅ |
| Qualität (Judge 1–5) | 4.16 | 3.98 | – | |
| H5 Laufzeit Ø / max | 12.3 / 22.4 s | 14.0 / 18.8 s | < 300 s | ✅ |
| H5 Kosten Ø | 0.0003 CHF | 0.0007 CHF | < 0.50 CHF | ✅ |
| LLM-Aufrufe / Tokens Ø | 1 / 1 295 | 3.2 / 3 313 | – | |

- H3: 4 von 72 gegen 0 von 94 nicht belegten Zahlen; exakter Fisher-Test einseitig p ≈ 0.03. Die Zahlen innerhalb eines Memos sind allerdings nicht unabhängig (ein Rechenfehler taucht oft mehrfach auf), der p-Wert ist deshalb eher zu optimistisch.
- H4: Bei 5 Titeln entscheidet ein einzelner Titel über Erfüllung oder Verfehlung des Ziels.
- Judge: Unterschied von 0.18 Punkten bei je 15 Memos, nicht signifikant (Wilcoxon, gepaart nach Titel und Lauf, p ≈ 0.19).
- H5: Laufzeiten mit warmem Docling-Cache gemessen. Ohne Cache kommen beim ersten Lauf rund 40 s pro Geschäftsbericht dazu; auch dann bleibt das Ziel klar erfüllt.

Ratings: B vergibt «Kaufen» für ABB und Novartis, A fast immer «Halten». Die Fehler von A sind selbst gerechnete oder gerundete Werte (z. B. ABB Umsatzwachstum «8.5 %»; in einem früheren Lauf UBS «37.5 %» statt 372.5 %).

Grafik: `eval/results/eval_comparison.png` · Beispiel-Memos: `eval/results/memos/` · Traces: `eval/results/traces/`

## 8. Diskussion

H1 – Was misst die 2-%-Regel? Das Ziel wurde verfehlt, aber nicht wegen schlechter Extraktion: yfinance ist keine Ground Truth, sondern eine weitere Quelle mit eigenen, undokumentierten Definitionen. Ich habe die Definitionen bewusst nicht an yfinance angepasst, um das Ziel nicht künstlich zu erreichen. Das Kriterium hätte gegen von Hand erfasste Werte aus dem Bericht gemessen werden müssen. Nach Abgleich der Definitionen sind alle 49 Werte korrekt gelesen; dieser Wert ist nachträglich und entsprechend gekennzeichnet. Positiv: Die Pipeline liefert mit Fundstelle (Seite, Zeile) nachvollziehbare Zahlen, und die Abweichungsflags machen Definitionsunterschiede überhaupt erst sichtbar. Die Seitensuche bleibt fragil (Richemont nur mit manueller Seitenangabe); auf alle 20 Titel skaliert wäre pro Titel Handarbeit nötig.

H2 – Kaum Unterschied, klare Abwägung. Das LLM ist leicht besser, aber die Konfidenzintervalle überlappen stark, und die Differenz ist nicht gesichert. FinBERT ist rund 36× schneller, kostenlos und vollständig deterministisch. Für ein System, das Reproduzierbarkeit betont, spricht das für FinBERT. Der Kontextvorteil des LLM zeigt sich hier nicht messbar. Few-shot verschlechtert leicht: Die Beispiele verschieben die Grenze weiter Richtung positiv.
Die Schwäche neutral ↔ positiv liegt nicht nur bei den Modellen: Bei meinem zweiten, blinden Durchgang betrafen 4 der 5 Abweichungen die Grenze zu neutral, 3 davon in dieselbe Richtung wie die Modelle (neutral → positiv). Die Klasse ist inhärent unscharf (Ist eine abgeschlossene Übernahme gut oder bereits eingepreist?). Meine Selbstkonsistenz (80 %, KI 61–91 %) liegt im selben Bereich wie die Accuracy der Modelle (74–77 %). Das deutet darauf hin, dass die Aufgabe selbst eine Unschärfe hat; mit 25 Headlines, einer einzigen labelnden Person und ohne zweiten unabhängigen Labeler lässt sich daraus aber keine belastbare Obergrenze ableiten. Da die Labels meine persönliche Einschätzung widerspiegeln, misst H2 zudem die Übereinstimmung der Modelle mit meinem Urteil, nicht mit einer objektiven Wahrheit.

H3 – Faktentreue ist eine Architekturfrage, aber welche? B ist zu 100 % faktentreu, weil das LLM keine Zahlen mehr rechnet, sondern sie aus der Faktentabelle übernimmt. Das bestätigt das Designprinzip. Da sich A und B aber gleichzeitig in der Aufteilung auf mehrere Agenten und in der deterministischen Vorberechnung unterscheiden, belegt H3 den Nutzen der deterministischen Tools, nicht die Aufteilung auf mehrere Agenten. Die Leitfrage wird damit nur indirekt beantwortet. Der saubere Test wäre eine Variante A': ein einzelner LLM-Aufruf, der dieselbe Faktentabelle bekommt. Weitere Einschränkung: Der Faktencheck prüft gegen dieselben Daten, die B erhält; er misst Treue zur Quelle, nicht die Richtigkeit der Quelle (siehe H1).

Judge vs. Faktentreue. Der Judge bewertet A tendenziell besser, obwohl A Zahlen falsch rechnet; der Unterschied ist bei 15 Memos pro Variante allerdings nicht signifikant. Bemerkenswert ist vor allem, dass die Rechenfehler von A im Judge-Score nicht sichtbar werden: Ein LLM-Judge bewertet flüssigen, vollständig wirkenden Text, prüft aber keine Fakten. Zudem stammen Judge und Generator vom selben Anbieter (möglicher Self-Preference-Bias). Für Finanzanalysen ist ein LLM-Judge allein daher ungeeignet; er muss mit einem deterministischen Faktencheck kombiniert werden.

H4 – Konsistenz ist nicht gleich Qualität. Im ersten Lauf waren beide Varianten zu 100 % konsistent, weil das LLM immer «Halten» wählte – Zurückhaltung statt Trennschärfe. Nach Einführung des regelbasierten Ratings ist B trennschärfer (Kaufen bei hohem Score), und die verbleibende Schwankung (Richemont) kommt aus den Daten: Die News-Suche lieferte einmal 5 statt 4 Headlines, der Sentiment-Score sprang über die Schwelle. Bei wenigen Headlines ist der Score instabil. Zwei Einschränkungen: Die Rating-Regel ist nach Sichtung der Resultate auf denselben 5 Titeln entstanden; H4 und die Ratings von B sind deshalb nicht unabhängig von diesen Titeln und müssten auf weiteren Titeln bestätigt werden. Und bei 5 Titeln entscheidet ein einzelner Titel über ✅ oder ❌. Ob «Kaufen» oder «Halten» richtig ist, bleibt offen, da Backtesting ausgeschlossen war.

H5 – Praxistauglich. Unter 0.001 CHF und rund 15 s pro Analyse (mit Cache); das MAS kostet etwa doppelt so viel wie A, absolut vernachlässigbar.

Generalisierbarkeit und Limitationen
- 5 Titel × 3 Läufe sind eine kleine Stichprobe; Resultate sind Tendenzen, keine Beweise
- Labels für H2 von einer einzigen Person, Kontrolle der Selbstkonsistenz nur mit 25 Headlines
- Vergleich A vs. B trennt Multi-Agent-Aufteilung und deterministische Tools nicht
- Rating-Regel auf denselben Titeln entstanden, auf denen sie evaluiert wurde
- Nur englische News, keine SIX-Ad-hoc-Meldungen auf Deutsch/Französisch
- Ein Generator-Modell (gpt-4o-mini); andere Modelle können sich anders verhalten
- Scores und Rating-Schwellen sind gesetzt, nicht empirisch kalibriert
- Keine Aussage über Anlageerfolg
- Die Qualität der News hängt stark von yfinance ab: Reuters und WSJ kommen fast nur über diese Quelle. Fällt yfinance aus (wie bei der Aufnahme des Videos), liefert Tavily vor allem Fachpresse und Investing.com. Investing.com ist in der Whitelist, ist aber eher ein Aggregator als ein Qualitätsmedium (19 % des Testsets).

Ausblick: Variante A' (Single-Agent mit Faktentabelle), um den Effekt der Agentenaufteilung zu isolieren; Evaluation auf weiteren SMI-Titeln, die nicht zur Entwicklung der Rating-Regel dienten; Ground Truth für H1 von Hand erfassen; grösseres, unabhängig von zwei Personen gelabeltes Testset mit deutschen und französischen Headlines; Gewichtung der Headlines nach Quelle und Aktualität; Backtest der Ratings; Halbjahresberichte.

## 9. Reflexion

Themenfindung. Der Weg zum Thema war lang. Ich habe zuerst den Default-Datensatz (10kGNAD) angeschaut, dann eine Mail-Klassifikation für die Pensionskasse SBB erwogen und schliesslich Finanz-Sentiment und ein Multi-Agenten-System verglichen. Die PK-SBB-Idee scheiterte realistisch an Datenschutz und fehlenden Labels. Das hätte ich früher erkennen können. Den Ausschlag für das MAS gab, dass mich das Thema persönlich interessiert und dass Agentic AI im CAS den Schwerpunkt bildet. Rückblickend hat mich das Hin und Her rund drei Wochen gekostet.

Scope und messbare Kriterien. Die Rückmeldung von Joel, den Scope klar abzugrenzen und messbare Kriterien festzulegen, war entscheidend. Ohne H1–H5 wäre das Projekt eine Demo geblieben. Mit festen Zielwerten musste ich mich auch Ergebnissen stellen, die nicht meinen Erwartungen entsprachen (H1 verfehlt, H2 nicht belastbar, der Judge erkennt die Rechenfehler nicht). Ich habe gelernt, dass diese verpassten Ziele mehr aussagen, als wenn alles reibungslos funktioniert hätte. Ebenso habe ich gelernt, wie schnell man aus kleinen Unterschieden zu viel herausliest: Erst mit Konfidenzintervallen und Tests wurde klar, welche Befunde tragen (H3) und welche nicht (H2, Judge).

Zeitmanagement. Ich habe kontinuierlich daran gearbeitet, aber ehrlicherweise wurde auch viel im letzten Wochenende umgesetzt. Ich bin folgendermassen vorgegangen: Zuerst ein Titel end-to-end, dann skalieren, nach jedem Schritt ein Commit. So gab es immer einen lauffähigen Stand. Für eine grössere Stichprobe, eine Variante A' und eine Ground Truth für H1 blieb keine Zeit. Bei einem nächsten Projekt würde ich den technischen Durchstich (ein Titel, alle Agenten) in der ersten Woche machen und die verbleibende Zeit für Evaluation und Verbesserungen nutzen.

Was mich überrascht hat.
- Das LLM vergab im ersten Lauf für alle 30 Memos «Halten», auch bei klar guten Kennzahlen. Hohe Konsistenz kann also schlicht Zurückhaltung sein. Erst das regelbasierte Rating machte das System trennschärfer.
- Der LLM-Judge gab der Variante mit den falschen Zahlen keine schlechtere Note, tendenziell sogar eine bessere. Eine automatische Qualitätsbewertung ersetzt keine Faktenprüfung.
- yfinance ist keine Ground Truth. Alle Abweichungen in H1 waren Definitionsunterschiede, keine Lesefehler.
- Beim zweiten, blinden Labeln wich ich genau dort von meinen eigenen ersten Labels ab, wo auch die Modelle scheitern (neutral vs. positiv). Ein Teil des «Modellfehlers» ist Unschärfe der Aufgabe.

Arbeit mit Claude Code. Claude Code hat die Umsetzung stark beschleunigt. Meine Rolle verschob sich vom Programmieren zum Spezifizieren, Prüfen und Entscheiden: Architektur, Kriterien, welche Varianten verglichen werden, und wann ein Ergebnis plausibel ist. Gleichzeitig habe ich dadurch einzelne Codeteile weniger tief verstanden, als wenn ich sie selbst geschrieben hätte. Das Labeln des Testsets habe ich bewusst selbst gemacht, damit die Ground Truth nicht von einem Sprachmodell stammt; das war aufwendig, hat mir aber gezeigt, wie unscharf die Grenze zwischen neutral und positiv ist.

Fachlicher Lernfortschritt.
- Aufbau eines Agentensystems mit LangGraph: typisierter State, parallele Knoten, Fehlerbehandlung, Tracing
- Arbeitsteilung zwischen LLM und deterministischem Code: Das LLM interpretiert, Python rechnet. Das war der wirksamste Hebel für Faktentreue.
- Evaluation von Agenten: Faktencheck, Konsistenz, LLM-as-a-Judge und deren Grenzen; saubere Versuchsanlage (nur eine Variable pro Vergleich ändern)
- Statistik für kleine Stichproben: Bootstrap-Konfidenzintervalle, exakter Fisher-Test, Cohen's Kappa

Praxisbezug. Die wichtigsten Erkenntnisse sind übertragbar, auch auf meine Arbeit bei der Pensionskasse SBB. Zahlen nie vom Sprachmodell rechnen lassen, jede Aussage auf eine Quelle zurückführen und Agenten mit messbaren Kriterien statt nach Eindruck beurteilen. Für den Einsatz in einem echten Analyseprozess fehlen vor allem eine geprüfte Datenbasis, mehrsprachige News und ein Backtest der Ratings.

## 10. Ausführung und Video

- Installation und Anwendung: `README.md`
- Analyse mit sichtbaren Agentenschritten: `python main.py --ticker NESN.SW --trace`
- Evaluation: `python -m eval.run_eval`, `python -m eval.h1_extraction`, `python -m nlp.compare_sentiment`
- Video: [Video ansehen in Teams](https://teams.microsoft.com/l/meetingrecap?driveId=b%21K2Ju7Xo5K0mtKQJrU90ENHCtPBhQLlNCi0FaAfUgDGknEPDfGZIwQbSV9KMBRgdI&driveItemId=01UMSATEF7EXU6FHYDDZB27LFAQXEF5BYG&sitePath=https%3A%2F%2Ffhnw365-my.sharepoint.com%2F%3Av%3A%2Fg%2Fpersonal%2Fluca_luedi_students_fhnw_ch%2FIQC_JeninwMeQ6-soIXIXocGAbZoxQy3jRmR5Cu6_5etnkM&fileUrl=https%3A%2F%2Ffhnw365-my.sharepoint.com%2Fpersonal%2Fluca_luedi_students_fhnw_ch%2FDocuments%2FAufnahmen%2FBesprechung+mit+Luca+L%C3%BCdi+%28s%29-20261129_214550-Besprechungsaufzeichnung.mp4%3Fweb%3D1&threadId=19%3Ameeting_NDc0NjA3MWUtMTk2YS00YTI5LWJmNWQtMTYyOWM3YTM4MTk2%40thread.v2&organizerId=f1cb478e-647e-4f00-b94c-6cba0fbace1e&tenantId=9d1a5fc8-321e-4101-ae63-530730711ac2&callId=1d2b7f93-b402-4ec5-9e0c-985cf763b81b&threadType=Meeting&meetingType=MeetNow&subType=RecapSharingLink_RecapCore&recapType=RecordingAndTranscript) – zeigt einen Lauf mit Trace und das resultierende Memo
- Benötigt: `OPENAI_API_KEY` (optional `TAVILY_API_KEY`); Geschäftsberichte werden über die Links in `config/ir_sources.yaml` geladen, Richemont manuell (siehe README)

## Literatur
- Karpathy, A. (2019). A Recipe for Training Neural Networks.
- Lones, M. A. (2024). How to avoid machine learning pitfalls: a guide for academic researchers.
- Araci, D. (2019). FinBERT: Financial Sentiment Analysis with Pre-trained Language Models.
- Malo, P. et al. (2014). Good debt or bad debt: Detecting semantic orientations in economic texts (Financial PhraseBank).
- Zheng, L. et al. (2023). Judging LLM-as-a-Judge with MT-Bench and Chatbot Arena.
- Auer, C. et al. (2024). Docling Technical Report. IBM Research.
