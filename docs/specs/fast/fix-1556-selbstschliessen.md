# Mini-Spec: Worktree-Zwang lässt das Selbstschließen der eigenen Sitzung durch (#1556)

Ursache: `core/hooks/session_singleton_guard.py` sperrt im Hauptordner jeden Bash-Befehl außer `sync-main`
und `workflow.py`-Verwaltung. Dadurch kann sich eine Einzelauftrags-Sitzung im Hauptordner nicht selbst schließen.

Lösung: Neue Ausnahme `_is_self_close_command` neben `_is_sync_main_command`. Erlaubt sind nur feste Formen
(per vollständigem Muster, ohne freie Shell-Syntax): `hc kill $HC_TERMINAL_ID`, `herdr-app do space.close --id <Kennung>
--confirmed true`, jeweils auch zeitversetzt als `nohup sh -c "sleep <N>; <Befehl>" &` (N höchstens 120).

## Scope
- `core/hooks/session_singleton_guard.py` (eine Funktion, ein Aufruf), Tests in `tests/test_session_singleton_guard.py`
- `changes/1556-selbstschliessen.md` (keine Version, kein CHANGELOG)

## Acceptance Criteria
- **AC-1:** Given Hauptordner mit Worktree-Pflicht / When `hc kill $HC_TERMINAL_ID` oder `herdr-app do space.close --id <Kennung> --confirmed true` per Bash läuft / Then lässt der Guard den Befehl durch.
- **AC-2:** Given Hauptordner mit Worktree-Pflicht / When derselbe Befehl zeitversetzt als `nohup sh -c "sleep 15; <Befehl>" &` läuft / Then lässt der Guard ihn durch.
- **AC-3:** Given Hauptordner mit Worktree-Pflicht / When ein schreibender Befehl (`git stash`, `rm -rf x`) oder ein Selbstschließ-Befehl mit angehängtem Fremdbefehl (`hc kill $HC_TERMINAL_ID; rm x`, anderes `sh -c`-Innere) läuft / Then bleibt er gesperrt (Exit 2).
- **AC-4:** Given Hauptordner / When `herdr-app do space.close` ohne `--id` oder ohne `--confirmed true` läuft / Then bleibt er gesperrt.

## Was darf sich nicht ändern
- Alle übrigen Sperren des Worktree-Zwangs; Edit/Write bleiben gesperrt.

## Manuelle Test-Schritte
1. Keine; alles automatisiert.

## Inline-Test
- [ ] `tests/test_session_singleton_guard.py`: AC-1 bis AC-4 über `_run_guard`

## Test Plan
- Tests zuerst rot, dann grün; danach `pytest -n 4 tests/test_session_singleton_guard.py`.

## Definition of Done
- AC-1 bis AC-4 belegt, Tests grün, ausgeliefert, #1556 geschlossen.
