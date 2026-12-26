# Mini-Spec: close-self-fallback-1646

Issue: #1646

## Problem

`workflow.py close-self` wählt `space.close --id <Kennung>`, sobald der App-Socket existiert und die
Sitzung allein unter ihrer `herdr.space`-Kennung läuft. Bei `hc run --bg --keep --label herdr.space=…`
ohne Fenster existiert die Kennung nur als Label, die App kennt keinen Bereich (`no space`).
Der Aufruf scheitert, die Ausgabe geht nach `/dev/null`, die Sitzung bleibt stehen.

## Was ändert sich

- Neue Funktion `shell_line(art, cmd, terminal, delay, log)` in `core/hooks/selbst_schliessen.py`: für
  `space-close` führt sie den Befehl aus; scheitert er, hängt sie Zeit, Befehl, Fehlerausgabe und den
  Rückfall `hc kill <Terminal>` an `~/.claude/close-self.log` an und führt `hc kill` aus.
- `main()` startet den verzögerten Prozess mit dieser Zeile; Weg `hc-kill` bleibt unverändert.

## Was darf sich nicht ändern

- `plan()` und die Ausgabe `CLOSE=`/`COMMAND=`/`DELAY=` bleiben gleich; `--same` bleibt `hc kill`.
- Gelingt `space.close`, wird kein `hc kill` ausgeführt (Untersitzungen bleiben, #1312).

## Acceptance Criteria

- **AC-1:** Scheitert `space.close` (Ausgabe `no space`, Exit 1), führt die Shell-Zeile `hc kill <Terminal>` aus.
- **AC-2:** Der Fehlschlag steht samt Befehl und Fehlerausgabe in der Logdatei, nicht nur in `/dev/null`.
- **AC-3:** Gelingt `space.close` (Exit 0), wird `hc kill` nicht aufgerufen und nichts geloggt.
- **AC-4:** Die bestehenden Tests zu close-self (#1574, #1382, #1214) bleiben grün.

## Nachweis

Test zuerst rot (`test_1646_*` in `tests/test_close_self_1574.py`, Fake-`herdr-app` mit `no space`), dann grün.

## Scope

Eine Code-Datei (`core/hooks/selbst_schliessen.py`, rund 20 Zeilen) plus Test in `tests/test_close_self_1574.py`. Keine neuen Abhängigkeiten, keine Berechtigungen.

## Definition of Done

Neue Tests grün, bestehende close-self-Tests grün, Version veröffentlicht, Issue #1646 geschlossen.

## Test Plan

`pytest tests/test_close_self_1574.py tests/test_issue_1382_schliessen_ssh.py tests/test_herdr_selbst_schliessen_1214.py`.
