# Mini-Spec: Dienst-Serverstart (Issue #918)

Teil von Epic #894. Der Dirigent-Dienst startete auf dem Server (`machine=None`) eine Sitzung,
im neuen Bereich stand nur `taskpolicy: command not found`, kein Claude lief, das Protokoll
meldete trotzdem `ok`. Ursachen in `herdr_bridge._start_session_remote`: (1) der Startbefehl
ist fest `taskpolicy -b claude …` (nur macOS); (2) die Nachprüfung fragt nur `pane get`
(Pane existiert), nicht ob dort ein Claude-Agent läuft.

## Scope

- In: `core/hooks/herdr_bridge.py` (`_start_session_remote`, kleine Hilfsfunktionen),
  `core/hooks/dirigent_dienst.py` (`_seitenleiste`: Fehlergrund ins Protokoll),
  neue Tests, CHANGELOG, Patch-Version.
- Out: das Seitenleisten-Skript selbst (liegt in `henemm-infra`; bei bestätigter Ursache
  dort eigenes Issue), alle anderen Startwege (`_start_session`).

## Acceptance Criteria

- **AC-1:** Bei `machine=None` (eigener Rechner) lautet der Startbefehl `taskpolicy -b claude …`,
  wenn `shutil.which("taskpolicy")` es findet, sonst `nice -n 10 claude [--model x] <prompt>`.
  Bei gesetztem `machine` (Mac-Ziel) bleibt `taskpolicy -b claude …` unverändert.
- **AC-2:** Erfolg wird erst gemeldet, wenn `agent list` (mit `--machine`, falls gesetzt) in der
  neuen Pane einen Agenten zeigt; die Prüfung wartet bis `SS_VERIFY_DELAY_S`-Takte, höchstens
  eine begrenzte Zeit (Standard 20 s).
- **AC-3:** Erscheint kein Agent in der Pane, wird der Arbeitsbereich geschlossen und das
  Ergebnis ist `(False, "<Rechner>: kein Claude-Agent in <pane> nach dem Start, Arbeitsbereich
  <ws> geschlossen")`; der Dienst protokolliert `fehler`, nicht `ok`.
- **AC-4:** Scheitert `pane run`, bleibt das bisherige Verhalten (schließen, `False`).
- **AC-5:** Scheitert die Seitenleisten-Aktion des Dienstes mit Exit ≠ 0, steht die erste
  Zeile von stderr (gekürzt auf 150 Zeichen) im Protokoll-Ergebnis, damit die Ursache
  (vermutet: fehlendes `HERDR_WORKSPACE_ID`) sichtbar wird.
- **AC-6:** Tests für beide Rechnerarten (Linux-Befehl mit `nice`, macOS-Befehl mit
  `taskpolicy`), Erfolg mit Agent, Fehler ohne Agent (Bereich geschlossen), und Echtlauf:
  der Dienst startet eine Sitzung auf dem Server und `agent list` zeigt sie.

## Test Plan

Neue Datei `tests/test_dienst_serverstart_918.py` mit gefaktem `herdr` (wie
`test_start_session_remote*`): Befehlswahl je Plattform, `agent list` leer → `False` und
`workspace close`, `agent list` mit Agent → `True`, Zeitlimit ohne Agent → `False`, `pane run` scheitert → `False`, Seitenleiste Exit 2 mit stderr → Protokoll.
Bestehende Fernstart-Tests bleiben grün (ggf. Fake um `agent list` ergänzt).

## Definition of Done

- [ ] Jede AC durch einen automatischen Test belegt (AC-6 Echtlauf zusätzlich auf dem Server)
- [ ] Der Dienst meldet `ok` nur, wenn in der neuen Pane wirklich ein Claude läuft
- [ ] Regressionslauf grün, Version und CHANGELOG aktualisiert
