---
entity_id: dirigent_fenster_nacharbeit
type: bugfix
created: 2026-12-17
updated: 2026-12-17
status: draft
version: "1.0"
workflow: fix-1076-nacharbeit-nach-abnahme
tags: [dirigent, herdr, abnahme]
---

# Dirigent schließt die ruhende Vorgängerin nach „nicht erreicht“ (#1076)

## Approval

- [ ] Approved

## Purpose

Öffnet die Abnahme eine Aufgabe mit „nicht erreicht“ wieder, schließt der Dirigent-Dienst das ruhende Fenster der alten Sitzung, damit die Nacharbeit von selbst startet. Teil von Epic #881.

Ursache: Das alte Fenster zählt weiter als Belegung, sowohl in der Planung (`dirigent._kandidaten`) als auch bei der Freigabe der Registrierung (`dirigent_registrierung._lebend`). Kein vorhandener Weg schließt es, weil die Aufgabe wieder offen ist.

## Source

- **File:** `core/hooks/dirigent_fenster.py`
- **Identifier:** `def merken`, `def _lauf`, `def _rueckfall`, `def _pruefen`

## Dependencies

| Entity | Type | Purpose |
|--------|------|---------|
| `dirigent_fenster_ohne_workflow` (#1071) | spec | Schließregel; AC-9 und AC-17 erhalten hier eine benannte Ausnahme |
| `dirigent_abnahme` (`ablage`, `_nicht_erreicht`) | module | Status `nicht_erreicht` und Zeitpunkt `seit` je `repo#n` (nur lesen) |
| `dirigent_registrierung.vormerken` (#966) | module | Freigabe der alten Registrierung erneut vormerken |
| `dirigent` (`phase_schluessel`, `PHASE8`) | module | Fertige Sitzung mit Token erkennen |
| `lage_uebersicht` (`_issue_of`) | module | Aufgabennummer einer Sitzung mit Token |
| `dirigent_dienst` (`run`, `_lesen`, `_schreiben`, `_log`) | module | Aufruf und Ablage, unverändert |

## Scope

### Affected Files

| File | Change Type | Description |
|------|-------------|-------------|
| `core/hooks/dirigent_fenster.py` | MODIFY | Feld `erstmals`, Erkennung der Vorgängerin, Vermerk nach dem Schließen |
| `tests/test_dirigent_fenster_nacharbeit.py` | CREATE | Tests zu allen AC |
| `docs/dirigent.md` | MODIFY | Abschnitt „Fenster schließen“ ergänzen |
| `CHANGELOG.md` | MODIFY | Eintrag zum Fix |
| `.claude-plugin/plugin.json` | MODIFY | Patch-Version |
| `CLAUDE.md` | MODIFY | Nur die Versionszeile, passend zu `plugin.json` |

### Estimated Changes

- Code-Dateien: 1 (dazu Test, Doku, Versionsangaben)
- App-Code: ca. 45 Zeilen
- Keine neuen Abhängigkeiten

## Implementation Details

### Feld `erstmals` in `fenster.json`

Jeder Eintrag erhält `erstmals`: der erste Zeitpunkt, zu dem das Fenster bekannt war.

- `merken()` setzt es beim Anlegen (Zeitpunkt optional als Argument, sonst die aktuelle Zeit; der Aufruf in `dirigent_dienst` bleibt unverändert). Ein neuer Start legt einen neuen Eintrag an.
- Der Rückfall im Schließlauf setzt es beim ersten Eintrag auf `jetzt`.
- Bestandseinträge ohne das Feld erhalten es beim ersten Lauf.
- Ein vorhandener Wert wird nie überschrieben. Wird ein Eintrag entfernt (Fenster verschwunden, anderes `terminal`), beginnt ein neuer Eintrag mit neuem Wert.

### Vorgängerin

Ein Fenster ist Vorgängerin nur, wenn alles gilt:

1. Der Abnahme-Eintrag `repo#n` hat den Status `nicht_erreicht`.
2. Der Eintrag in `fenster.json` gehört zu `repo#n`.
3. `erstmals` ist kleiner oder gleich `seit` des Abnahme-Eintrags. `run` ruft den Schließlauf vor der Abnahme auf, derselbe Takt hat denselben Zeitwert.
4. `terminal` passt (bestehende Regel).
5. Die Sitzung ist tokenlos, oder sie trägt das Token dieser Aufgabe und steht auf `phase8_complete`.

Lesefehler, fehlende oder unbrauchbare Werte: nicht schließen.

Der Rückfall erfasst zusätzlich Sitzungen mit Token in jeder Phase (Nummer aus dem Token, Projekt in der Projektliste), damit `erstmals` auch für Übergabe-Sitzungen stimmt. Erfassen heißt nicht schließen: Sitzungen mit Token in anderen Phasen als `phase8_complete` werden nie geschlossen.

### Schließen

- Alle Schutzregeln aus #1071 gelten unverändert: 600 Sekunden Ruhe, Status `idle` oder `done`, keine Wartestelle, kein Hintergrundlauf, keine Rückfrage, allein im Bereich, kein Sonderfenster, Werte vollständig.
- Für eine Vorgängerin entfällt nach der Ruhefrist nur Regel 9 (Aufgabe muss geschlossen sein); es folgt keine Statusabfrage.
- Für eine Sitzung mit Token läuft die Ruhe-Uhr nur, solange sie Vorgängerin ist.
- Nach erfolgreichem Schließen einer Vorgängerin: `dirigent_registrierung.vormerken(repo, n, jetzt)`. Der Vermerk aus der Abnahme kann nach 24 Stunden verfallen sein. Die bestehende Kette gibt im nächsten Lauf die Registrierung frei und startet.
- Scheitert das Schließen: kein Vermerk, Eintrag bleibt, Exit 1, neuer Versuch im nächsten Lauf.

`plan()` und `_sitzung_aktion` bleiben unverändert, auch für den Geschwisterfall (Sitzung mit Token in `phase8_complete`).

### Benannte Ausnahme zu #1071

- **AC-9 (offene Aufgabe bleibt):** Eine Vorgängerin wird auch bei offener Aufgabe geschlossen.
- **AC-17 (Sitzung mit Token unberührt):** Eine Vorgängerin in `phase8_complete` wird auch mit Token geschlossen.

In allen anderen Fällen gelten beide unverändert. Die Spec zu #1071 wird nicht geändert.

## Expected Behavior

- **Input:** `fenster.json`, Abnahme-Ablage, Sitzungen aller bekannten Rechner, Bildschirm.
- **Output:** `lauf` liefert False, wenn ein Schließen scheitert, sonst True; nie eine Ausnahme.
- **Side effects:** Schließt Arbeitsbereiche, schreibt `fenster.json`, `registrierung.json` und `dirigent.log`.

## Known Limitations

- Fenster, deren Eintrag schon vor der Auslieferung bestand, erhalten `erstmals` erst beim ersten Lauf und gelten für ältere „nicht erreicht“ nicht als Vorgängerin.
- Ein Fenster, das erst nach dem Wiederöffnen erfasst wird (Rechner vorher nicht erreichbar), bleibt offen.
- Nach Status `po` (kein Neustart) und nach `abnahme neu` (Status `offen`) bleibt das alte Fenster offen.
- Endet die letzte Antwort der Vorgängerin mit einer Frage, bleibt das Fenster offen, ohne eigene Meldung.
- Die Startsperre (zwei Starts je 60 Minuten) bleibt unverändert.

## Definition of Done

Fertig ist diese Änderung, wenn:

- [ ] Jede Acceptance Criterion unten ist durch einen automatischen Test belegt
- [ ] Keine bestehende Funktion ist dabei kaputtgegangen (Regressionslauf grün)
- [ ] `docs/dirigent.md`, CHANGELOG und Version sind im selben PR angepasst
- [ ] Betriebsnachweis im Dienstprotokoll: Nach einem „nicht erreicht“ folgen Schließen, Freigabe der Registrierung und genau ein Start. Dabei ist festgehalten, wie sich der Intake der neuen Sitzung bei vorhandenem Zweig und Arbeitsordner der Vorgängerin verhält.

## Acceptance Criteria

Alle Tests liegen in `tests/test_dirigent_fenster_nacharbeit.py`, mit Attrappen für herdr und `gh` und nur erfundenen Daten.

- **AC-1:** Given die Abnahme steht auf `nicht_erreicht` und die ruhende Sitzung ohne Token ist Vorgängerin / When die Sitzung 600 Sekunden ruht und die folgenden Läufe kommen / Then wird ihr Arbeitsbereich geschlossen, die Registrierung freigegeben und genau eine neue Sitzung für die Aufgabe gestartet.
  - Test: `tests/test_dirigent_fenster_nacharbeit.py::test_tokenlose_vorgaengerin_geschlossen_und_ein_start`
- **AC-2:** Given dieselbe Lage, aber die alte Sitzung trägt das Token der Aufgabe und steht auf `phase8_complete`, auch wenn sie als Übergabe-Sitzung nur in einer früheren Phase erfasst wurde / When die Läufe kommen / Then folgen ebenso Schließen, Freigabe und genau ein Start.
  - Test: `tests/test_dirigent_fenster_nacharbeit.py::test_phase8_vorgaengerin_geschlossen_und_ein_start`
- **AC-3:** Given eine Vorgängerin, die arbeitet, einen Hintergrundlauf hat, eine Rückfrage zeigt, einen Wartevermerk trägt oder deren Bildschirm unlesbar ist / When mehr als 600 Sekunden vergehen / Then bleibt das Fenster offen und es startet nichts.
  - Test: `tests/test_dirigent_fenster_nacharbeit.py::test_schutzregeln_halten_vorgaengerin_offen`
- **AC-4:** Given eine Nacharbeitssitzung mit `erstmals` nach `seit`, vom Dienst gestartet oder erst danach erfasst / When sie 600 Sekunden und länger ruht und die Aufgabe offen ist / Then bleibt sie offen.
  - Test: `tests/test_dirigent_fenster_nacharbeit.py::test_nacharbeitssitzung_bleibt`
- **AC-5:** Given `erstmals` ist gleich `seit` / When die Ruhefrist um ist / Then gilt das Fenster als Vorgängerin und wird geschlossen.
  - Test: `tests/test_dirigent_fenster_nacharbeit.py::test_erstmals_gleich_seit_ist_vorgaengerin`
- **AC-6:** Given das `terminal` der Sitzung weicht vom gemerkten ab / When die Läufe kommen / Then wird nichts geschlossen.
  - Test: `tests/test_dirigent_fenster_nacharbeit.py::test_anderes_terminal_bleibt`
- **AC-7:** Given der Abnahme-Status ist `po` oder `offen`, der Eintrag fehlt, gehört zu einer anderen Aufgabe oder hat kein brauchbares `seit` / When die Ruhefrist um ist und die Aufgabe offen ist / Then bleibt das Fenster offen.
  - Test: `tests/test_dirigent_fenster_nacharbeit.py::test_ohne_nicht_erreicht_bleibt`
- **AC-8:** Given die Abnahme-Ablage ist vorhanden, aber unlesbar / When die Läufe kommen / Then wird nichts geschlossen.
  - Test: `tests/test_dirigent_fenster_nacharbeit.py::test_unlesbare_abnahme_bleibt`
- **AC-9:** Given ein per `merken()` oder Rückfall angelegter Eintrag / When spätere Läufe kommen / Then bleibt `erstmals` unverändert.
  - Test: `tests/test_dirigent_fenster_nacharbeit.py::test_erstmals_wird_nie_ueberschrieben`
- **AC-10:** Given ein Bestandseintrag ohne `erstmals` und ein älteres „nicht erreicht“ / When die Läufe kommen / Then erhält der Eintrag beim ersten Lauf `erstmals` und das Fenster bleibt offen.
  - Test: `tests/test_dirigent_fenster_nacharbeit.py::test_bestandseintrag_ohne_erstmals_bleibt`
- **AC-11:** Given der Freigabe-Vermerk aus der Abnahme ist verfallen / When die Vorgängerin erfolgreich geschlossen wird / Then steht ein neuer Vermerk für `repo#n` mit dem Zeitpunkt dieses Laufs in `registrierung.json`.
  - Test: `tests/test_dirigent_fenster_nacharbeit.py::test_neuer_vermerk_nach_schliessen`
- **AC-12:** Given das Schließen der Vorgängerin scheitert / When der Lauf kommt und danach der nächste / Then endet der Lauf mit Exit 1, es entsteht kein neuer Vermerk und kein Start, und der nächste Lauf versucht das Schließen erneut.
  - Test: `tests/test_dirigent_fenster_nacharbeit.py::test_schliessen_scheitert_neuer_versuch`
- **AC-13:** Given eine Sitzung mit Token in einer anderen Phase als `phase8_complete`, bei Status `nicht_erreicht` / When die Läufe kommen / Then wird sie nicht geschlossen und ihre Ruhe-Uhr läuft nicht.
  - Test: `tests/test_dirigent_fenster_nacharbeit.py::test_token_sitzung_andere_phase_unberuehrt`

## Test Plan

Automatische Tests (jeweils an eine AC oben gebunden):

- `pytest tests/test_dirigent_fenster_nacharbeit.py`
- Regression: alle `tests/test_dirigent*.py`, besonders `tests/test_dirigent_fenster_1071.py`, Doppelstart (#938) und verwaiste Registrierung (#966)

`docs/dirigent.md` beschreibt, dass nach „nicht erreicht“ das ruhende Fenster der alten Sitzung geschlossen wird, und wann es offen bleibt (Status „du entscheidest“, neuer Anlauf per `abnahme neu`, offene Frage).

## Architektur-Entscheidung (ADR)

- **ADR-Nr.:** keine
- **Rationale:** Ein zusätzliches Feld und eine eng begrenzte Ausnahme in der bestehenden Schließregel; leicht rückbaubar. Verworfen: Erkennung über `zustand.starts` (Übergabe-Sitzungen fehlen dort, Einträge verfallen nach 7 Tagen), Fenster offen lassen und nur nicht mehr zählen (Doppelarbeit, Registrierung blockiert weiter), Befund in die alte Sitzung geben (widerspricht Nacharbeit als neuem Anlauf, #915).

## Changelog

- 2026-12-17: Initial spec created
