# Mini-Spec: dirigent-kein-vorgaenger-886 (Issue #886)

Der Dirigent (`/dirigent`, #881/#882) startet Untersitzungen mit `herdr_bridge.start_session(..., workspace=True)`.
`_start_session` setzt dabei immer `OPENSPEC_HANDOFF_PREV_PANE=<eigenes Pane>`; der SessionStart-Hook der neuen
Sitzung hält den Dirigenten dann für die Vorgängerin und schließt dessen Pane, sobald er ruht (Beleg 2026-12-13,
henemm-infra Epic #690). Ein Start ist nicht immer eine Übergabe: der Dirigent startet Geschwister.

## Scope

- In: `start_session`/`_start_session` in `core/hooks/herdr_bridge.py` (neuer Parameter `handoff=True`),
  die Hilfen `_ss_workspace`, `_ss_tab`, `_ss_split` (kein `--env`, wenn kein Übergabe-Vermerk),
  `core/commands/dirigent.md` (Aufruf mit `handoff=False`), Skill-Generat (sync), Tests, CHANGELOG, Patch-Version.
- Out: `workflow.py handoff` und alle bisherigen Aufrufer (Standard bleibt `handoff=True`),
  `start_session_remote` (setzt nie `--env`), Vorgängerin-Aufräumlogik (`handoff-cleanup`).

## Acceptance Criteria

- **AC-1:** `start_session(..., handoff=False)` setzt bei `workspace create`, `tab create` und `pane split` kein
  `--env` und kein `OPENSPEC_HANDOFF_PREV_PANE`; Test prüft alle drei Wege an den Befehlszeilen.
- **AC-2:** Ohne `handoff`-Angabe (Standard `True`) bleibt das Verhalten unverändert: `--env OPENSPEC_HANDOFF_PREV_PANE=<Pane>`
  steht in allen drei Wegen; die bestehenden Handoff-Tests bleiben grün.
- **AC-3:** `core/commands/dirigent.md` ruft `start_session` mit `handoff=False` auf (lokal); `start_session_remote` bleibt wie es ist.
- **AC-4:** `workflow.py handoff` (beide Aufrufstellen) übergibt nicht `handoff=False`, Übergaben schließen die Vorgängerin weiterhin.
- **AC-5:** Skill-Generat ist synchron (`sync_skills.py`), CHANGELOG-Eintrag und Patch-Version 4.48.40 gesetzt.

## Alternative

Env-Var im Dirigenten-Aufruf nachträglich entfernen oder im Hook am Dirigenten-Marker erkennen: verworfen, weil der
Fehler an der Quelle (Start ≠ Übergabe) liegt und der Hook sonst Sonderfälle lernen müsste.

## Test Plan

- Neue Tests in `tests/` (Muster der bestehenden `test_handoff_*`): herdr-Aufrufe abfangen, `start_session` mit
  `handoff=False` und mit Standard je für Arbeitsbereich, Tab und Split; Befehlszeilen auf `--env` prüfen (AC-1, AC-2).
- Textprüfung `dirigent.md` auf `handoff=False` (AC-3); Aufrufstellen in `workflow.py` ohne `handoff=False` (AC-4).
- Gesamte Handoff-Testgruppe und Sync-Test laufen grün.

## Definition of Done

- Tests zuerst rot, dann grün; kompletter Testlauf grün; Skill-Generat synchron; CHANGELOG und Version 4.48.40.
- Nachlauf nach Auslieferung: Dirigent für henemm-infra Epic #690 neu starten, verwaisten Bereich wBN schließen.
