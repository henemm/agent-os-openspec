# Adversary Dialog — flaky-claim-race-737
Spec: docs/specs/fix-737-state-write-lock.md
Datum: 2026-12-09 02:21

## Checkliste
- [x] **Input:** Gleichzeitige Schreiber auf dieselbe State-Datei: Phasenwechsel und andere Befehle über `_save_active`, Hintergrund-Registrierung über `_claim_store`, Hook `post_bash` über `_record_test_run`
- [x] **Output:** Kein Schreiber setzt den Stand eines anderen mehr zurück, solange beide die Sperre nutzen; der Phasenwechsel bleibt erhalten, ein aktiver Registrierungs-Eintrag auf der Platte bleibt erhalten
- [x] **Side effects:** Neue Sidecar-Datei `.claude/workflows/<name>.json.lock` (leer, bleibt liegen); ein Schreiber wartet höchstens ~2 s auf die Sperre
- [x] **AC-1:** Given ein Workflow-State in `phase7_validate` und `_claim_store` wird direkt nach dem Lesen per Event angehalten / When parallel in einem Thread `_save_active` mit `current_phase = phase8_complete` läuft und `_claim_store` danach freigegeben wird / Then wartet `_save_active`, bis `_claim_store` geschrieben hat, und auf der Platte steht am Ende `current_phase == "phase8_complete"` und der neue `issue_claim` (ohne Fix: `phase7_validate`, RED)
- [x] **AC-2:** Given der Test hält die Sperre `<state>.json.lock` per `fcntl.flock` / When `_claim_store` in einem Thread startet / Then ist die State-Datei nach 0,3 s noch unverändert; nach Freigabe der Sperre endet der Thread binnen 1 s und der neue `issue_claim` steht auf der Platte
- [x] **AC-3:** Given der Test hält die Sperre dauerhaft / When `_save_active` mit neuer Phase aufgerufen wird / Then kehrt der Aufruf nach höchstens 2,5 s zurück und die neue Phase steht trotzdem auf der Platte (fail-open nach Zeitgrenze)
- [x] **AC-4:** Given auf der Platte steht `issue_claim` mit `status: aktiv` und `comment_id`, der Speicherstand hat keinen bzw. einen älteren `issue_claim` (`pending`) / When `_save_active(data)` schreibt / Then steht auf der Platte weiter der aktive `issue_claim`, die übrigen Felder kommen aus dem Speicherstand; hat die Platte keinen `issue_claim`, bleibt der des Speichers
- [x] **AC-5:** Given `cmd_ship_status done` hat über `_claim_release` (mit gefälschtem `issue_claim`-Modul, ohne Netz) einen freigegebenen `issue_claim` auf die Platte geschrieben / When danach `_save_active` mit einem älteren Speicherstand (`status: aktiv`) schreibt, und separat `_save_active(data, claim_from_disk=False)` mit einem im Speicher bewusst geänderten `issue_claim` / Then bleibt im ersten Fall der freigegebene Eintrag auf der Platte und im zweiten Fall steht der im Speicher gesetzte Eintrag auf der Platte
- [x] **AC-6:** Given `post_bash._record_test_run` wird direkt nach dem Lesen des States (`phase7_validate`) per Event angehalten / When parallel `_save_active` mit `phase8_complete` läuft und `_record_test_run` danach freigegeben wird / Then steht auf der Platte am Ende `current_phase == "phase8_complete"` (ohne Fix: `phase7_validate`, RED)
- [x] **AC-7:** Given `_herdr` und `_write_handoff_file` sind im Test durch Prüfer ersetzt, die per `flock(LOCK_EX | LOCK_NB)` auf `<state>.json.lock` testen / When `_save_active` läuft / Then gelingt die Prüfung in beiden (Sperre schon freigegeben), und nach Rückkehr von `_save_active`, `_claim_store` und `_record_test_run` ist die Sperre ebenfalls frei
- [x] **AC-8:** Given der unveränderte Test aus #439 / When `pytest tests/test_spec_freeze_partial_hash_439.py::test_briefing_bleibt_gueltig_und_phase8_klappt` zusammen mit den neuen Tests läuft / Then ist er grün, und `.claude-plugin/plugin.json`, CLAUDE.md und CHANGELOG nennen 4.48.25 mit #737

## Dialog

### Runde 1
**Adversary:** Behauptung: Lost Update zwischen `_claim_store` (Hintergrundprozess), `_save_active` und `post_bash._record_test_run` ist durch eine gemeinsame Sidecar-Sperre `<state>.json.lock` beseitigt; `_save_active` übernimmt `issue_claim` von der Platte. Ich fordere je Punkt Beweis und versuche zu brechen:
1. Ist die Sperre in beiden Modulen dieselbe Datei (`workflow._workflow_file` vs. `post_bash._root` + Workflow-Ordner)?
2. RED-Beleg: scheitern die neuen Tests gegen den alten Code?
3. Fehlendes Verzeichnis / neuer Workflow beim ersten `_save_active`, kaputtes JSON, Nicht-dict-Claim.
4. Wird die Sperre bei Ausnahmen freigegeben?
5. Läuft der Regressionslauf grün (DoD verlangt `pytest -n 4 tests/` grün)?

**Implementierer (Belege, vom Prüfer selbst erhoben):**
- Pfad-Gleichheit: `_workflows_dir()` = `find_project_root()` + Workflow-Ordner (Code reference: core/hooks/workflow.py:1707), `post_bash` nutzt `_root = find_project_root()` (Code reference: core/hooks/post_bash.py:32) mit demselben Unterpfad; `flock` wirkt ohnehin je Inode. Gleiche Sperre.
- Sperre: `_pp_flock` öffnet `<path>.lock` mit `O_CREAT`, Schleife `LOCK_EX|LOCK_NB` bis 2,0 s, sonst `None` (Code reference: core/hooks/herdr_bridge.py:569). Fehlt das Verzeichnis, scheitert `os.open` -> `None` -> fail-open.
- RED: `git archive HEAD` (Stand vor Fix, Testcommit c3143fd8) in Scratch entpackt, neue Testdatei dagegen: 6 failed, 1 passed (AC-7 vorher trivial grün; AC-3 rot, weil der Test zusätzlich `elapsed >= 1.5` verlangt). AC-1: `phase7_validate` statt `phase8_complete` -> Rennen reproduziert.
- GREEN: `tests/test_state_write_lock_737.py` + `tests/test_spec_freeze_partial_hash_439.py::test_briefing_bleibt_gueltig_und_phase8_klappt` 5x hintereinander: je 9 passed (kein Wackeln).
- Eigene Probe (Scratch `probe.py`, tmp-Projekt):
  - P1 Verzeichnis fehlt, erster `_save_active`: kein Fehler, Datei wird angelegt (fail-open ohne Sperre).
  - P2 Datei fehlt: Schreiben ok, 0,0 s.
  - P3 kaputtes JSON auf der Platte -> `_save_active` schreibt Speicherstand, Sperre danach frei.
  - P4 kaputtes JSON -> `_claim_store` wirft `JSONDecodeError` (wie vor dem Fix), Sperre danach frei (`finally` im Kontextmanager).
  - P5 kaputtes JSON -> `_record_test_run` still, nicht überschrieben, Sperre frei.
  - P6 State ist JSON-Liste -> `_record_test_run` wirft `TypeError` (vorbestehend), Sperre trotzdem frei.
  - P7 Platten-Claim kein dict (`"garbage"`) -> Speicher-Claim bleibt.
  - P8 fremder Prozess hält Sperre 1 s -> `_record_test_run` wartet 1,02 s und schreibt dann.
  - P9 fremder Prozess hält Sperre 4 s -> `_claim_store` schreibt fail-open nach 2,0 s.
- Regressionslauf (gezielt: neue Tests, #439, `test_issue_claim_461.py` und alle 16 Testdateien, die `post_bash`/`_save_active`/`_claim_store` nennen): **4 failed, 447 passed** (`docs/artifacts/flaky-claim-race-737/test-run-output.txt`). Alle 4 Fehler: `sync_skills.py --check: Skills weichen von core/commands ab` — die generierten `skills/*/SKILL.md` tragen noch den Marker `agent-os-openspec 4.48.24`, plugin.json sagt 4.48.25. Ursache ist der Versions-Bump dieser Änderung ohne `python3 scripts/sync_skills.py` -> Finding F001.

### Runde 2
**Adversary:** Nachbohren zu Reentranz, Listings, bewussten Claim-Änderungen, Grenzen der Sperre:
1. Ruft irgendein Aufrufer `_save_active`/`_claim_store` innerhalb einer gehaltenen State-Sperre?
2. Sehen `*.json`-Globs die `.json.lock`-Datei?
3. Überschreibt die Claim-Übernahme eine bewusste Änderung aus `start`/`release`/`abandon`?
4. Liegt `_herdr`/`_write_handoff_file`/Netz innerhalb der Sperre?

**Implementierer (Belege):**
- Reentranz: `_state_lock` wird nur an zwei Stellen benutzt (Code reference: core/hooks/workflow.py:2480 und core/hooks/workflow.py:3783); `_claim_store` hat nur die Aufrufer `_claim_refresh`/`_claim_catch_up` (workflow.py:3797, :3829), die keine Sperre halten; die übrigen `_pp_flock`-Nutzer sperren fremde Dateien (Titel-/Brief-Cache workflow.py:1786/:1949, Auftrag :7238). Innerhalb der Sperre laufen nur `_read_workflow` und `_atomic_write`. Probe P11: absichtliches Verschachteln blockiert sich 2,03 s selbst und schreibt dann (im Docstring dokumentiert, kein Aufrufer tut das).
- Listings: Probe P10 — `glob("*.json")` liefert nur `x.json`, `iterdir` zusätzlich `x.json.lock`. Alle Workflow-Listings in `core/hooks` nutzen `glob("*.json")` (z. B. workflow.py:5544, :5727, :6050, edit_gate.py:242, herdr_bridge.py:1401); kein `iterdir`/`listdir` auf dem Workflow-Ordner gefunden. Die `.tmp`-Dateien aus `post_bash._atomic_write` ebenfalls unberührt.
- Bewusste Claim-Änderungen: `cmd_start` setzt per `_claim_on_start` und schreibt mit `_atomic_write` (Code reference: core/hooks/workflow.py:3983), `cmd_abandon` per `_claim_release` ins Archiv und löscht die State-Datei (workflow.py:5458), `cmd_ship_status` per `_claim_release` + `_atomic_write(path, data)` (workflow.py:5687). Keiner läuft über `_save_active`; `issue_claim` wird sonst nur in `_claim_on_start` (:3771), `_claim_store` (:3787) und `_claim_release` (:3872) gesetzt. Die 21 `_save_active`-Aufrufer setzen `issue_claim` nicht. AC-5-Test deckt ship-status done + `claim_from_disk=False` ab.
- Grenzen: `_herdr("report")` und `_write_handoff_file` stehen nach dem `with`-Block (Code reference: core/hooks/workflow.py:2489); AC-7-Test prüft per `LOCK_NB` in beiden Prüfern -> frei. Netzaufrufe (`mod.register`, `remote_status`, `refresh`) laufen in den Aufrufern vor `_claim_store`.
- Restrisiko (bewusst, Known Limitations): `last_test_run` kann durch `_save_active` weiter verloren gehen; Schreiber aus #859 ohne Sperre; `.lock` bleibt nach Archivieren liegen (P10).

## Prüfpunkte

Confirmation:
  AC: Input
  Code reference: core/hooks/workflow.py:2480
  Evidence: Alle drei Schreiber (`_save_active` :2480, `_claim_store` :3783, `_record_test_run` core/hooks/post_bash.py:156) holen dieselbe Sidecar-Sperre über `herdr_bridge._pp_flock` auf denselben Pfad (workflow.py:1707 / post_bash.py:32).
  Status: CONFIRMED

Confirmation:
  AC: Output
  Code reference: core/hooks/workflow.py:2487
  Evidence: AC-1/AC-6-Tests grün, gegen Alt-Code rot (Phase verloren); `_save_active` übernimmt dict-Claim von der Platte (:2483-2487), AC-4 grün; 5 Wiederholungen ohne Wackeln.
  Status: CONFIRMED

Confirmation:
  AC: Side effects
  Code reference: core/hooks/herdr_bridge.py:569
  Evidence: `_pp_flock` legt `<path>.lock` an (O_CREAT, leer) und wartet max. 2,0 s. Probe P9: fail-open nach 2,0 s; P10: `x.json.lock` bleibt liegen, `*.json`-Globs sehen sie nicht.
  Status: CONFIRMED

Confirmation:
  AC: AC-1
  Code reference: core/hooks/workflow.py:3783
  Evidence: Lesen+Schreiben in `_claim_store` unter `with _state_lock(path)`; test_claim_store_race_keeps_phase8 grün (inkl. `still_waiting`), gegen HEAD-Code rot.
  Status: CONFIRMED

Confirmation:
  AC: AC-2
  Code reference: core/hooks/workflow.py:2448
  Evidence: `_state_lock` hält fd bis `finally`; test_held_lock_blocks_claim_store grün, gegen HEAD rot.
  Status: CONFIRMED

Confirmation:
  AC: AC-3
  Code reference: core/hooks/herdr_bridge.py:576
  Evidence: deadline 2,0 s, danach `None` -> `_state_lock` yieldet ohne Sperre; test_save_active_fails_open_after_timeout grün (1,5 s <= elapsed <= 2,5 s), Probe P9 2,0 s.
  Status: CONFIRMED

Confirmation:
  AC: AC-4
  Code reference: core/hooks/workflow.py:2483
  Evidence: frisches Lesen, nur dict übernommen, Lesefehler -> None (Probe P3 kaputtes JSON, P7 Nicht-dict); test_save_active_keeps_active_claim_from_disk grün (a/b/c).
  Status: CONFIRMED

Confirmation:
  AC: AC-5
  Code reference: core/hooks/workflow.py:2469
  Evidence: Parameter `claim_from_disk=True` mit Docstring-Regel; `cmd_ship_status` schreibt Freigabe direkt (:5687); test_deliberate_claim_change_stays_effective grün.
  Status: CONFIRMED

Confirmation:
  AC: AC-6
  Code reference: core/hooks/post_bash.py:156
  Evidence: Sperre vor `read_state_json`, `os.close(fd)` im `finally` (:171); test_record_test_run_does_not_lose_phase grün, gegen HEAD rot; Probe P8 wartet 1,02 s auf fremden Prozess.
  Status: CONFIRMED

Confirmation:
  AC: AC-7
  Code reference: core/hooks/workflow.py:2489
  Evidence: `_herdr`/`_write_handoff_file` nach dem `with`-Block; test_lock_never_spans_herdr_handoff_and_is_released grün; Proben P3-P6: Sperre auch nach Ausnahmen frei.
  Status: CONFIRMED

Confirmation:
  AC: AC-8
  Code reference: tests/test_state_write_lock_737.py:331
  Evidence: plugin.json/CLAUDE.md/CHANGELOG nennen 4.48.25 + #737; #439-Test unverändert (nicht im Diff) und grün (5 Läufe). Der Versions-Bump bricht aber die Skills-Synchronität -> F001.
  Status: CONFIRMED

## Findings

Finding:
  ID: F001
  Severity: HIGH
  Category: regression
  Code reference: skills/70-deploy/SKILL.md:74
  Description: Der Versions-Bump auf 4.48.25 (.claude-plugin/plugin.json:3) wurde ohne `python3 scripts/sync_skills.py` gemacht. Die generierten Skills enden weiter mit `agent-os-openspec 4.48.24` (alle 15 Skills); `sync_skills.py --check` meldet Drift.
  Evidence: 4 failed in docs/artifacts/flaky-claim-race-737/test-run-output.txt — tests/test_issue_claim_461.py::test_befehlstexte_nennen_uebernehmen_skills_ohne_drift, tests/test_auftrag_551.py::test_command_texts_and_skills_in_sync, tests/test_qa_run_require_404.py::test_generated_copies_in_sync, tests/test_testausgabe_erkennung_275.py::test_report_templates_have_skipped_field_and_skills_in_sync. Reproduktion: `python3 scripts/sync_skills.py --check`.
  Spec requirement: Definition of Done — Regressionslauf `pytest -n 4 tests/` grün, Version 4.48.25 veröffentlicht; CLAUDE.md: skills/*/SKILL.md werden per sync_skills.py generiert.
  Conflict: Regressionslauf ist rot; die Spec-Tabelle "Affected Files" nennt `skills/` nicht, der Bump braucht es aber.
  Remediation: `python3 scripts/sync_skills.py` ausführen (aktualisiert skills/*/SKILL.md auf 4.48.25), Skills mit ausliefern, danach `pytest -n 4 tests/` komplett laufen lassen.

Beobachtung (kein Finding, vorbestehend, nicht durch #737): `_claim_store` wirft bei kaputtem JSON `JSONDecodeError` (P4), `_record_test_run` bei JSON-Liste `TypeError` (P6); beides wie vor dem Fix, Sperre wird jeweils freigegeben.

## Herkunft der Vorbedingungen

kein Sprachprofil konfiguriert (`precondition_origins.default_lang`) — vom Orchestrator wurde keine Tabelle aus `precondition_origins.py` mitgegeben.

## Verdict

═══════════════════════════════════════
VERDICT (Runde 1/2, überholt durch Runde 3): BROKEN
═══════════════════════════════════════
Finding F001: Skills nach Versions-Bump nicht neu generiert, 4 Regressionstests rot
  Severity: HIGH
  Evidence: skills/70-deploy/SKILL.md:74 (4.48.24) vs .claude-plugin/plugin.json:3 (4.48.25)
  Reproduction: python3 scripts/sync_skills.py --check

Kernlogik (#737) hält: AC-1 bis AC-8 belegt, RED gegen Alt-Code nachgewiesen, Edge-Cases (fehlendes Verzeichnis, kaputtes JSON, Ausnahmen, fremder Prozess, Timeout, Listings, Reentranz) ohne Bruch.
Tests: 447 passed, 4 failed, 0 übersprungen (gezielter Lauf)

Ergebnis Runde 1/2: BROKEN (überholt)

### Runde 3 (Nachprüfung F001, letzte Runde)
**Adversary:** Ist F001 behoben? Ich fordere Belege zu (a) den 4 früher roten Tests, (b) einem reinen Versions-Diff in skills/, `.claude/commands/` und README, (c) unverändertem Race-Code und (d) einer echten Suite-Ausgabe.

**Implementierer (Belege, vom Prüfer selbst erhoben):**
- (a) Die 4 früheren Fehlschläge laufen einzeln mit **4 passed**. `python3 scripts/sync_skills.py --check` meldet: "Skills synchron (15 geprüft)".
- (b) `git diff -U0 skills .claude/commands README.md`: Jede +/- Zeile ist ein Versions-Marker `⚙ /<befehl> · agent-os-openspec 4.48.24 -> 4.48.25` (15 Skills, 4 commands, dazu die Zeile "PO-Briefing unabhängig erstellt" in 30-write-spec) oder die README-Zeile `**Version**: 4.48.24 -> 4.48.25`. Je Datei 1 Zeile, sonst kein fremder Inhalt. In skills/, `.claude/commands/`, README, CLAUDE.md und plugin.json steht kein `4.48.24` mehr.
- (c) Die Git-Blobs sind identisch mit dem Stempel aus Runde 1/2: core/hooks/workflow.py 2623e53e, core/hooks/post_bash.py 3ef5152b, herdr_bridge.py f9d4a6a7, tests/test_state_write_lock_737.py e5b7e205. Seit meiner Prüfung hat sich am Race-Code nichts geändert (Code reference: core/hooks/workflow.py:2480, core/hooks/post_bash.py:156).
- (d) In `test-run-output.txt` (78 Zeilen, 02:36) steht als Schluss `5015 passed, 7 skipped, 2 xfailed in 260.15s`, ohne FAILED oder ERROR. Gegenprobe selbst gelaufen: neue Tests, #439, 461, 551, 404, 275 und alle 16 Dateien, die `post_bash`/`_save_active`/`_claim_store` nennen, ergeben **451 passed, 0 failed** (vorher 447/4). Die 7 Übersprungenen stammen aus der Gesamtsuite. Diese habe ich nicht selbst wiederholt. Bei 5015 bestandenen Tests ist der Lauf trotzdem kein "0 bestanden"-Fall.

Confirmation:
  AC: F001-Nachprüfung
  Code reference: skills/70-deploy/SKILL.md:74
  Evidence: Der Marker lautet jetzt `agent-os-openspec 4.48.25` und passt zu .claude-plugin/plugin.json. Sync-Check grün, die 4 Tests grün.
  Status: CONFIRMED

F001: behoben (RESOLVED). Keine neuen Findings.

## Verdict (final)

═══════════════════════════════════════
VERDICT: VERIFIED
═══════════════════════════════════════
Die Implementierung hat die Prüfung bestanden.
Tests: 5015 passed, 0 failed, 7 übersprungen (Gesamtsuite laut Lauf-Ausgabe), Gegenprobe gezielt 451 passed, 0 failed
Edge cases: Alle geprüft, keiner gebrochen
Regressions: F001 behoben, keine weiteren
Checklist: 11/11 Punkte belegt

VERDICT: VERIFIED

## Geprüfte Dateien

- sha256:703fbcf36910aad3c84b1369aa55230bc2e8d9c4d1e37362561b21e384c15a39  core/hooks/herdr_bridge.py
- sha256:1edadde6f2a124e4cae7f0f3d90dbbeba7bec7fe2cca0c4788e13925af498a27  core/hooks/post_bash.py
- sha256:9c1a59e0f55e5c8f41ffedecd3fd74265d7b6d81b4a1f97d83cdcee87666d633  core/hooks/workflow.py
- sha256:13a5c4cbf334bd6ef2705a7a142b75831c03cbaaf4c05767297dac89e81bcf49  skills/70-deploy/SKILL.md
- sha256:3843f2b3ce35a4bb2885275c0e3360f764ec7bc17cfdc209365cf65b9d05441a  tests/test_state_write_lock_737.py

## Prüfbasis

- base: de52494f66493b567517c0221bcafe4196d9c6c0
- blob:f9d4a6a7474449f8b9880e1c65e0c374259208c5  core/hooks/herdr_bridge.py
- blob:3ef5152b22bf32e3e08296c52afb8a70d2a9ed98  core/hooks/post_bash.py
- blob:2623e53eba1a9afe6a4b1a1bc2d2f438bb3fa3ee  core/hooks/workflow.py
- blob:682940c917d791639911c534c57c45b0a917dc70  skills/70-deploy/SKILL.md
- blob:e5b7e20550a2ea1a134ce7a1d03904616f2b2ac0  tests/test_state_write_lock_737.py
- fp:e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855  core/hooks/herdr_bridge.py
- fp:9b9d321aae27b27cf47af9b42aef3485d56712d30d3ed180f934302a181d3254  core/hooks/post_bash.py
- fp:5ca76a59ff3d4b890cddc86f153036c80dda901a1d797297b96b58e547201161  core/hooks/workflow.py
- fp:a4ed5d2efb722a6be42219c9645fc1fc6c6b8ddad3023c6c9941888d96e84bd8  skills/70-deploy/SKILL.md
- fp:8690bafdb519584c219c6214db18659d08054851a4d7d4cd56602e281204b9bd  tests/test_state_write_lock_737.py

## Geprüfte Dateien

- sha256:703fbcf36910aad3c84b1369aa55230bc2e8d9c4d1e37362561b21e384c15a39  core/hooks/herdr_bridge.py
- sha256:1edadde6f2a124e4cae7f0f3d90dbbeba7bec7fe2cca0c4788e13925af498a27  core/hooks/post_bash.py
- sha256:9c1a59e0f55e5c8f41ffedecd3fd74265d7b6d81b4a1f97d83cdcee87666d633  core/hooks/workflow.py
- sha256:13a5c4cbf334bd6ef2705a7a142b75831c03cbaaf4c05767297dac89e81bcf49  skills/70-deploy/SKILL.md
- sha256:3843f2b3ce35a4bb2885275c0e3360f764ec7bc17cfdc209365cf65b9d05441a  tests/test_state_write_lock_737.py

## Prüfbasis

- base: de52494f66493b567517c0221bcafe4196d9c6c0
- blob:f9d4a6a7474449f8b9880e1c65e0c374259208c5  core/hooks/herdr_bridge.py
- blob:3ef5152b22bf32e3e08296c52afb8a70d2a9ed98  core/hooks/post_bash.py
- blob:2623e53eba1a9afe6a4b1a1bc2d2f438bb3fa3ee  core/hooks/workflow.py
- blob:682940c917d791639911c534c57c45b0a917dc70  skills/70-deploy/SKILL.md
- blob:e5b7e20550a2ea1a134ce7a1d03904616f2b2ac0  tests/test_state_write_lock_737.py
- fp:e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855  core/hooks/herdr_bridge.py
- fp:9b9d321aae27b27cf47af9b42aef3485d56712d30d3ed180f934302a181d3254  core/hooks/post_bash.py
- fp:5ca76a59ff3d4b890cddc86f153036c80dda901a1d797297b96b58e547201161  core/hooks/workflow.py
- fp:a4ed5d2efb722a6be42219c9645fc1fc6c6b8ddad3023c6c9941888d96e84bd8  skills/70-deploy/SKILL.md
- fp:8690bafdb519584c219c6214db18659d08054851a4d7d4cd56602e281204b9bd  tests/test_state_write_lock_737.py
