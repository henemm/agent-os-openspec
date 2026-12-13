---
entity_id: feat-882-dirigent-abstimmung
type: module
created: 2026-12-13
updated: 2026-12-13
status: draft
version: "1.0"
tags: [dirigent, herdr, aufraeumer, telegram, plugin]
workflow: dirigent-abstimmung-882
---

# Dirigentenmodus, Schritt 4: Abstimmung mit dem Aufräumer, Telegram nur bei Rechner-Ausfall

## Approval

- [ ] Approved

## Purpose

Der Dirigent (#881) schließt Sitzungen fertiger Issues; der Aufräumer (`handoff-cleanup`, `close_predecessor`) schließt Vorgängerinnen von Übergaben. Beide dürfen sich nicht ins Gehege kommen, und der Dirigent soll den PO nur bei einem echten Rechner-Ausfall per Telegram/Claude MQ ansprechen, einmal je Störung. Wartestellen und Hänger bleiben in Sitzung und Leiste.

## Befund (belegt)

1. `workflow.py handoff --close-prev <pane>` verweigert das Schließen ohne Übergabe-Beleg (`kein Beleg, dass <pane> übergeben hat`, `herdr_bridge.py:1668`). Die Sitzung eines geschlossenen Issues hat keinen Beleg: **der Dirigent könnte heute nichts schließen.**
2. „Schon weg" zählt in `close_predecessor` bereits als Erfolg (`state == "gone"` → `CLOSED=yes`). Läuft der Aufräumer und der Dirigent gleichzeitig, gewinnt der Erste, der Zweite meldet ebenfalls Erfolg; das wird per Test belegt.
3. `plan()` liefert `melden_rechner` für nicht erreichbare Rechner, aber nichts entprellt und nichts sendet. Die Befehlsdatei sagt „Kein Telegram".

## Source

- **Files:** `core/hooks/herdr_bridge.py`, `core/hooks/workflow.py`, `core/hooks/dirigent.py`, `core/commands/dirigent.md`, `tests/test_dirigent.py`
- **Identifier:** `close_predecessor(..., fertig=False)`, `workflow.py handoff --close-prev <pane> --fertig`, `dirigent.py ausfall`

## Scope

- **Estimated Changes:** höchstens 60 Z. App-Code, 5 Dateien (Befehlstext und `skills/dirigent/SKILL.md` per `sync_skills.py` zählen nicht als App-Code)

## Implementation Details

**A. Wer schließt was (Abstimmung)**
- Dirigent: nur Panes, deren Issue geschlossen ist. Aufräumer/`--close-prev`: Vorgängerinnen mit Übergabe-Beleg. Die Mengen sind disjunkt; überschneiden sie sich doch, ist „schon weg" für beide Erfolg.
- `--close-prev <pane> --fertig`: der Beleg „Übergabe" entfällt, weil der Dirigent den Anlass (Issue geschlossen) selbst aus dem Plan hat. Schließen geschieht weiterhin nur in Ruhezuständen (`HC_REST`), nie bei `working`/`blocked`, nie die eigene Pane.

**B. Ausfall-Meldung** (`dirigent.py ausfall`)
- Liest die Runde, nimmt die Rechner aus `melden_rechner` und vergleicht sie mit `dirigent.ausfall` im Auftrag (Zähler je Rechner).
- Ein Rechner gilt erst nach **2 aufeinanderfolgenden** Runden als ausgefallen (ein verpasster Abruf ist kein Ausfall); dann gibt der Befehl genau einmal `{"art": "senden", "rechner": R}` aus und merkt sich `gemeldet`.
- Erreichbar → Zähler und `gemeldet` gelöscht, keine „erledigt"-Meldung. Fällt er später erneut aus, wird erneut gemeldet.
- Versand durch die Sitzung: `/home/hem/claude-mq/send.sh infra broadcast high "Rechner <R> nicht erreichbar" "<Details ohne Secrets>"` (auf dem Server, vom Mac per `ssh henemm`).

**C. Befehlstext** `dirigent.md`: Abschnitt „Wer schließt was", `schliessen` mit `--fertig`, `melden_rechner` über `ausfall`, übrige `melden_*` nur in Sitzung und Leiste.

**D. Globale Regeln** (außerhalb dieses Repos, `henemm-infra/claude-global/CLAUDE.md` und Memory): Text zur „steuernden Sitzung" verweist auf `/dirigent` statt auf Einzelregeln.

## Expected Behavior

- **Input:** Dirigent-Runde mit geschlossenem Issue und ruhender Pane ohne Übergabe-Beleg → **Output:** `--close-prev <pane> --fertig` schließt (`CLOSED=yes`); ohne `--fertig` weiterhin `CLOSED=no` mit Grund „kein Beleg".
- **Input:** Pane schon weg → **Output:** `CLOSED=yes`, mit und ohne `--fertig`.
- **Input:** Pane arbeitet (`working`) → **Output:** auch mit `--fertig` nicht geschlossen (Frist um, `CLOSED=no`).
- **Input:** Rechner in 1 Runde nicht erreichbar → **Output:** keine Meldung; in 2 Runden → eine; 3. Runde → keine; wieder erreichbar → Zustand leer, danach erneute Störung → wieder eine Meldung.
- **Side effects:** neues Auftrag-Feld `dirigent.ausfall`; keine neue Abhängigkeit, keine Berechtigung.

## Acceptance Criteria

- **AC-1:** Given eine ruhende Pane ohne Übergabe-Beleg / When `close_predecessor(..., fertig=True)` / Then wird sie geschlossen; mit `fertig=False` bleibt die Verweigerung „kein Beleg".
- **AC-2:** Given eine Pane, die schon weg ist, oder ein zweiter Schließer nach dem ersten (Wettlauf) / When geschlossen wird, mit oder ohne `fertig` / Then ist das Ergebnis Erfolg.
- **AC-3:** Given eine arbeitende oder die eigene Pane / When `fertig=True` / Then wird nicht geschlossen.
- **AC-4:** Given `workflow.py handoff --close-prev <pane> --fertig` / When ausgeführt / Then wird das Flag durchgereicht; unbekannte Flags bleiben ungültig.
- **AC-5:** Given `dirigent.py ausfall` / When ein Rechner 1 Runde fehlt / Then keine Meldung; ab 2 Runden genau eine `senden`-Zeile; danach still; nach Wiederkehr zurückgesetzt, erneute Störung meldet neu.
- **AC-6:** Given `dirigent.md` / When gelesen / Then beschreibt sie „Wer schließt was", `--fertig` und `ausfall`; `skills/dirigent/SKILL.md` ist synchron.
- **AC-7:** Given die globale CLAUDE.md-Quelle und Memory / When geprüft / Then verweisen sie auf `/dirigent` (Nachweis im Issue-Kommentar).

## Test Plan

Unit-Tests in `tests/test_dirigent.py` mit gefälschtem herdr (Zustände ruhend/arbeitend/weg, Wettlauf mit zwei Schließern) und gefälschter Uhr/Runde für `ausfall`; Aufruf von `workflow.py handoff --close-prev --fertig` per Unterprozess. AC-6 per Dateivergleich (`sync_skills.py --check`), AC-7 per Issue-Kommentar.

## Definition of Done

Neue Tests erst rot, dann grün; volle Testsuite (`pytest -n 4`) grün; CHANGELOG und Version erhöht; `skills/` synchron; Dirigent-Lauf gegen geschlossenes Issue schließt die Pane belegt; Issue-Kommentar mit Ergebnis; Version veröffentlicht.

## Known Limitations

Alternative „Dirigent schließt direkt per `herdr workspace close`" kippte die bestehende Absicherung (nur Ruhezustände, Selbstschutz) und wurde verworfen. Der Mehrrechner-Ausfall wird je Rechner einzeln gemeldet, nicht gebündelt.

## Changelog

- 2026-12-13: Initial spec (#882)
