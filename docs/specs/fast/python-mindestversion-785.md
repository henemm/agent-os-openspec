# Mini-Spec: Mindestversion Python 3.10, klare Meldung statt Importfehler (#785)

Befund (#768): Unter dem macOS-System-Python 3.9.6 brechen Hooks beim Import mit `TypeError`
ab (`str | None` in Annotationen, z. B. `qa_gate.py`). Das trifft Umgebungen ohne
Homebrew-PATH (launchd, nicht-interaktive ssh). Entscheidung (Tech Lead): Mindestversion
Python 3.10; ein gemeinsames Modul `py_version_guard.py` bricht aelteres Python mit einer
klaren Meldung ab. Zusaetzlich: Docstring von `_leader_exited_kqueue` (F001) korrigieren.

## Acceptance Criteria
- **AC-1:** Given Python < 3.10 / When `hook_utils`, `config_loader` oder einer der Hooks
  `herdr_resume`, `plugin_refresh`, `process_watchdog`, `dirigent_sitzung` gestartet wird /
  Then endet er mit Exit 1 und einer Zeile auf stderr, die die Mindestversion 3.10, die
  gefundene Version und den Hinweis auf PATH/Homebrew nennt, statt mit einem TypeError.
- **AC-2:** Given Python >= 3.10 / When dieselben Module importiert werden / Then ist das
  Verhalten unveraendert (keine Ausgabe, kein Exit).
- **AC-3:** Given der Docstring von `_leader_exited_kqueue` / When gelesen / Then nennt er
  "Zombie oder bereits abgeholte PID" statt "fremde PID" als EV_ERROR/ESRCH-Fall und
  erwaehnt, dass kqueue fremde lebende Prozesse bis zur Frist nicht meldet (False).
- **AC-4:** Given README und CLAUDE.md / When gelesen / Then steht dort die Mindestversion
  Python 3.10.

## Was darf sich nicht aendern
- Keine Aenderung an Gate-Logik, Exit-Codes bei neuem Python, hooks.json.
- Das Guard-Modul selbst nutzt nur Syntax, die unter Python 3.6+ parst.

## Inline-Test
- [ ] `tests/test_python_mindestversion_785.py`: Guard mit simulierter Version 3.9 meldet und beendet; mit aktueller Version still; Docstring-Text; README-Hinweis

## Scope
- Neu: `core/hooks/py_version_guard.py`; Import als erste Zeile in `hook_utils.py`, `config_loader.py`, `herdr_resume.py`, `plugin_refresh.py`, `process_watchdog.py`, `dirigent_sitzung.py`.
- Docstring in `qa_gate.py` (Guard dort ueber `hook_utils`, Zeile 31, vor der ersten Annotation geladen); Doku in README.md und CLAUDE.md; Notizdatei `changes/785-python-mindestversion.md` (kein CHANGELOG, kein Versions-Bump, #1326).

## Definition of Done
- [ ] AC-1 bis AC-4 erfuellt, Tests gruen, Release veroeffentlicht

## Test Plan
- Unit: Guard per Subprozess mit gefaelschter `sys.version_info` (3.9) und echter Version; Textpruefung Docstring und README.
