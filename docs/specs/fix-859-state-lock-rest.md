---
entity_id: fix-859-state-lock-rest
type: bugfix
created: 2026-12-09
updated: 2026-12-09
status: draft
version: "1.0"
workflow: fix-859-state-lock-rest
tags: [workflow, state, nebenlaeufigkeit, flock, bugfix]
---

# Restliche Workflow-State-Schreiber unter die Dateisperre (Issue #859)

## Approval

- [ ] Approved

## Purpose

#737 hat `_save_active`, `_claim_store` und `post_bash._record_test_run` unter die gemeinsame Sperre `<state>.json.lock` (`workflow._state_lock` / `herdr_bridge._pp_flock`, fail-open ~2 s) gelegt. Fünf weitere Stellen lesen den State, ändern ihn und schreiben ihn ganz zurück, ohne Sperre: `reset_status_note_marker`, `_handoff_same_start`, `cmd_ship_status`, `cmd_deploy_status`, `cmd_waiting`. Läuft dazwischen der Hintergrundprozess `claim nachholen` oder ein Phasenwechsel, geht dessen Eintrag verloren (Lost Update). Neu lesen alle fünf Stellen den State **unter der Sperre frisch** von der Platte, setzen nur ihre eigenen Felder und schreiben unter derselben Sperre.

## Source

- **File:** `core/hooks/workflow.py`
- **Identifier:** neue Hilfsfunktion `_patch_state(path, apply)`; `reset_status_note_marker`, `_handoff_same_start`, `cmd_ship_status`, `cmd_deploy_status`, `cmd_waiting`

## Dependencies

| Entity | Type | Purpose |
|--------|------|---------|
| `workflow._state_lock(path)` (#737) | function | Kontextmanager um `herdr_bridge._pp_flock`, nicht reentrant, fail-open; unverändert |
| `workflow._read_workflow`, `_atomic_write`, `_status_target`, `_ship_fallback_target` | function | Lesen/Schreiben/Ziel-Ermittlung; unverändert |
| `workflow._claim_release` (#461) | function | Netzaufruf; läuft weiterhin **außerhalb** der Sperre |
| `herdr_bridge.start_session`, `workflow._herdr` | function | herdr-Aufrufe; außerhalb der Sperre |
| `tests/test_state_write_lock_737.py` | test | Testmuster (Event-Hülle um `_read_workflow`, gehaltene Sperre) |
| Issue #737, #859 | issue | Vorgänger, Auftrag |

## Implementation Details

```
_patch_state(path, apply) -> dict:
    with _state_lock(path):
        data = _read_workflow(path)
        apply(data)
        _atomic_write(path, data)
    return data
```

- `reset_status_note_marker`: Lesen+Filtern+Schreiben in `with _state_lock(path)`; Rückgabewerte unverändert, wirft nie.
- `_handoff_same_start`: nach erfolgreichem `start_session` das bestehende frische Lesen bis Schreiben in `with _state_lock(path)`; `start_session` bleibt außerhalb.
- `cmd_deploy_status`, `cmd_waiting`: Ziel wie bisher über `_status_target`, Feldänderung über `_patch_state`; `_herdr("report", …)` danach mit dem frischen Stand, außerhalb der Sperre.
- `cmd_ship_status`: Ziel wie bisher. Bei `done`/`skipped` zuerst `_claim_release` (Netz) auf dem vorher gelesenen Stand, außerhalb der Sperre; danach `_patch_state` setzt `ship_status`, `ship_at`, `ship_note` und, nur wenn die Freigabe `issue_claim` geändert hat, den neuen `issue_claim`. Sonst bleibt der `issue_claim` der Platte. `_herdr` und `_ship_finalize` erhalten den frischen Stand.
- Ausgaben (`SHIP_STATUS=…`, `DEPLOY_STATUS=…`, `WAITING_ON=…`) und Exit-Codes unverändert.

## Expected Behavior

- **Input:** Aufruf einer der fünf Stellen, während ein anderer Schreiber die Sperre hält oder nach dem Lesen der Stelle ein Feld (z. B. `issue_claim`, `current_phase`) auf die Platte schreibt.
- **Output:** Die Stelle wartet auf die Sperre (max ~2 s, dann fail-open ohne Sperre) und schreibt ihre Felder auf den frischen Stand; fremde Felder bleiben erhalten.
- **Side effects:** keine neuen; Lock-Datei `<state>.json.lock` wie bei #737.

## Acceptance Criteria

- AC-1: Hält ein anderer Prozess die Sperre, schreibt `cmd_waiting` erst nach deren Freigabe; ein in der Zwischenzeit auf die Platte geschriebenes `issue_claim` bleibt nach dem Aufruf erhalten.
- AC-2: Dasselbe für `cmd_deploy_status` (Feld `deploy_status` gesetzt, fremdes `issue_claim` erhalten).
- AC-3: Dasselbe für `cmd_ship_status running` (Feld `ship_status` gesetzt, fremdes `issue_claim` erhalten); bei `done` mit Freigabe gewinnt der freigegebene `issue_claim`, die Freigabe läuft nicht unter der Sperre.
- AC-4: `reset_status_note_marker` wartet auf eine gehaltene Sperre und erhält ein in der Zwischenzeit geschriebenes fremdes Feld; Marker der Sitzung entfernt, Rückgabe True.
- AC-5: `_handoff_same_start` schreibt `handoff_same`/`waiting_on` erst nach Freigabe der Sperre und erhält ein in der Zwischenzeit geschriebenes fremdes Feld; `start_session` wird nicht unter der Sperre aufgerufen.
- AC-6: Ohne fremde Sperre schreibt jede Stelle sofort (fail-open-Verhalten von #737 unverändert, keine 2-s-Verzögerung); nach jedem Aufruf ist die Sperre frei.
- AC-7: Versionsnummer 4.48.26 in `plugin.json`, `CLAUDE.md`, CHANGELOG-Eintrag mit #859.

## Test Plan

`tests/test_state_write_lock_859.py`, deterministisch: Sperre im Test halten, Stelle im Thread starten, belegen dass sie blockiert (0,3 s), fremdes Feld auf die Platte schreiben, Sperre freigeben, join mit Zeitgrenze, Platte prüfen. Netz und herdr per monkeypatch stillgelegt. Bestehende Tests zu #737, #550, #612, #696/#774/#815, #740 bleiben grün.

## Scope

| File | Change Type | Description |
|------|-------------|-------------|
| core/hooks/workflow.py | MODIFY | `_patch_state`; fünf Stellen unter Sperre (ca. +30/-15) |
| tests/test_state_write_lock_859.py | CREATE | AC-1 bis AC-7 |
| CHANGELOG.md, .claude-plugin/plugin.json, CLAUDE.md | MODIFY | Version 4.48.26 |

## Definition of Done

- AC-1 bis AC-7 durch `tests/test_state_write_lock_859.py` belegt, zuerst rot, dann grün.
- Gesamte Testsuite grün (`pytest -n 4`), CI grün, Version 4.48.26 veröffentlicht.

## Known Limitations

- Fail-open: nach ~2 s ohne Sperre weiter (wie #737); seltene Lost Updates bei hängendem Sperrinhaber bleiben möglich.
- `_claim_release` arbeitet auf dem vor der Sperre gelesenen Claim (Netzaufruf darf nicht unter der Sperre laufen).

## Changelog

- 2026-12-09: Erstfassung (#859).
