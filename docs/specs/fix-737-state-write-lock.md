---
entity_id: fix-737-state-write-lock
type: bugfix
created: 2026-12-09
updated: 2026-12-09
status: draft
version: "1.0"
workflow: flaky-claim-race-737
tags: [workflow, state, issue-claim, nebenlaeufigkeit, flock, post-bash, bugfix]
---

# Workflow-State: Lesen-Ändern-Schreiben unter Dateisperre, kein Lost Update (Issue #737)

## Approval

- [ ] Approved

## Purpose

Ein Phasenwechsel kann verloren gehen: Der abgekoppelte Hintergrundprozess `workflow.py claim nachholen <name> --still` (gestartet von `_spawn_claim_sync` nach jedem Phasenwechsel) liest den Workflow-State, ersetzt `issue_claim` und schreibt die ganze Datei zurück, ohne Sperre. Schreibt dazwischen ein Phasenwechsel, setzt `_claim_store` den alten Stand zurück (beobachtet in CI: `phase phase8_complete` mit Exit 0, danach `phase7_validate`; Test `test_briefing_bleibt_gueltig_und_phase8_klappt` wackelt). Neu laufen `_claim_store`, die Schreibstelle von `_save_active` und `post_bash._record_test_run` unter einer gemeinsamen exklusiven Dateisperre `<state>.json.lock`. Zusätzlich übernimmt `_save_active` einen vorhandenen `issue_claim` frisch von der Platte, damit umgekehrt kein Registrierungs-Eintrag verloren geht (sonst ggf. zweiter Issue-Kommentar).

## Source

- **File:** `core/hooks/workflow.py`, `core/hooks/post_bash.py`
- **Identifier:** `_save_active`, `_claim_store`, neue Hilfsfunktion `_state_lock` (workflow.py); `_record_test_run` (post_bash.py)

## Dependencies

| Entity | Type | Purpose |
|--------|------|---------|
| `herdr_bridge._pp_flock(path)` (`core/hooks/herdr_bridge.py:569`) | function | Exklusive Sperre `<path>.lock` per `fcntl.flock`, max. ~2 s, liefert None bei Zeitüberschreitung oder ohne `fcntl` (fail-open); unverändert wiederverwendet |
| `workflow._store_issue_brief` (`workflow.py:1941`) | function | Vorhandenes Nutzungsmuster der Sperre (Import in `try`, `os.close(fd)` in `finally`); Vorlage |
| `workflow._atomic_write`, `workflow._read_workflow`, `workflow._workflow_file` | function | Atomares Schreiben, Lesen mit Quellprüfung, Pfad der State-Datei; unverändert |
| `workflow._claim_catch_up`, `_claim_refresh`, `_spawn_claim_sync` (#461) | function | Einzige Aufrufer von `_claim_store`; Hintergrundprozess ist die belegte Ursache; unverändert |
| `workflow._claim_on_start` (:3732), `_claim_release` (:3832) | function | Setzen `issue_claim` bewusst; schreiben über `_atomic_write` in `cmd_start` (:3944), `cmd_ship_status` (:5648) bzw. ins Archiv (`cmd_abandon` :5421), nicht über `_save_active`; unverändert |
| `workflow._herdr`, `workflow._write_handoff_file` | function | Seitenleiste und Übergabe-Datei nach dem Speichern; laufen bewusst außerhalb der Sperre |
| `hook_utils.read_state_json`, `UnsafeStateError` | function | Lesen in `_record_test_run`; unverändert |
| `tests/test_spec_freeze_partial_hash_439.py::test_briefing_bleibt_gueltig_und_phase8_klappt` | test | Ursprünglich wackeliger Test; unverändert, muss grün bleiben |
| `docs/context/flaky-claim-race-737.md` | doc | Belegte Ursache, Nachstellung, Variantenbewertung (Entscheidung A+) |
| Issue #737, #461, #859 | issue | Auftrag; Registrierung am Issue (Ursprung des Hintergrundprozesses); Folge-Issue für weitere Schreiber |

## Scope

### Affected Files

| File | Change Type | Description |
|------|-------------|-------------|
| core/hooks/workflow.py | MODIFY | Neue Hilfsfunktion `_state_lock(path)` (Kontextmanager um `herdr_bridge._pp_flock`, fail-open); `_claim_store` liest, ändert und schreibt unter der Sperre; `_save_active` schreibt unter der Sperre, übernimmt dort `issue_claim` von der Platte (abschaltbar per Parameter `claim_from_disk`), `_herdr`/`_write_handoff_file` danach außerhalb der Sperre |
| core/hooks/post_bash.py | MODIFY | `_record_test_run`: Lesen und Schreiben unter `herdr_bridge._pp_flock(wf_file)`, fail-open |
| tests/test_state_write_lock_737.py | CREATE | Deterministische Tests zu AC-1 bis AC-8 (Events/Threads, keine Zufallszeiten, kein Netz) |
| CHANGELOG.md | MODIFY | Eintrag 4.48.25 mit Verweis auf #737 |
| .claude-plugin/plugin.json | MODIFY | Version 4.48.24 → 4.48.25 |
| CLAUDE.md | MODIFY | Versionszeile 4.48.25 |

Nicht geändert: `herdr_bridge.py`, `issue_claim.py`, `cmd_start`, `cmd_ship_status`, `cmd_abandon`, der Test aus #439, `hooks/hooks.json`.

### Estimated Changes

- Files: 2 Hooks, 1 neue Testdatei, 3 Versions-/Doku-Dateien
- LoC: ca. +35/-8 App-Code (workflow.py ca. 27, post_bash.py ca. 8), Tests ca. +220
- Risk Level: LOW (fail-open, Zeitgrenze ~2 s, keine neue Abhängigkeit, kein neues Format)

### Out of Scope

- Folge-Issue #859: weitere Schreiber ohne Sperre (`reset_status_note_marker` :1613, `handoff_same` :7463, `cmd_ship_status` :5648, `cmd_deploy_status` :5768, `cmd_waiting` :5866).
- Variante C (`issue_claim` als eigene Sidecar-Datei): erst, falls `issue_claim` künftig häufiger aus Hintergrundprozessen geschrieben wird.
- Zusammenführen weiterer Felder in `_save_active` (z. B. `last_test_run`): `_save_active` schreibt weiterhin seinen vollständigen Speicherstand; nur `issue_claim` wird von der Platte übernommen.

## Implementation Details

1. **Hilfsfunktion `_state_lock(path)`** (workflow.py, Kontextmanager, ca. 10 Zeilen): importiert `herdr_bridge` in `try` und ruft `_pp_flock(path)`; jede Ausnahme oder Rückgabe None → ohne Sperre weiter (fail-open). Im `finally` `os.close(fd)`, wenn eine Sperre gehalten wurde. Sperrdatei ist die Sidecar-Datei `<name>.json.lock` neben der State-Datei; Verzeichnis-Listings der Workflows nutzen `*.json` und sehen sie nicht.
2. **`_claim_store(name, claim)`**: `path.exists()`-Prüfung, `_read_workflow(path)`, `data["issue_claim"] = claim` und `_atomic_write(path, data)` stehen gemeinsam im `with _state_lock(path):`. Kein Netzaufruf innerhalb (`mod.register`, `mod.remote_status`, `mod.refresh` laufen vorher in den Aufrufern).
3. **`_save_active(data, claim_from_disk=True)`**:
   - `last_updated` setzen, dann `with _state_lock(_workflow_file(name)):`
     - wenn `claim_from_disk` gilt: State-Datei frisch lesen; hat die Platte ein `issue_claim` vom Typ dict, wird es in `data["issue_claim"]` übernommen. Lesefehler jeder Art (fehlende Datei, kaputtes JSON, `UnsafeStateError`) → Speicherstand bleibt, Schreiben läuft weiter.
     - `_atomic_write(path, data)`.
   - Nach Verlassen der Sperre: `_herdr("report", data)` und `_write_handoff_file(data)` wie bisher.
   - **Regel für bewusste Claim-Änderungen (`start`/`release`):** Geprüft: `_claim_on_start` (:3732) wird in `cmd_start` vor `_atomic_write(wf_file, data)` (:3944) aufgerufen; `_claim_release` (:3832) wird in `cmd_ship_status` vor `_atomic_write(path, data)` (:5648) und in `cmd_abandon` vor dem Archiv-Schreiben (:5421, danach wird die State-Datei gelöscht) aufgerufen. Keiner dieser Wege läuft über `_save_active`; ihre Änderung steht danach auf der Platte und wird von späteren `_save_active`-Aufrufen gerade übernommen (statt von einem älteren Speicherstand überschrieben). Kein heutiger `_save_active`-Aufrufer setzt `issue_claim`. Für künftige Aufrufer, die `issue_claim` bewusst im Speicher ändern und über `_save_active` schreiben, gilt: sie übergeben `claim_from_disk=False`; dann wird der Speicherstand unverändert geschrieben. Der Docstring von `_save_active` nennt diese Regel.
4. **`post_bash._record_test_run`**: Nach `wf_file.exists()` wird `fd = herdr_bridge._pp_flock(wf_file)` in `try` geholt (Import-Fehler → None); Lesen, Setzen von `last_test_run` und `_atomic_write` stehen im `try`, `os.close(fd)` im `finally`. Bestehende Fehlerbehandlung (`OSError`, `JSONDecodeError`, `UnsafeStateError` → still, nicht zurückschreiben) bleibt.
5. **Grenzen der Sperre:** Sie umfasst nur Lesen und Schreiben der State-Datei, nie `_herdr`, `_write_handoff_file` oder Netzaufrufe. Keine Reentranz: kein Aufrufer hält bereits eine Sperre auf die State-Datei (geprüft); `flock` sperrt je geöffneter Datei, daher würde ein zusätzliches Umschließen von `_save_active` mit derselben Sperre im selben Prozess sich selbst 2 s blockieren; der Docstring von `_state_lock` sagt das. Zeitgrenze ~2 s aus `_pp_flock`, danach bewusst ohne Sperre weiter.
6. **Version:** 4.48.25 (Patch) in `.claude-plugin/plugin.json` und CLAUDE.md-Versionszeile, CHANGELOG-Eintrag mit Verweis auf #737.

## Expected Behavior

- **Input:** Gleichzeitige Schreiber auf dieselbe State-Datei: Phasenwechsel und andere Befehle über `_save_active`, Hintergrund-Registrierung über `_claim_store`, Hook `post_bash` über `_record_test_run`
- **Output:** Kein Schreiber setzt den Stand eines anderen mehr zurück, solange beide die Sperre nutzen; der Phasenwechsel bleibt erhalten, ein aktiver Registrierungs-Eintrag auf der Platte bleibt erhalten
- **Side effects:** Neue Sidecar-Datei `.claude/workflows/<name>.json.lock` (leer, bleibt liegen); ein Schreiber wartet höchstens ~2 s auf die Sperre

## Known Limitations

- Fail-open: Wird die Sperre länger als ~2 s gehalten oder fehlt `fcntl` (Windows), wird ohne Sperre geschrieben; das alte Rennen ist dann wieder möglich (bewusst: ein Phasenwechsel hängt nie).
- `_save_active` schreibt weiter seinen vollständigen Speicherstand; ein zwischen seinem Lesen und Schreiben gesetztes `last_test_run` kann verloren gehen (wird beim nächsten Testlauf neu geschrieben). Nur `issue_claim` wird zusammengeführt.
- Die in #859 genannten Schreiber bleiben vorerst ohne Sperre.
- Die Sidecar-Datei wird beim Archivieren/Löschen eines Workflows nicht entfernt (harmlos, leer).

## Definition of Done

Fertig ist diese Änderung, wenn:

- [ ] Jede Acceptance Criterion unten ist durch einen automatischen Test belegt
- [ ] Ein Phasenwechsel geht nicht mehr verloren, wenn gleichzeitig die Registrierung am Issue im Hintergrund schreibt (Beleg: AC-1), und der ursprünglich wackelige Test bleibt grün (AC-8)
- [ ] Keine bestehende Funktion ist dabei kaputtgegangen (Regressionslauf `pytest -n 4 tests/` grün), Version 4.48.25 veröffentlicht

## Acceptance Criteria

- **AC-1:** Given ein Workflow-State in `phase7_validate` und `_claim_store` wird direkt nach dem Lesen per Event angehalten / When parallel in einem Thread `_save_active` mit `current_phase = phase8_complete` läuft und `_claim_store` danach freigegeben wird / Then wartet `_save_active`, bis `_claim_store` geschrieben hat, und auf der Platte steht am Ende `current_phase == "phase8_complete"` und der neue `issue_claim` (ohne Fix: `phase7_validate`, RED)
  - Test: tests/test_state_write_lock_737.py::test_claim_store_race_keeps_phase8

- **AC-2:** Given der Test hält die Sperre `<state>.json.lock` per `fcntl.flock` / When `_claim_store` in einem Thread startet / Then ist die State-Datei nach 0,3 s noch unverändert; nach Freigabe der Sperre endet der Thread binnen 1 s und der neue `issue_claim` steht auf der Platte
  - Test: tests/test_state_write_lock_737.py::test_held_lock_blocks_claim_store

- **AC-3:** Given der Test hält die Sperre dauerhaft / When `_save_active` mit neuer Phase aufgerufen wird / Then kehrt der Aufruf nach höchstens 2,5 s zurück und die neue Phase steht trotzdem auf der Platte (fail-open nach Zeitgrenze)
  - Test: tests/test_state_write_lock_737.py::test_save_active_fails_open_after_timeout

- **AC-4:** Given auf der Platte steht `issue_claim` mit `status: aktiv` und `comment_id`, der Speicherstand hat keinen bzw. einen älteren `issue_claim` (`pending`) / When `_save_active(data)` schreibt / Then steht auf der Platte weiter der aktive `issue_claim`, die übrigen Felder kommen aus dem Speicherstand; hat die Platte keinen `issue_claim`, bleibt der des Speichers
  - Test: tests/test_state_write_lock_737.py::test_save_active_keeps_active_claim_from_disk

- **AC-5:** Given `cmd_ship_status done` hat über `_claim_release` (mit gefälschtem `issue_claim`-Modul, ohne Netz) einen freigegebenen `issue_claim` auf die Platte geschrieben / When danach `_save_active` mit einem älteren Speicherstand (`status: aktiv`) schreibt, und separat `_save_active(data, claim_from_disk=False)` mit einem im Speicher bewusst geänderten `issue_claim` / Then bleibt im ersten Fall der freigegebene Eintrag auf der Platte und im zweiten Fall steht der im Speicher gesetzte Eintrag auf der Platte
  - Test: tests/test_state_write_lock_737.py::test_deliberate_claim_change_stays_effective

- **AC-6:** Given `post_bash._record_test_run` wird direkt nach dem Lesen des States (`phase7_validate`) per Event angehalten / When parallel `_save_active` mit `phase8_complete` läuft und `_record_test_run` danach freigegeben wird / Then steht auf der Platte am Ende `current_phase == "phase8_complete"` (ohne Fix: `phase7_validate`, RED)
  - Test: tests/test_state_write_lock_737.py::test_record_test_run_does_not_lose_phase

- **AC-7:** Given `_herdr` und `_write_handoff_file` sind im Test durch Prüfer ersetzt, die per `flock(LOCK_EX | LOCK_NB)` auf `<state>.json.lock` testen / When `_save_active` läuft / Then gelingt die Prüfung in beiden (Sperre schon freigegeben), und nach Rückkehr von `_save_active`, `_claim_store` und `_record_test_run` ist die Sperre ebenfalls frei
  - Test: tests/test_state_write_lock_737.py::test_lock_never_spans_herdr_handoff_and_is_released

- **AC-8:** Given der unveränderte Test aus #439 / When `pytest tests/test_spec_freeze_partial_hash_439.py::test_briefing_bleibt_gueltig_und_phase8_klappt` zusammen mit den neuen Tests läuft / Then ist er grün, und `.claude-plugin/plugin.json`, CLAUDE.md und CHANGELOG nennen 4.48.25 mit #737
  - Test: tests/test_state_write_lock_737.py::test_original_flaky_test_and_version_consistent

## Test Plan

Automatische Tests ohne Netz, mit tmp-Projekt (`.claude/workflows/<name>.json`), `workflow` und `post_bash` in-process importiert, Ablaufsteuerung über `threading.Event` statt Wartezeiten (Ausnahme: AC-2 prüft „noch nicht geschrieben" nach 0,3 s, AC-3 misst die Zeitgrenze). Das Anhalten nach dem Lesen geschieht durch Ersetzen von `workflow._read_workflow` bzw. `post_bash.read_state_json` mit einer Hülle, die nach dem echten Lesen auf ein Event wartet (Vorlage: Scratch `race_demo.py` aus der Analyse).

- GIVEN `_claim_store` angehalten nach dem Lesen WHEN parallel `_save_active(phase8)` THEN `phase8_complete` bleibt (AC-1, RED ohne Fix)
- GIVEN gehaltene Sperre WHEN `_claim_store` THEN schreibt erst nach Freigabe (AC-2)
- GIVEN dauerhaft gehaltene Sperre WHEN `_save_active` THEN schreibt nach ≤ 2,5 s trotzdem (AC-3)
- GIVEN aktiver Claim auf der Platte WHEN `_save_active` mit älterem Speicherstand THEN aktiver Claim bleibt (AC-4)
- GIVEN Freigabe per `ship-status done` bzw. `claim_from_disk=False` WHEN `_save_active` THEN bewusste Änderung bleibt wirksam (AC-5)
- GIVEN `_record_test_run` angehalten nach dem Lesen WHEN parallel `_save_active(phase8)` THEN `phase8_complete` bleibt (AC-6, RED ohne Fix)
- GIVEN Prüfer in `_herdr`/`_write_handoff_file` WHEN `_save_active` THEN Sperre dort frei und nach Rückkehr frei (AC-7)
- GIVEN Test aus #439 WHEN Lauf THEN grün; Version konsistent (AC-8)

Läufe:

- `pytest tests/test_state_write_lock_737.py tests/test_spec_freeze_partial_hash_439.py` (RED zuerst, dann GREEN)
- Regressionslauf `pytest -n 4 tests/`
- `python3 -m py_compile core/hooks/workflow.py core/hooks/post_bash.py`

## Architektur-Entscheidung (ADR)

- **ADR-Nr.:** keine
- **Rationale:** Fehlerbehebung mit einem im Repo bereits etablierten Muster (`herdr_bridge._pp_flock`, genutzt in `_store_issue_brief` und `_pp_set_entry`), kein neues Format, kein neuer Hook, keine neue Config. Gewählt Variante A+ (Sperre um `_claim_store`, `_save_active`, `_record_test_run`; `issue_claim` von der Platte übernehmen); verworfen B (nur Test anpassen, verdeckt den echten Fehler), C (Sidecar-Datei für `issue_claim`, großer Umbau mit Migration) und D (Compare-and-Swap auf `last_updated`, verkleinert das Fenster nur). Reversibel durch Entfernen der Sperre.

## Changelog

- 2026-12-09: Initial spec created
