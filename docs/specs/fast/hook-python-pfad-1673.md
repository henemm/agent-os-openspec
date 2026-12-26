# Mini-Spec: hook-python-pfad-1673

Issue: #1673

## Problem

Eine ohne Fenster gestartete Sitzung (`hc run --bg --no-parent --keep … claude`) erbt einen kurzen PATH
ohne `/opt/homebrew/bin`. Die Hooks laufen dann unter `/usr/bin/python3` (3.9), melden nur
„hook failed“ (Exit 1) und lassen alles durch: Worktree-Guard, Phasen- und Edit-Gates sind aus.
Real passiert am 26.12.2026: zwei Sitzungen arbeiteten direkt auf `main`.

## Was ändert sich

- `core/hooks/py_version_guard.py`: Unter Python < 3.10 sucht der Guard selbst ein passendes Python
  (`/opt/homebrew/bin/python3`, `/usr/local/bin/python3`, versionierte Namen) und startet den Hook damit neu
  (gleiche Argumente, gleiche Eingabe; Schleifenschutz per Umgebungsvariable).
- Findet sich keins: klare Meldung auf stderr. Meldet die Hook-Eingabe ein schreibendes Werkzeug
  (Edit, Write, MultiEdit, NotebookEdit, Bash), Exit 2 (gesperrt, fail closed, Datenverlust-Schutz);
  sonst Exit 1 wie bisher, Lesen bleibt frei (Leitlinie „Flow vor Abwehr“).
- `core/hooks/plugin_refresh.py`: der eigene Inline-Block nutzt denselben Guard.
- Startweg ohne Fenster setzt einen vollständigen PATH (`env PATH="/opt/homebrew/bin:/usr/local/bin:$PATH" claude …`):
  `startbefehl` in `leitstand_start.py`, der Rückfall-`hc run` in `herdr_app.py`, die Umgebungs-Hinweiszeile in
  `herdr_env.py` und `core/agents/leitstand.md`.

## Was darf sich nicht ändern

- Unter Python ≥ 3.10 bleibt alles unverändert und still.
- Die Prüfung #1536 (`hc run --bg … claude` ohne `herdr.space`) erkennt `claude` weiter hinter `env`.

## Acceptance Criteria

- **AC-1:** Läuft ein Hook unter Python 3.9 mit kurzem PATH und gibt es ein Python ≥ 3.10 unter den
  Kandidatenpfaden, läuft er mit diesem (Eingabe erhalten, Ergebnis wie unter neuem Python).
- **AC-2:** Gibt es keins und die Eingabe nennt `Edit`, `Write` oder `Bash`: Exit 2 mit Meldung.
- **AC-3:** Gibt es keins und die Eingabe nennt ein lesendes Werkzeug (z. B. `Read`) oder ist leer: Exit 1, kein Sperren.
- **AC-4:** Der Startbefehl ohne Fenster enthält den PATH-Zusatz und weiterhin `herdr.space`.
- **AC-5:** Bestehende Tests zu #785 und #1536 bleiben grün.

## Nachweis

Test zuerst rot (`tests/test_hook_python_pfad_1673.py`): echtes `/usr/bin/python3` (3.9) mit
`PATH=/usr/bin:/bin` gegen einen Hook; Kandidatenliste per `OPENSPEC_PY_CANDIDATES` steuerbar.

## Scope

Vier Code-Dateien im Kern (`py_version_guard.py`, `plugin_refresh.py`, `leitstand_start.py`, `herdr_app.py`),
Texte in `herdr_env.py` und `leitstand.md`, rund 70 Zeilen. Keine neuen Abhängigkeiten, keine Berechtigungen.

## Definition of Done

Neue und bestehende Tests grün, Version veröffentlicht, Issue #1673 geschlossen.

## Test Plan

`pytest tests/test_hook_python_pfad_1673.py tests/test_python_mindestversion_785.py` plus Tests zu Leitstand-Start und #1536.
