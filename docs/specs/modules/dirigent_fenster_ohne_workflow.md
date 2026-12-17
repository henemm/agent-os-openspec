---
entity_id: dirigent_fenster_ohne_workflow
type: bugfix
created: 2026-12-17
updated: 2026-12-17
status: draft
version: "1.0"
workflow: fix-1071-fenster-ohne-workflow
tags: [dirigent, herdr]
---

# Dirigent schließt Fenster fertiger Aufgaben auch ohne Workflow-Token (#1071)

## Approval

- [ ] Approved

## Purpose

Der Dirigent-Dienst schließt das Fenster einer geschlossenen Aufgabe auch dann, wenn die Sitzung darin kein Token `issue`/`wf` (mehr) trägt: nie angelegt oder nach `phase8_complete` geräumt. Teil von Epic #1060.

Ursache: `dirigent._ist` führt solche Sitzungen nur unter `besetzt`, `plan()` erzeugt `schliessen` nur aus `sitzungen`, und `dirigent_po.verwaiste` schließt nur Fenster ohne laufendes Claude.

## Source

- **File:** `core/hooks/dirigent_fenster.py` (neu)
- **Identifier:** `def lauf`, `def merken`, `def zuordnung`

## Dependencies

| Entity | Type | Purpose |
|--------|------|---------|
| `dirigent_dienst` (`_starten`, `run`, `_lesen`, `_schreiben`, `_log`, `issue_status`, `eigener_rechner`, `auftrag_list`) | module | Aufruf, Ablage, Protokoll, Aufgabenstatus |
| `lage_uebersicht` (`collect_sessions`, `parse_agents`, `hintergrund_aus_text`, `_issue_of`) | module | Sitzungen aller Rechner, Bildschirm |
| `herdr_bridge.close_pane_workspace` | module | Fenster schließen |
| `dirigent_stoerung`, `dirigent_abnahme`, `dirigent_epic`, `dirigent_abschluss` (`offene_panes`) | module | Ausgenommene Fenster |
| `dirigent_rechner` (`laden`, `bekannte_holen`, `zusatz`) | module | Bekannte Rechner |
| #1061 (offen) | issue | Nutzt dieselbe Zuordnung (`zuordnung()`), baut keine zweite |
| #1046 | issue | Zuordnung anderer Arbeitsordner zum Projekt (in `collect_sessions`) |

## Scope

### Affected Files

| File | Change Type | Description |
|------|-------------|-------------|
| `core/hooks/dirigent_fenster.py` | CREATE | Ablage `fenster.json`, Schließlauf |
| `core/hooks/dirigent_dienst.py` | MODIFY | `_starten` merkt Fenster und Aufgabe; `run` ruft den Schließlauf |
| `core/hooks/lage_uebersicht.py` | MODIFY | `parse_agents` liefert `bereich`, `terminal`, `seq`; Bildschirm lesen mit "unlesbar"; Eingabezeile |
| `docs/dirigent.md` | MODIFY | Abschnitt zum Schließen |
| `tests/test_dirigent_fenster_1071.py` | CREATE | Tests zu allen AC |
| `CHANGELOG.md`, `.claude-plugin/plugin.json`, `CLAUDE.md` (Versionszeile) | MODIFY | Patch-Version |

### Estimated Changes

- Code-Dateien: 3 (dazu Doku, Test, Versionsangaben)
- App-Code: höchstens 250 Zeilen (erwartet 190 bis 220), LoC: +220/-10

## Implementation Details

### Schritt 1: Live-Prüfung vor jedem Code (eigenes Testfenster, erfundene Daten)

Geprüft wird nur ein selbst geöffnetes Testfenster, nie eine laufende Sitzung des PO. Ergebnis je Frage als Artefakt des Workflows festhalten.

| Frage | Positiv | Negativ: verbindliche Folge |
|---|---|---|
| E1: Erscheint ein nicht abgeschickter Entwurf in `pane read --source visible`? | Weiter wie unten | Umsetzung anhalten und dem Auftraggeber melden. Kein automatisches Schließen ausliefern, denn eine leer wirkende Eingabezeile beweist dann nichts. |
| E2: Sind Dialoge (Rückfrage, Berechtigung) von der normalen Eingabebox unterscheidbar? | Ein Dialog liefert bei `eingabe_aus_text` None | Dialogmerkmal zusätzlich erkennen. Ist das nicht möglich: wie E1 anhalten. |
| E3: Liefert `agent list` lokal und entfernt `terminal_id` und `state_change_seq`? | Weiter wie unten | Fenster eines Rechners ohne diese Werte bleiben offen (Regel unten, kein Ersatzverfahren). Befund melden. Fehlen sie auch lokal: anhalten. |

### Ablage `fenster.json` (Datenordner des Dienstes)

Schlüssel `rechner|pane`, Wert `repo`, `n`, `terminal`, `ruhe` (`seit`, `seq`, Prüfsumme der Eingabezeile). Der Text der Eingabezeile wird nicht gespeichert. Der lokale Rechner heißt im Schlüssel wie `eigener_rechner()`. Geschrieben wird nur innerhalb der Dienst-Sperre.

`zuordnung()` liefert diese Einträge zum Lesen; #1061 verwendet sie.

Einträge entstehen auf zwei Wegen:

1. `_starten`: nach erfolgreichem Start mit bekannter Pane (`merken`).
2. Rückfall im Schließlauf: tokenlose Sitzung, deren Bereichsname mit `#N` beginnt und deren Projekt der Dienst betreut oder betreut hat: Repo eines laufenden oder früheren Auftrags (samt Glieder). Diese Projektliste wird dauerhaft in `fenster.json` geführt; das Fenster muss nicht während eines Auftrags gesehen worden sein.

### Schließlauf

`run()` ruft `lauf(jetzt, auftraege)` vor dem frühen Ausstieg ohne Aufträge auf, unter derselben Sperre. Sitzungen kommen aus `collect_sessions(..., alle=...)` mit allen bekannten Rechnern. Ohne Einträge, Aufträge und bekannte Projekte entsteht keine Abfrage. `plan()` und `_sitzung_aktion` bleiben unverändert.

Pflege der Einträge:

- Rechner nicht erreichbar oder nicht abgefragt: Eintrag bleibt unverändert.
- Rechner erreichbar, Fenster nicht mehr in `agent list`: Eintrag entfernen.
- `terminal` weicht vom gemerkten Wert ab (Fensterkennung wiederverwendet): Eintrag entfernen, nichts schließen. Beim ersten Sehen wird der Wert übernommen.

### Schließregel

Geschlossen wird nur, wenn alle Bedingungen gelten. Bei jedem Zweifel, fehlenden Wert oder Fehler bleibt das Fenster offen, und die Ruhe-Uhr beginnt neu.

1. Eintrag vorhanden, Sitzung tokenlos (Sitzungen mit Token bleiben Sache von `plan()`).
2. Projekt der Sitzung gleich `repo` des Eintrags; der Bereichsname nennt keine andere Nummer.
3. `terminal_id`, `state_change_seq` und `workspace_id` vorhanden.
4. Genau eine Sitzung im Bereich (`rechner`, `workspace_id`), über alle Projekte gezählt.
5. Kein Frage-, Abnahme-, Epic- oder Abschlussfenster, nicht das eigene. Ist eine dieser Listen nicht lesbar, schließt der Lauf nichts.
6. Status `idle` oder `done`, keine Wartestelle (`wartet`, `wartet_bis`, `state` = `du`).
7. Bildschirm lesbar, Eingabebox erkannt, kein Hintergrundlauf, keine Rückfrage als Fließtext: keine Zeile `❗ Du:` in der letzten Antwort, und deren letzte Textzeile endet nicht mit `?`.
8. Seit 600 Sekunden ununterbrochen erfüllt, bei unveränderter Eingabezeile und unverändertem `state_change_seq`.
9. Erst jetzt Aufgabenstatus abfragen (`issue_status`): nur `closed` schließt. `open` oder Abfragefehler: Ruhe-Uhr neu.

Nach erfolgreichem Schließen: Eintrag entfernen, eine Protokollzeile. Scheitert das Schließen: Eintrag behalten, Protokollzeile, Exit 1, neuer Versuch im nächsten Lauf.

## Expected Behavior

- **Input:** Ablage, Sitzungen aller bekannten Rechner, Bildschirm, Aufgabenstatus.
- **Output:** `lauf` liefert False, wenn ein Schließen scheitert, sonst True; nie eine Ausnahme.
- **Side effects:** Schließt Arbeitsbereiche, schreibt `fenster.json` und `dirigent.log`.

## Known Limitations

- Ein liegengelassener, unveränderter Entwurf hält das Fenster nur 10 Minuten.
- Eine Rückfrage als Fließtext wird nur an `❗ Du:` oder einem Fragezeichen am Ende der letzten Antwort erkannt; anders formulierte Bitten nicht.
- Eingaben, die zwischen zwei Läufen begonnen und wieder gelöscht werden, sind nur über `state_change_seq` sichtbar.
- Rechner ohne `terminal_id`/`state_change_seq` werden nicht aufgeräumt.
- Von Hand geöffnete Fenster werden nur mit Bereichsname `#N` und nur in Projekten erfasst, für die der Dienst schon einen Auftrag hatte.
- Außerhalb dieses Fixes: Sitzungen mit Token werden bei geschlossener Aufgabe weiterhin sofort geschlossen (`_sitzung_aktion`), auch arbeitende.

## Definition of Done

Fertig ist diese Änderung, wenn:

- [ ] Jede Acceptance Criterion unten ist durch einen automatischen Test belegt
- [ ] Die Live-Prüfung E1 bis E3 ist dokumentiert
- [ ] Ein Testfenster ohne Workflow zu einer geschlossenen Aufgabe verschwindet nach der Ruhefrist von selbst
- [ ] Keine bestehende Funktion ist dabei kaputtgegangen (Regressionslauf grün)

## Acceptance Criteria

Alle Tests liegen in `tests/test_dirigent_fenster_1071.py`, mit Attrappen für herdr und `gh` und nur erfundenen Daten.

- **AC-1:** Given der Dienst hat ein Fenster für eine Aufgabe gestartet, die Sitzung trägt kein Token und die Aufgabe ist geschlossen / When die Sitzung 600 Sekunden ruht und der Lauf kommt / Then wird genau dieser Arbeitsbereich geschlossen, der Eintrag entfernt und eine Protokollzeile geschrieben.
  - Test: `tests/test_dirigent_fenster_1071.py::test_gestartetes_fenster_ohne_token_wird_geschlossen`
- **AC-2:** Given eine tokenlose Sitzung (auch nach `phase8_complete`) in einem Bereich namens `#41` eines Projekts mit laufendem oder früherem Auftrag (auch bei leerer Auftragsliste), ohne Starteintrag / When die Regel 600 Sekunden erfüllt und die Aufgabe geschlossen ist / Then wird das Fenster geschlossen.
  - Test: `tests/test_dirigent_fenster_1071.py::test_rueckfall_bereichsname`
- **AC-3:** Given ein Fenster wurde geschlossen / When weitere Läufe kommen / Then folgt kein zweiter Schließaufruf; scheitert das Schließen, endet der Lauf mit Exit 1 und der nächste versucht es erneut.
  - Test: `tests/test_dirigent_fenster_1071.py::test_genau_einmal_und_wiederholung_bei_fehler`
- **AC-4:** Given die Sitzung arbeitet (`working`), auch bei geschlossener Aufgabe / When der Lauf kommt / Then bleibt das Fenster offen und die 600 Sekunden beginnen danach neu.
  - Test: `tests/test_dirigent_fenster_1071.py::test_arbeitende_sitzung_bleibt`
- **AC-5:** Given die Sitzung ruht, aber ein Hintergrundlauf läuft / When der Lauf kommt / Then bleibt das Fenster offen.
  - Test: `tests/test_dirigent_fenster_1071.py::test_hintergrundlauf_bleibt`
- **AC-6:** Given eine offene Frage (`blocked`, Dialog ohne erkennbare Eingabebox, Wartevermerk, `state` = `du`, letzte Antwort mit `❗ Du:` oder mit Fragezeichen am Ende) / When der Lauf kommt, auch nach mehr als 600 Sekunden / Then bleibt das Fenster offen.
  - Test: `tests/test_dirigent_fenster_1071.py::test_offene_frage_bleibt`
- **AC-7:** Given der Bildschirm ist nicht lesbar / When der Lauf kommt / Then bleibt das Fenster offen; "unlesbar" gilt nie als "kein Hintergrundlauf".
  - Test: `tests/test_dirigent_fenster_1071.py::test_unlesbarer_bildschirm_bleibt`
- **AC-8:** Given der PO schreibt noch (Eingabezeile oder `state_change_seq` ändert sich während der Frist) / When 600 Sekunden seit Ruhebeginn um sind, aber nicht seit der letzten Änderung / Then bleibt das Fenster offen; die Frist zählt ab der letzten Änderung.
  - Test: `tests/test_dirigent_fenster_1071.py::test_po_schreibt_frist_neu`
- **AC-9:** Given die Aufgabe ist offen oder ihr Status nicht abfragbar / When die Ruhefrist um ist / Then bleibt das Fenster offen; vor Ablauf der Frist wird kein Status abgefragt.
  - Test: `tests/test_dirigent_fenster_1071.py::test_offene_aufgabe_bleibt`
- **AC-10:** Given zwei Sitzungen im selben Bereich / When die Aufgabe geschlossen ist und beide ruhen / Then wird nichts geschlossen.
  - Test: `tests/test_dirigent_fenster_1071.py::test_zwei_sitzungen_bleiben`
- **AC-11:** Given ein Bereich `#41` eines Projekts, für das der Dienst nie einen Auftrag hatte, ohne Eintrag, oder eine Sitzung, deren Projekt vom Eintrag abweicht / When der Lauf kommt / Then wird nichts geschlossen.
  - Test: `tests/test_dirigent_fenster_1071.py::test_fremdes_projekt_bleibt`
- **AC-12:** Given ein Frage-, Abnahme-, Epic-, Abschlussfenster oder das eigene, oder eine dieser Listen ist nicht lesbar / When der Lauf kommt / Then schließt dieser Weg es nicht.
  - Test: `tests/test_dirigent_fenster_1071.py::test_sonderfenster_ausgenommen`
- **AC-13:** Given die letzte Aufgabe ist erledigt und der Auftrag abgemeldet (Auftragsliste leer), ein Eintrag besteht noch / When `run` läuft und die Regel erfüllt ist / Then wird das Fenster geschlossen.
  - Test: `tests/test_dirigent_fenster_1071.py::test_schliesslauf_ohne_auftrag`
- **AC-14:** Given ein gemerktes Fenster ist verschwunden oder seine Kennung zeigt ein anderes `terminal` / When der Lauf kommt / Then wird der Eintrag entfernt und das neue Fenster nicht aufgrund des alten Eintrags geschlossen.
  - Test: `tests/test_dirigent_fenster_1071.py::test_wiederverwendete_kennung`
- **AC-15:** Given der Rechner eines Eintrags ist nicht erreichbar / When der Lauf kommt / Then bleibt der Eintrag erhalten und nichts wird geschlossen.
  - Test: `tests/test_dirigent_fenster_1071.py::test_rechner_nicht_erreichbar`
- **AC-16:** Given `terminal_id`, `state_change_seq` oder `workspace_id` fehlt / When der Lauf kommt, auch nach langer Ruhe / Then bleibt das Fenster offen.
  - Test: `tests/test_dirigent_fenster_1071.py::test_fehlende_werte_bleiben_offen`
- **AC-17:** Given eine Sitzung mit Token `issue` oder `wf` / When der Schließlauf kommt / Then tut er für sie nichts; das Verhalten von `plan()` ist unverändert.
  - Test: `tests/test_dirigent_fenster_1071.py::test_token_sitzung_unberuehrt`

## Test Plan

Automatische Tests (jeweils an eine AC oben gebunden):

- `pytest tests/test_dirigent_fenster_1071.py`
- Regression: alle `tests/test_dirigent*.py`, besonders Doppelstart (#938) und Fehlstart (#981)

`docs/dirigent.md` beschreibt, wann ein Fenster geschlossen wird und wann es offen bleibt, samt der ersten beiden Grenzen oben.

## Architektur-Entscheidung (ADR)

- **ADR-Nr.:** keine
- **Rationale:** Eine eigene Ablage mit eigenem Lauf folgt dem vorhandenen Muster des Dienstes (JSON-Ablage je Regel) und ist leicht rückbaubar. Verworfen: Erweitern von `starts` (Verfall nach 7 Tagen, Überschneidung mit `verwaiste`), nur Bereichsname (keine Zuordnung für #1061), Aufnahme in `ist["sitzungen"]` (schlösse auch arbeitende Sitzungen).

## Changelog

- 2026-12-17: Initial spec created
