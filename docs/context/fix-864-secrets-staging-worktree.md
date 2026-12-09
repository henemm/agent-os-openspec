# Kontext: fix-864-secrets-staging-worktree (Issue #864)

## Anfrage
In Worktree-Sitzungen wirkt der Staging-Schalter des Secrets-Schutzes nicht. Beobachtet in
henemm/event-planer#42: `touch .claude/staging` und `export OPENSPEC_ENV=staging` im Worktree
gesetzt, Gate blockt weiter. Der Haupt-Ordner ist für Schreibzugriffe aus der Sitzung gesperrt
(Worktree-Pflicht). Erwartet: Schalter wird im Worktree erkannt, oder die Meldung nennt den Weg,
der wirklich wirkt.

## Betroffene Stellen
- `core/hooks/secrets_guard.py:88` `_is_staging()` prüft nur `find_project_root()/.claude/staging`
  (Worktree → Haupt-Repo aufgelöst) und `OPENSPEC_ENV` aus der Hook-Umgebung.
- `core/hooks/bash_gate.py:2460` eigener Secrets-Check (Abschnitt 4), prüft nur
  `_root/.claude/staging` (`_root = find_project_root()`, Haupt-Repo), `OPENSPEC_ENV` gar nicht.
- Meldungstexte: `secrets_guard.py:165-166,177`, `bash_gate.py:2462`.
- Vorhandene Hilfe: `hook_utils.find_worktree_root()` (CWD-basiert, nicht aufgelöst; #96/#155).

## Zwei Gates, beide müssen passen
Bash-Befehle laufen durch `bash_gate.py` UND `secrets_guard.py`; Read nur durch `secrets_guard.py`.

## Warum `export OPENSPEC_ENV=staging` nie wirkt
Jeder Bash-Aufruf ist ein eigener Shell-Prozess; Hooks sind Kindprozesse von Claude Code und
erben dessen Umgebung, nicht die der Bash-Shell. Die Variable wirkt nur, wenn sie beim Start der
Sitzung gesetzt war.

## Ähnliche Lösungen
- #292 (`tests/test_secrets_guard_worktree_292.py`): Muster aus dem Worktree-Zweig mit Untergrenze;
  Testaufbau mit echtem `git worktree add` und Hooks als Subprozess — Vorlage für die Tests.
- #96/#155: gleiche Fehlerklasse (Haupt-Repo statt Arbeitsbaum).

## Risiken
- Lockerung eines Schutzes: Marker im Worktree öffnet .env-Zugriff nur für diesen Worktree;
  `always_blocked` (Keys, credentials.json) bleibt immer gesperrt.
- Ein versehentlich versionierter Marker wirkte schon heute im Haupt-Ordner genauso; keine neue Klasse.

## Analysis

### Reproduktion (2026-12-09)
Echtes Repo + `git worktree add`, Marker `.claude/staging` nur im Worktree, Hooks als Subprozess mit
CWD im Worktree: `secrets_guard.py` und `bash_gate.py` blocken `cat .env` beide mit Exit 2 —
identisch zum Fall ohne Marker.

### Root Cause
- `secrets_guard.py:88-91` und `bash_gate.py:2460` suchen den Marker nur unter `find_project_root()`,
  das Worktrees auf das Haupt-Repo auflöst (`hook_utils.py:1652`).
- `bash_gate` kennt `OPENSPEC_ENV` gar nicht (Drift zwischen den Gates).
- `export` im Bash-Tool erreicht Hooks nie; die Meldung nennt also einen wirkungslosen Weg.
- Gegenprüfung (analysis-challenger): `secrets_guard._read_payload()` übernimmt das Payload-`cwd`
  nicht (`adopt_payload_cwd`, #384); in Desktop-Worktree-Sitzungen läge der Prozess-CWD sonst
  außerhalb des Worktrees. Marker gehört in `.gitignore`.

### Alternativen
- A (gewählt): Marker zusätzlich im Arbeitsbaum der Sitzung erkennen, gemeinsame Funktion für beide Gates.
- B: Nur die Meldung ändern und einen Weg über den Haupt-Ordner nennen — wirkt nicht, weil die
  Worktree-Pflicht Schreibzugriffe dort sperrt; würde die Entscheidung „Worktree-Pflicht“ (3.4.10) kippen.
- C: Staging per `workflow.py`-Befehl in den Workflow-Zustand schreiben — mehr Mechanik, ohne
  Workflow wirkungslos.

### Risiko
Mittel: Lockerung eines Schutzes, begrenzt auf den eigenen Arbeitsordner; `always_blocked` unberührt.
