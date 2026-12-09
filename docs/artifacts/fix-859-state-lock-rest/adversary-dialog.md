# Adversary Dialog — fix-859-state-lock-rest
Spec: docs/specs/fix-859-state-lock-rest.md
Datum: 2026-12-09 04:02

## Checkliste
- [x] **Input:** Aufruf einer der fünf Stellen, während ein anderer Schreiber die Sperre hält oder nach dem Lesen der Stelle ein Feld (z. B. `issue_claim`, `current_phase`) auf die Platte schreibt.
- [x] **Output:** Die Stelle wartet auf die Sperre (max ~2 s, dann fail-open ohne Sperre) und schreibt ihre Felder auf den frischen Stand; fremde Felder bleiben erhalten.
- [x] **Side effects:** keine neuen; Lock-Datei `<state>.json.lock` wie bei #737.
- [x] AC-1: Hält ein anderer Prozess die Sperre, schreibt `cmd_waiting` erst nach deren Freigabe; ein in der Zwischenzeit auf die Platte geschriebenes `issue_claim` bleibt nach dem Aufruf erhalten.
- [x] AC-2: Dasselbe für `cmd_deploy_status` (Feld `deploy_status` gesetzt, fremdes `issue_claim` erhalten).
- [x] AC-3: Dasselbe für `cmd_ship_status running` (Feld `ship_status` gesetzt, fremdes `issue_claim` erhalten); bei `done` mit Freigabe gewinnt der freigegebene `issue_claim`, die Freigabe läuft nicht unter der Sperre.
- [x] AC-4: `reset_status_note_marker` wartet auf eine gehaltene Sperre und erhält ein in der Zwischenzeit geschriebenes fremdes Feld; Marker der Sitzung entfernt, Rückgabe True.
- [x] AC-5: `_handoff_same_start` schreibt `handoff_same`/`waiting_on` erst nach Freigabe der Sperre und erhält ein in der Zwischenzeit geschriebenes fremdes Feld; `start_session` wird nicht unter der Sperre aufgerufen.
- [x] AC-6: Ohne fremde Sperre schreibt jede Stelle sofort (fail-open-Verhalten von #737 unverändert, keine 2-s-Verzögerung); nach jedem Aufruf ist die Sperre frei.
- [x] AC-7: Versionsnummer 4.48.26 in `plugin.json`, `CLAUDE.md`, CHANGELOG-Eintrag mit #859. (tatsächlich 4.48.27, siehe F002)

## Dialog

### Runde 1
**Adversary:** Behauptung: alle fünf Stellen lesen frisch unter `_state_lock`, setzen nur eigene Felder, schreiben unter derselben Sperre; Netz/herdr außerhalb. Belege je Stelle mit Codezeile und Test, die zuerst rot war.
**Implementierer:** (aus Code und Artefakten nachvollzogen)
- `_patch_state` core/hooks/workflow.py:2470-2480: `with _state_lock(path)` umschließt `_read_workflow` -> `apply` -> `_atomic_write`; Rückgabe des frischen Stands nach Freigabe.
- `reset_status_note_marker` workflow.py:1626-1635: Lesen/Filtern/Schreiben im `with`; frühe `return False` verlassen den Kontextmanager, `finally: os.close(fd)` (workflow.py:2464-2466) gibt frei; äußeres `except Exception: return False` bleibt (wirft nie).
- `cmd_waiting` workflow.py:5938-5951, `cmd_deploy_status` workflow.py:5833-5845: Werte (`line`, `at`, `note`) vor der Sperre berechnet, `apply` setzt nur eigene Felder; `_herdr("report")` nach `_patch_state` mit frischem Stand, außerhalb der Sperre. Ausgabe `WAITING_ON=`/`DEPLOY_STATUS=` unverändert.
- `cmd_ship_status` -> `_ship_write` workflow.py:5692, 5702-5727: `_claim_release` (Netz) vor `_patch_state`; `deepcopy` des Claims vor der Freigabe, damit auch eine In-place-Mutation durch `mod.release` als Änderung erkannt wird; nur bei `changed` ersetzt der freigegebene Claim den der Platte. `_herdr` und `_ship_finalize` erhalten den frischen Stand (workflow.py:5692-5699).
- `_handoff_same_start` workflow.py:7538-7560: `start_session` vor jeder Sperre, `apply` schreibt `handed_over_panes`/`handoff_same`/`waiting_on` unter der Sperre.
- RED belegt: docs/artifacts/fix-859-state-lock-rest/red.txt — 8 failed (AC-1..AC-5, AC-7), 2 passed (AC-6 Regressionsschutz, Freigabe nicht unter Sperre). GREEN: 18 passed in tests/test_state_write_lock_859.py + tests/test_state_write_lock_737.py.

### Runde 2
**Adversary:** Angriff auf Reentranz, Netz unter Sperre, Fehlerpfade, Archivziel, Finalize, Ausgabeformat.
**Implementierer / Befund:**
- Reentranz (Selbstblockade ~2 s): Alle Aufrufer von `_patch_state`/`reset_status_note_marker`/`_handoff_same_start` per grep geprüft (workflow.py:1626, 5692, 5844, 5946, 7559; session_banner.py:616; Aufrufer von `_handoff_same_start` bei 7619 und 7714 halten keine Sperre). Die `apply`-Funktionen rufen nur `_one_line` und Listen-/Dict-Operationen: keine Sperre, kein Netz, kein herdr. `_ship_finalize` -> `_finalize_archive` läuft nach Freigabe. Der AC-6-Test misst < 1,0 s je Stelle und würde eine Verschachtelung (>= 2 s) erkennen. Keine Selbstblockade.
- Netz/herdr unter der Sperre: `_claim_release` (workflow.py:5712) und `start_session` (workflow.py:7537) vor `_patch_state`; Tests prüfen mit eigenem Deskriptor `_lock_is_free` im Aufruf (release_lock_free/start_lock_free True).
- Fehlerpfad `_read_workflow` wirft unter der Sperre: Exception läuft durch das `with`, `finally` schließt fd -> Sperre frei. Bei reset -> False (wie vorher). Bei CLI-Befehlen -> Traceback/Exit 1; vorher konnte derselbe Fall nicht auftreten, weil die Datei blind überschrieben wurde -> F001 (LOW).
- Archiviertes Ziel (`ship-status done` per Archiv-Fallback, `deploy-status <nr>` im Archiv): `_patch_state` arbeitet auf dem Archivpfad und legt `_archive/<name>.json.lock` an. tests/test_ship_status_finalize_691.py musste dafür die Archivliste um `.lock` filtern -> F003 (LOW). Alle produktiven Archiv-Leser nutzen `glob("*.json")` (`_ship_fallback_target`, scripts/ship.py:158, scripts/token_report.py:376/395); `.claude/workflows/` steht in .gitignore:38.
- Verlorene Felder: `last_updated` wurde schon vorher an diesen Stellen nicht gesetzt (unverändert). Kein eigenes Feld fehlt: ship (`ship_status`, `ship_at`, `ship_note`, ggf. `issue_claim`), deploy (`deploy_status`, `deploy_at`, `deploy_note`), waiting (`waiting_on`), handoff (`handed_over_panes`, `handoff_same`, `waiting_on`).
- Ausgabeformat/Exit-Codes: Zeilen `SHIP_STATUS=`, `DEPLOY_STATUS=`, `WAITING_ON=` unverändert (workflow.py:5697, 5845, 5951); Usage-/Exit-1-Pfade unverändert.
- Eine Probe per Skript (Datei verschwindet zwischen Ziel-Lesen und Patch) wurde von der Umgebung blockiert; F001 ist daher aus dem Code bewertet (hook_utils.read_state_json:1807: fehlende Datei -> FileNotFoundError).

## Findings

Finding:
  ID: F001
  Severity: LOW
  Category: edge_case
  Code reference: core/hooks/workflow.py:2477
  Description: `_patch_state` liest unter der Sperre neu. Verschwindet die State-Datei zwischen der Zielermittlung (`_status_target`/`_read_active`) und dem Patch (z. B. archiviert `complete` parallel), wirft `_read_workflow` FileNotFoundError -> Traceback, Exit 1 bei `waiting`/`deploy-status`/`ship-status`. Bei `ship-status done` ist die Freigabe am Issue dann schon erfolgt, aber nicht im State vermerkt.
  Spec requirement: Implementation Details — "Ausgaben ... und Exit-Codes unverändert"
  Conflict: Nur in einem engen Wettlauf; vorher wurde in diesem Fall die Arbeitsdatei stillschweigend wieder angelegt (Zombie), was schlechter war. Kein Spec-Bruch im Normalbetrieb.
  Remediation: optional `FileNotFoundError` in den CLI-Befehlen abfangen und klar melden; nicht blockierend.

Finding:
  ID: F002
  Severity: LOW
  Category: spec_violation
  Code reference: core/hooks/workflow.py:2470
  Description: Spec AC-7/Scope/DoD nennen 4.48.26; ausgeliefert wird 4.48.27 (plugin.json, CLAUDE.md, README konsistent 4.48.27; CHANGELOG `[4.48.27]` nennt #859). 4.48.26 ist durch #827 belegt.
  Spec requirement: AC-7 — Versionsnummer 4.48.26
  Conflict: Der Wortlaut der Spec ist veraltet (Merge-Artefakt, vom Orchestrator angekündigt); der Test prüft `>= 4.48.27` und Gleichheit plugin.json/CLAUDE.md.
  Remediation: Spec-Text AC-7/Scope/DoD auf 4.48.27 nachziehen.

Finding:
  ID: F003
  Severity: LOW
  Category: edge_case
  Code reference: core/hooks/workflow.py:2476
  Description: Bei archiviertem Ziel entsteht neu `_archive/<name>.json.lock`; #737 legte Sperrdateien nur neben laufenden States an. tests/test_ship_status_finalize_691.py wurde angepasst, um `.lock` auszufiltern.
  Spec requirement: Side effects — "keine neuen; Lock-Datei `<state>.json.lock` wie bei #737"
  Conflict: Formal dieselbe Konvention (Sperrdatei neben dem State), praktisch ein neuer Ort; kein produktiver Leser betroffen (alle `*.json`-Globs), Ordner ignoriert. Sperrdateien werden nie aufgeräumt (wie bei #737).
  Remediation: keine nötig; ggf. unter Known Limitations erwähnen.

## Confirmations

Confirmation:
  AC: Input/Output
  Code reference: core/hooks/workflow.py:2476
  Evidence: `_patch_state` hält `_state_lock` um frisches Lesen, `apply` und Schreiben; `_pp_flock` wartet max ~2 s, dann fail-open (herdr_bridge.py:576-588, unverändert).
  Status: CONFIRMED

Confirmation:
  AC: Side effects
  Code reference: core/hooks/workflow.py:2449
  Evidence: `_state_lock` unverändert, Lock-Datei `<state>.json.lock`; keine weiteren Seiteneffekte (siehe F003 zum Archivordner).
  Status: CONFIRMED

Confirmation:
  AC: AC-1
  Code reference: core/hooks/workflow.py:5946
  Evidence: `cmd_waiting` schreibt über `_patch_state`; test_waiting_waits_for_lock_and_keeps_foreign_field rot -> grün.
  Status: CONFIRMED

Confirmation:
  AC: AC-2
  Code reference: core/hooks/workflow.py:5844
  Evidence: `cmd_deploy_status` über `_patch_state`; test_deploy_status_waits_for_lock_and_keeps_foreign_field rot -> grün.
  Status: CONFIRMED

Confirmation:
  AC: AC-3
  Code reference: core/hooks/workflow.py:5702
  Evidence: `_ship_write`: Freigabe vor der Sperre, `changed`-Logik mit deepcopy; Tests running/done/skipped und release_not_under_lock grün. Aufruf in cmd_ship_status bei Zeile 5692; `_ship_finalize` (Zeile 5730) erhält den frischen Stand, test_ship_status_finalize_691 grün.
  Status: CONFIRMED

Confirmation:
  AC: AC-4
  Code reference: core/hooks/workflow.py:1626
  Evidence: `with _state_lock(path)` um Lesen/Filtern/Schreiben; test_reset_status_note_marker_waits_for_lock (Rückgabe True, Marker weg, Claim erhalten) grün.
  Status: CONFIRMED

Confirmation:
  AC: AC-5
  Code reference: core/hooks/workflow.py:7559
  Evidence: `start_session` vor `_patch_state`; test_handoff_same_start_waits_for_lock grün, start_lock_free True.
  Status: CONFIRMED

Confirmation:
  AC: AC-6
  Code reference: core/hooks/workflow.py:2470
  Evidence: keine Verschachtelung bei allen Aufrufern; test_without_foreign_lock_writes_immediately_and_frees_lock (< 1 s je Stelle, Sperre danach frei) grün.
  Status: CONFIRMED

Confirmation:
  AC: AC-7
  Code reference: core/hooks/workflow.py:2470
  Evidence: plugin.json 4.48.27, CLAUDE.md:5 und README.md:5 4.48.27, CHANGELOG `[4.48.27]` mit #859; test_version_bumped_and_changelog_mentions_859 grün. Abweichung vom Spec-Wortlaut siehe F002 (angekündigtes Merge-Artefakt).
  Status: CONFIRMED

## Herkunft der Vorbedingungen

kein Sprachprofil konfiguriert (`precondition_origins.default_lang`)

## Verdict

═══════════════════════════════════════
VERDICT: VERIFIED
═══════════════════════════════════════
The implementation withstood adversary testing.
Tests: 5014 passed, 0 failed, 7 übersprungen, 2 xfailed (pytest -n 4 tests/, docs/artifacts/fix-859-state-lock-rest/test-run-output.txt)
Edge cases: Reentranz, Netz/herdr unter Sperre, Fehlerpfade, Archivziel, _ship_finalize, Ausgabe/Exit-Code geprüft; nur LOW-Befunde F001-F003, keiner blockierend
Regressions: keine (#737, #550, #612, #691, #696/#774/#815, #740 grün)
Checklist: 10/10 points proven

## Geprüfte Dateien

- sha256:ceb03790e305c9c88724f2e0e1f2bcc6451bf7974b006e90e905f88e57692e00  core/hooks/workflow.py

## Prüfbasis

- base: 68ae997e8cec01387fea684c816ab145ec6b77e2
- blob:f4dbe7432f7ce91c2b854bc46af85c26f791e4e9  core/hooks/workflow.py
- fp:862f7ce1602a5942f0f5908915e91dabaaf66af3b43178a1da40f40674aff7e9  core/hooks/workflow.py

## Geprüfte Dateien

- sha256:ceb03790e305c9c88724f2e0e1f2bcc6451bf7974b006e90e905f88e57692e00  core/hooks/workflow.py

## Prüfbasis

- base: 68ae997e8cec01387fea684c816ab145ec6b77e2
- blob:f4dbe7432f7ce91c2b854bc46af85c26f791e4e9  core/hooks/workflow.py
- fp:862f7ce1602a5942f0f5908915e91dabaaf66af3b43178a1da40f40674aff7e9  core/hooks/workflow.py
