# Mini-Spec: sync-status-race-1106 (Issue #1106)

Der gleichzeitige Abgleich des Hauptordners (`core/hooks/session_banner.py`, `_blocker`) meldet
„ungespeicherte Änderungen an versionierten Dateien“, obwohl der Ordner sauber ist. Ursache
(belegt): Läuft ein zweiter Abgleich mit `git merge --ff-only`, zeigt `git status --porcelain`
kurz gestagte Dateien (`A  …`), weil der Index schon neu geschrieben, `HEAD` aber noch alt ist.
Folge: `test_concurrent_sync_ends_consistent` flackert unter Last (macOS, Linux-CI).

## Scope

- In: `_blocker` misst bei nicht-leerem `status` kurz nach, bevor es blockiert.
- Out: Test abschwächen, überspringen oder wiederholen; andere Abgleich-Logik.

## Acceptance Criteria

- **AC-1:** Zeigt `git status --porcelain --untracked-files=no` beim ersten Messen Änderungen, beim erneuten Messen (nach kurzer Pause, im Zeitbudget) keine, liefert `_blocker` kein Hindernis (None).
- **AC-2:** Bleibt der Ordner bei allen Messungen schmutzig, blockiert `_blocker` weiter mit `_UNSAVED`; die Nachmessung dauert insgesamt höchstens etwa 1 Sekunde und nie über das Zeitbudget hinaus.
- **AC-3:** Ein sauberer Ordner wird ohne Wartezeit erkannt (genau eine Messung, kein Schlafen).
- **AC-4:** `test_concurrent_sync_ends_consistent` bleibt unverändert und läuft in einer Dauerprobe (mind. 30 Wiederholungen, davon mit parallelem Zusatzdruck durch `-n 4`) fehlerfrei.

## Test Plan

- Neuer Unit-Test in `tests/test_main_folder_sync_1069.py`: `_git` ersetzt, `status` liefert erst `A  x`, dann leer → `_blocker` ist None (AC-1); immer `A  x` → `_UNSAVED` (AC-2); leer → genau ein Status-Aufruf (AC-3).
- Dauerprobe: `test_concurrent_sync_ends_consistent` ≥30× nacheinander, zusätzlich mit `-n 4` über die ganze Datei (AC-4).

## Definition of Done

- Neue Tests grün, vorher rot; ganze Datei `test_main_folder_sync_1069.py` und `test_session_banner*` grün; CHANGELOG unter `[Unreleased]`.
