# Kontext #1076: Ruhende Vorgängerin blockiert die Nacharbeit nach „nicht erreicht“

Teil von Epic #881. Stand: 4.53.1 (`9a385589`). Keine offenen PRs beim Start.

## Ablauf heute

1. Abnahme „nicht erreicht“: `dirigent_abnahme._nicht_erreicht` öffnet das Issue, setzt Status `nicht_erreicht` (zweites Mal `po`, dann kein Neustart) und merkt die Registrierungs-Freigabe vor (`dirigent_registrierung.vormerken`, #966).
2. Die alte Sitzung ruht mit offenem Fenster. Ohne Token steht sie in `dirigent._ist` unter `besetzt` (Nummer aus dem Bereichsnamen, `issue_ersatz`).
3. `dirigent._kandidaten` zählt `besetzt` als belegt (#938): kein Start, keine Meldung.

## Warum keiner der vorhandenen Wege greift

| Weg | Grund |
|-----|-------|
| `plan()` / `schliessen` | nur für `sitzungen` mit Token und geschlossenem Issue |
| `dirigent_fenster.lauf` (#1071) | schließt erst nach 600 s Ruhe **und** `status == closed`; die Abnahme öffnet hier nach ~5 min wieder, danach beginnt die Ruhe-Uhr bei jeder Prüfung neu |
| `dirigent_registrierung.lauf` (#966) | `_lebend` zählt `besetzt` mit: auch die Registrierung bleibt stehen, solange das Fenster offen ist (`claims` blockiert dann zusätzlich) |
| Stillstand-Meldung | greift nicht, weil andere Sitzungen des Vorhabens arbeiten |

Folge: Nur die Belegung nicht mehr zu zählen genügt vermutlich nicht, weil die Registrierung (`claims`) weiter blockiert. In Phase 2 am Code belegen.

## Geschwisterfall (nicht im Issue)

Trägt die alte Sitzung noch ein Token und steht auf `phase8_complete`, liefert `_sitzung_aktion` `None` (#891) und `belegt` enthält das Issue ebenfalls. Gleicher Stillstand; mit abdecken.

## Betroffene Dateien

- `core/hooks/dirigent_fenster.py`: Zuordnung `rechner|pane` → Aufgabe und vorsichtige Schließregel (Ruhe, kein Hintergrundlauf, keine Rückfrage, allein im Bereich, kein Sonderfenster)
- `core/hooks/dirigent_dienst.py`: `_auftrag_lauf`, `run`
- `core/hooks/dirigent_abnahme.py`: Status `nicht_erreicht`, Zeitpunkt `seit`
- `core/hooks/dirigent.py`: `_kandidaten` (Planung bleibt rein)
- `docs/dirigent.md`, `tests/` (neu), CHANGELOG, Version

## Verwandte Specs

- `docs/specs/modules/dirigent_fenster_ohne_workflow.md` (#1071): Schließregel 1–9, AC-9 „offene Aufgabe bleibt“ braucht die Ausnahme für „nach nicht erreicht“
- `docs/specs/fast/dirigent-doppelstart-938*.md`, `dirigent-verwaiste-registrierung-966.md`, `dirigent-epic-abnahme-916.md`

## Risiken

- Doppelstart (#938): arbeitende Sitzung, Hintergrundlauf oder offene Frage blockieren weiter.
- Eine Nacharbeitssitzung darf nicht selbst als „Vorgängerin“ geschlossen werden: Sie muss von Fenstern unterschieden werden, die schon vor dem Wiederöffnen da waren.
- Ein Fenster ohne Ablage-Eintrag (anderes Projekt, von Hand geöffnet) bleibt nach #1071 offen.

## Analysis

### Ursache (am Code bestätigt)

- Zwei Blockierer: `dirigent._kandidaten` zählt `besetzt` als belegt, und `dirigent_registrierung._lebend` ebenfalls, sodass die Registrierung der alten Sitzung am Issue stehen bleibt. Nur die Belegung zu ignorieren genügt nicht.
- Geschwisterfall (Token, `phase8_complete`) belegt genauso.
- Der Freigabe-Vermerk aus `_nicht_erreicht` verfällt nach 24 h; nach spätem Schließen muss neu vorgemerkt werden.

### Varianten

| Variante | Dateien | App-Zeilen (geschätzt) | Kippt | Risiko |
|---|---|---|---|---|
| A: Vorgängerin schließen, erkannt am Startzeitpunkt | 1 | ca. 35 | #1071 AC-9 / AC-17 (Ausnahme) | niedrig |
| A2: wie A, Pane-Schnappschuss beim Wiederöffnen | 2 | ca. 55 | wie A | Bestandseinträge ohne Schnappschuss |
| B: nur nicht mehr zählen, Fenster offen | 3–4 | ca. 80 | #938 | Doppelarbeit, zwei Fenster je Aufgabe |
| D: Befund in die alte Sitzung geben | 2–3 | ca. 60 | #915 (Nacharbeit als neuer Anlauf) | alter Kontext, teils ohne Token/Registrierung |

### Entscheidung: A (nur `core/hooks/dirigent_fenster.py`)

- Vorgängerin nur, wenn alles gilt: Abnahme-Status `nicht_erreicht`, `zustand.starts["rechner|pane"].ts < abnahmen[repo#n].seit` (strikt), Ablage-Eintrag gehört zu `repo#n`, Terminal passt. Lesefehler → nicht schließen.
- Gilt für Sitzungen ohne Token und für Token-Sitzungen des Issues in `phase8_complete`.
- Alle Schutzregeln aus #1071 (Ruhe, Hintergrundlauf, Rückfrage, allein im Bereich, Sonderfenster) unverändert.
- Nach dem Schließen `dirigent_registrierung.vormerken` erneut; die bestehende Kette gibt frei und startet.

### Tests

Ein Schließen → Registrierung frei → genau ein Start (tokenlos und `phase8_complete`); Gegenproben arbeitet / Hintergrundlauf / Frage / Wartevermerk / unlesbar; Nacharbeitssitzung (`ts >= seit`) bleibt offen; ohne Start-Eintrag oder anderes Terminal bleibt offen; Status `po`/`offen` bleibt offen; alter Vermerk wird erneuert; Schließen scheitert → kein Start, neuer Versuch.

### Offene Punkte für die Spec

- Endet die letzte Antwort der Vorgängerin mit Frage, blockiert sie weiter ohne Meldung (gewollt nach Soll; Meldung wäre eigenes Thema).
- Nach `po` + `abnahme neu` steht der Status auf `offen`, das alte Fenster blockiert erneut: in der Spec mit abdecken oder eigenes Issue.
- Startsperre nach zwei Starts in 60 min bleibt unverändert.
- Betriebsnachweis: Verhalten des Intake bei vorhandenem Zweig/Arbeitsordner der Vorgängerin mitprüfen.

### Korrektur in Phase 3 (ersetzt das Erkennungsmerkmal von A)

`zustand.starts` eignet sich nicht: Übergabe-Sitzungen (`handoff`) haben dort keinen Eintrag, Einträge verfallen nach 7 Tagen. Stattdessen merkt `fenster.json` je Eintrag `erstmals` (erster Zeitpunkt, zu dem das Fenster bekannt war). Vorgängerin: `erstmals <= abnahmen[repo#n].seit` (in `run` läuft der Schließlauf vor der Abnahme, derselbe Takt hat denselben Zeitwert).

### Nach der Auslieferung (Claude, nicht PO)

Schon vor der Auslieferung blockierte Aufgaben (z. B. #885) prüfen und deren altes, ruhendes Fenster selbst schließen; der Fix erfasst sie nicht.
