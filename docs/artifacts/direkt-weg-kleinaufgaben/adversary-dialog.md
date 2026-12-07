# Adversary Dialog — direkt-weg-kleinaufgaben
Spec: docs/specs/feat-781-direkt-weg.md
Datum: 2026-12-07 20:49

## Checkliste
- [x] **Input:** `workflow.py start <name> --type direct …`; Phasenwechsel nach `phase8_complete`; `workflow.py upgrade`; Git-Befehle unter bash_gate; `token_report.py` mit Workflow-Ordner.
- [x] **Output:** Direkt-Workflow steht nach dem Start in `phase6_implement`; Phase 8 ist ohne Spec, Briefing, Freigabe und Adversary erreichbar, solange Testlauf-Stempel, Nachweis und Zeilengrenze stimmen; `upgrade` führt nach `phase3_spec` im Fast Track; der Report zeigt je Issue den Weg.
- [x] **Side effects:** `upgrade` schreibt nur den Workflow-Zustand. Der Report liest Zustandsdateien nur.
- [x] **AC-1:** Given ein Projekt ohne Workflow / When `workflow.py start x --type direct --issue 781` läuft / Then steht der Zustand auf `workflow_type: direct`, `current_phase: phase6_implement`, `red_test_done: true`, `base_commit` gesetzt, und die Ausgabe nennt den Direkt-Weg; `--type bug` bleibt abgelehnt und die Fehlermeldung für einen unbekannten Typ nennt `direct`
- [x] **AC-2:** Given ein Direkt-Workflow ohne `spec_file`, ohne Briefing, ohne Freigabe und ohne Adversary-Verdikt, mit gültigem Testlauf-Stempel, Nachweis, Post-Merge-Zustand und `_final_loc` = (20, 200) / When nach `phase8_complete` gewechselt wird / Then ist der Übergang erlaubt; der Weg braucht keine Übergabe: der Wechsel phase6→phase8 ist ein einziger Schritt ohne Zwischenphase, und der Direkt-Schritt aus `next_step` (phase6) nennt weder `chain` noch `handoff` (die Sitzung liefert in einem Zug aus)
- [x] **AC-3:** Given ein Direkt-Workflow, dem der Testlauf-Stempel (bzw. der Nachweis) fehlt / When nach `phase8_complete` gewechselt wird / Then wird abgelehnt mit der Meldung aus `qa_run_stamp_problem` bzw. `_evidence_reason`
- [x] **AC-4:** Given ein Direkt-Workflow mit `_final_loc` = (31, 0) / When nach `phase8_complete` gewechselt wird / Then wird abgelehnt, die Meldung nennt 31, die Grenze 30 und `workflow.py upgrade`; mit (30, 500) und mit `None` ist der Übergang erlaubt
- [x] **AC-5:** Given ein Direkt-Workflow / When nach `phase3_spec`, `phase4_approved`, `phase5_tdd_red`, `phase6b_adversary` oder `phase7_validate` gewechselt wird / Then wird abgelehnt mit Hinweis auf `workflow.py upgrade`
- [x] **AC-6:** Given ein Direkt-Workflow in `phase6_implement` mit geänderter Datei im Arbeitsbaum / When `workflow.py upgrade` läuft / Then gilt `workflow_type: feature-fast`, `upgraded_from: direct`, `current_phase: phase3_spec`, `base_commit` und `red_test_done` sind unverändert, die geänderte Datei ist unverändert, die Ausgabe enthält `NEXT=/30-write-spec`; bei einem Workflow vom Typ `feature` oder `feature-fast` endet `upgrade` mit Exit 1 und unverändertem Zustand
- [x] **AC-7:** Given ein Workflow vom Typ `feature` oder `feature-fast` / When `workflow.py set-field workflow_type direct` läuft / Then wird abgelehnt (Exit ungleich 0) und der Typ bleibt unverändert
- [x] **AC-8:** Given ein Direkt-Workflow in `phase6_implement` / When `next_step` und die Planansicht abgefragt werden / Then liefert `next_step` den Direkt-Schritt (nicht `/50-implement`), und der Plan zeigt Implement und Fertig, aber weder Spec, Freigabe, TDD-RED, Adversary noch Validierung
- [x] **AC-9:** Given ein aktiver Direkt-Workflow in `phase6_implement` ohne Adversary-Verdikt / When bash_gate einen `git commit` und einen Merge-Befehl (`gh pr merge`) prüft / Then blockt weder Block 5c noch der Merge-Riegel #444; derselbe Aufbau mit `workflow_type: feature` blockt weiterhin
- [x] **AC-10:** Given ein Direkt-Workflow in `phase8_complete` mit `qa_gate.require_run: true` und ungültigem Testlauf-Stempel / When bash_gate einen `git commit` prüft / Then wird blockiert (Testlauf-Stempel gilt wie im Fast Track); ein aktiver Stop-Lock blockt Bash auch im Direkt-Weg
- [x] **AC-11:** Given ein Workflow-Ordner mit Zustandsdateien vom Typ `direct`, `feature-fast` mit `upgraded_from: direct`, `feature` (teils im Unterordner `_archive`) und einer unlesbaren Datei / When `token_report.py --workflows <ordner>` in Text- und Markdown-Ausgabe läuft / Then hat die Issue-Tabelle die Spalte „Weg“ mit „Direkt“, „Direkt→Fast“ bzw. „Voll“, „–“ für Issues ohne Workflow und für „nicht zuordenbar“, und die unlesbare Datei bricht nichts ab
- [x] **AC-12:** Given der Befehlstext `core/commands/00-intake.md` und der Skill / When sie geprüft werden / Then enthalten sie genau drei Start-Blöcke mit den Typen `direct`, `feature`, `feature-fast`, die Direkt-Kriterien (alle Risikofragen Nein, höchstens eine Code-Datei oder nur Doku/Konfiguration, etwa 30 Zeilen, nichts in `core/hooks/`) den Hinweis auf `workflow.py upgrade` und die Vorschlagszeile `→ **Direkt** — <Grund in einem Satz>` (die Einstufung selbst bleibt eine Modellanweisung, geprüft wird der Befehlstext); die Skills sind synchron, das Byte-Budget aus #740 hält
- [x] **AC-13:** Given Version 4.46.0 ist ausgeliefert und mindestens ein Issue lief im Direkt-Weg / When `scripts/token_report.py --since <Auslieferung> --md` läuft / Then zeigt die Issue-Tabelle dieses Issue mit Weg „Direkt“ und seinen Neu-Tokens; der Auszug steht im Abschlusskommentar zu #781 und als Nachmessung im Epic #734 neben dem Fast-Median (968.610 Neu-Tokens je Issue, Report vom 2026-12-06) — Vorbedingung (Spalte „Weg“) vom Prüfer in Runde 1–3 bestätigt; Messbeleg nach Auslieferung. Abhaken mit Vermerk vom PO am 2026-12-07 ausdrücklich erlaubt.

## Dialog

### Runde 1
**Adversary:** Kommt man mit dem echten `_final_loc` (ohne Attrappe) an der 30-Zeilen-Grenze vorbei? Was melden Fußzeile, Plan und herdr in Phase 6?
**Implementierer:** Wegwerf-Git-Repos, CLI aus dem Worktree. `start x --type direct --issue 781` → rc=0, direct/phase6_implement/red_test_done, base_commit=HEAD. Grenze bei `phase phase8_complete`: +31 unkommittiert rc=1; +30 rc=0; +31 kommittiert rc=1; neue Datei 100 Zeilen vorgemerkt rc=1; 300 Testzeilen rc=0; **neue Datei 100 Zeilen nicht vorgemerkt rc=0** (danach blockt `complete` mit „100 Zeilen“). `endstate` liefert für direct/phase6 `ENDSTATE=you` mit Shell-Befehl in der ❗-Du-Zeile (auch auto_mode); `herdr_bridge.build_report` → `next: approved, state: du` (feature-fast: `läuft`).

### Runde 2
**Adversary:** Regressionen bei den übrigen Verbrauchern des Typs? Hält `upgrade` ohne Arbeitsverlust? Zählen Release-Pflichtzeilen gegen die Grenze?
**Implementierer:** Ungültige Ziele phase0–7 → rc=1 mit upgrade-Hinweis. `upgrade` → `UPGRADED=feature-fast`, `NEXT=/30-write-spec`, Arbeitsbaum unverändert, zweites upgrade rc=1, danach greift das Fast-Gate („spec_file not set“). `set-field workflow_type` aus direct abgelehnt. edit_gate/adversary_dialog/post_implementation_gate/phase_listener verhalten sich wie Fast; `cmd_complete` prüft die Grenze erneut. token_report `issue_ways` robust gegen int/„#781“/Name/kaputtes JSON/Liste/_archive. Release-Pflichtzeilen (Version, Fußzeilen, CHANGELOG) ergeben 33 Zeilen „App-Code“ → Direkt-Weg in diesem Repo praktisch gesperrt.

### Befunde Runde 1–2 (Verdikt BROKEN)
- F001 HIGH core/hooks/workflow.py:3292 — nicht vorgemerkte neue Dateien umgehen die Grenze; `upgrade` aus phase8_complete möglich.
- F002 HIGH core/hooks/workflow.py:331, :603, core/hooks/herdr_bridge.py:259 — Direkt-Schritt erscheint als „❗ Du“ mit Shell-Befehl / herdr „approved, du“.
- F003 MEDIUM core/hooks/workflow.py:3293 — Release-Buchhaltung (Markdown, Generate) zählt als App-Code.
- F004 LOW scripts/token_report.py:459 — Standard-Workflow-Ordner hängt am cwd (Worktree → alles „–“).
Scope-Abweichungen (docs/befehle/00-intake.md, README.md, Fußzeilen, Test 250a1:37): gerechtfertigt.
Tests: Zielsuite 420 passed; Gesamtsuite 4699 passed, 26 failed (vorbestehend, #768).

Verdict Runde 1–2: BROKEN (Fix F001–F004 per developer-agent, rot→grün: red-f001-f004.txt / green-f001-f004.txt)

### Runde 3 (Nachprüfung nach Fix)
**Adversary:** Sind F001–F004 im echten Ablauf behoben, ohne Attrappe? feature/feature-fast unverändert? Binärdateien, Leerzeichen, gelöschte Dateien, `.MD`, vorher vorhandene ungetrackte Dateien, Framework-Laufzeitdateien?
**Implementierer:** Wegwerf-Repos, CLI aus dem Worktree. F001: untracked big.py 100 Zeilen → rc=1; untracked Testdatei → rc=0; `upgrade` aus phase8 → rc=1. F003: README.md +200 und notes.md 200 → rc=0; app.py +31 → rc=1, +30 → rc=0. Leerzeichen 31/30 → rc=1/0; Binärdatei → rc=0; gelöschte Datei → rc=0. `_final_loc` für feature/feature-fast unverändert. F002: endstate direct/phase6 → `ENDSTATE=waiting` „⏳ Läuft noch: Claude setzt die Direkt-Änderung um“; herdr `next=''`, `state=läuft`; feature/feature-fast unverändert. F004: aus dem Worktree wird der Workflow-Ordner des Hauptrepos gefunden, sonst Hinweis auf stderr, kein subprocess. Zielsuite 495 passed; Gesamtsuite 4705 passed, 26 failed (vorbestehend, #768).
Neu: F005 HIGH core/hooks/workflow.py:3563 (mit :3517) — ungetrackte Framework-Laufzeitdateien (.claude/workflows, .claude/context_usage), docs/artifacts/<wf>/test-run-output.txt und schon vor dem Start vorhandene ungetrackte Dateien zählen als App-Code: `.claude/` nicht ignoriert + app.py +1 → „74 Zeilen“, rc=1. Betrifft 5 von 7 Projekten. F006 LOW core/hooks/workflow.py:3565 — `.MD` großgeschrieben zählt als Code.

Code reference: core/hooks/workflow.py:3294
Code reference: core/hooks/workflow.py:3517
Code reference: core/hooks/workflow.py:596
Code reference: core/hooks/herdr_bridge.py:264
Code reference: core/hooks/bash_gate.py:2579
Code reference: scripts/token_report.py:321
Code reference: tests/test_intake_bugs_250a1.py:37

Verdict Runde 3: BROKEN (zweites BROKEN → Eskalation an PO)

### PO-Entscheidung und Abschluss-Fix (2026-12-07, 21:45 Uhr MEZ)
Henning hat nach dem zweiten BROKEN entschieden: „Korrigieren, ausliefern“, also ohne dritte Prüfrunde. Der Fix für F005/F006 wurde per developer-agent nach TDD umgesetzt:
- `.claude/` und `docs/artifacts/` zählen nicht zur Direkt-Grenze, Markdown ohne Rücksicht auf Groß- und Kleinschreibung ebenfalls nicht;
- ungetrackte Dateien, die beim Start schon da waren, stehen in `direct_untracked_at_start` und werden nicht gezählt.

Rot vorher: red-f005-f006.txt, 4 failed („74 Zeilen“, „61 Zeilen“, Feld fehlt, „100 Zeilen“). Grün nachher: test-run-output.txt mit 499 passed, 1 skipped; test_direct_track_781.py 30 passed. Der F001-Test (neue big.py mit 100 Zeilen ergibt rc=1) bleibt grün.
Code reference: core/hooks/workflow.py:3541
Code reference: core/hooks/workflow.py:3544
Code reference: core/hooks/workflow.py:3871


## Geprüfte Dateien

- sha256:441f2f019b27b2670eb2335e251ae62d25337c85720f704497be660d523f62e8  core/hooks/bash_gate.py
- sha256:5db9ebb376f0847803e84894568602e5a80db529c2ffc53d0582c98195a1fa4e  core/hooks/herdr_bridge.py
- sha256:77f0cce3c3e93c61aa78cee95cf81a5db7bdc4b9bd3f2a2f02958f803f525e52  core/hooks/workflow.py
- sha256:471a4ada9933e88cd30aa901099958e09dc9f3a2b9a08b7627b8d794cf275e2e  scripts/token_report.py
- sha256:95a685271393d2e923a36bd95dac05d50a6f2feb02d3c49c1e098398671e4b96  tests/test_intake_bugs_250a1.py

## Prüfbasis

- base: 2311758857fdef1abdfda5b59d8ee16a454f1c07
- blob:79f2270e603aed3f4bd3a7fd558f244ad3c2e62c  core/hooks/bash_gate.py
- blob:13787926714370ace1a715aa5a5d30ef5a4f504c  core/hooks/herdr_bridge.py
- blob:3ccb43d44b6eedd65590c1e31d76f34cbdc1214a  core/hooks/workflow.py
- blob:04144a08944d1521fa5f3649dbd3c4467388cf81  scripts/token_report.py
- blob:388ec2bcfeb58cff0460ea38c2022df2687b4cb0  tests/test_intake_bugs_250a1.py
- fp:9810b84d326c9b66649bd53ccde311b7c0e15bcacc18872f5eec120530ca5348  core/hooks/bash_gate.py
- fp:c7fcf02aae697ae4f0d349a7966aca0b676849754e2935891aa5f9cbc924391e  core/hooks/herdr_bridge.py
- fp:fb740b71f1a0e8323b2b0e0ef7cd5e400b51ddbcfb942cc91a9e31c92bfeffb3  core/hooks/workflow.py
- fp:d81cabaaae5e86f10b2d0100bb2c9e4508e557609907a32be2a52ea84f1cd1ba  scripts/token_report.py
- fp:738ceffcbfa77d13e3f837891ed57ffadfe4fccfda5e9ad664c10e2319b79f9b  tests/test_intake_bugs_250a1.py

### Runde 4 (Nachprüfung nach PO-Entscheidung, 21:54 Uhr MEZ)
**Adversary:** Hält der Fix für F005/F006 im echten Ablauf? Fallen Werkzeugdateien und Altbestand aus der Zählung, zählen neue Dateien und App-Zuwachs weiter, was passiert mit Altbestand, der danach wächst? Sind feature/feature-fast und F002 unverändert?
**Implementierer (Belege vom Prüfer selbst erhoben, Wegwerf-Repos):** `.claude/` nicht ignoriert + app.py +1 → rc=0; docs/artifacts/x/test-run-output.txt 60 Zeilen + app.py +1 → rc=0; ungetrackte old.py vor Start + app.py +1 → rc=0; neue big.py 100 Zeilen → rc=1; app.py +31 → rc=1, +30 → rc=0; NOTES.MD/x.markdown/Y.Markdown → rc=0; sub/docs/artifacts/a.py 50 → rc=1. Der Direkt-Zweig in `_final_loc` greift nur bei `direct`; Tests zu Endzustand und herdr grün. Zielsuite 499 passed, 1 skipped.
Neu: F007 MEDIUM core/hooks/workflow.py:3549. Eine vor dem Start ungetrackte Datei fällt ganz aus der Zählung, auch ihr späterer Zuwachs (old.py +200 → rc=0). F008 LOW core/hooks/workflow.py:3541: Der Präfix `.claude/` gilt auch für getrackte Dateien; nach Leitlinie #734 vertretbar, nur zur Kenntnis.
Checkliste: 15 Punkte ✅ vom Prüfer bestätigt; AC-13 ist ein nachgelagerter Messbeleg nach der Auslieferung.
Code reference: core/hooks/workflow.py:3549
Code reference: core/hooks/workflow.py:3295
Code reference: core/hooks/herdr_bridge.py:264
Code reference: core/hooks/bash_gate.py:2579

## Verdict
**AMBIGUOUS**

F007 (Spec regelt Altbestand nicht); Behebung per developer-agent mit Test, Auslieferung nach PO-Entscheidung.

F007-Fix: developer-agent, TDD. Rot: red-f007.txt, 2 failed (+200 Zeilen am Altbestand → rc=0). Grün: test-run-output.txt mit 502 passed, 1 skipped. Beim Start speichert der Zustand `{pfad: zeilen}`, gezählt wird `max(0, zuwachs − startzeilen)`. PO (21:59 Uhr MEZ): nach der Korrektur ausliefern, ohne weitere Prüfrunde.

## Geprüfte Dateien

- sha256:441f2f019b27b2670eb2335e251ae62d25337c85720f704497be660d523f62e8  core/hooks/bash_gate.py
- sha256:5db9ebb376f0847803e84894568602e5a80db529c2ffc53d0582c98195a1fa4e  core/hooks/herdr_bridge.py
- sha256:c68a9649b61ea9e355a7bd2146e40fb0c260f518ed292f1318549c8ee7a05fc8  core/hooks/workflow.py
- sha256:471a4ada9933e88cd30aa901099958e09dc9f3a2b9a08b7627b8d794cf275e2e  scripts/token_report.py
- sha256:95a685271393d2e923a36bd95dac05d50a6f2feb02d3c49c1e098398671e4b96  tests/test_intake_bugs_250a1.py

## Prüfbasis

- base: 2311758857fdef1abdfda5b59d8ee16a454f1c07
- blob:79f2270e603aed3f4bd3a7fd558f244ad3c2e62c  core/hooks/bash_gate.py
- blob:13787926714370ace1a715aa5a5d30ef5a4f504c  core/hooks/herdr_bridge.py
- blob:dd7b9a5ba252ef972345d2cdeac3d929df2203d5  core/hooks/workflow.py
- blob:04144a08944d1521fa5f3649dbd3c4467388cf81  scripts/token_report.py
- blob:388ec2bcfeb58cff0460ea38c2022df2687b4cb0  tests/test_intake_bugs_250a1.py
- fp:9810b84d326c9b66649bd53ccde311b7c0e15bcacc18872f5eec120530ca5348  core/hooks/bash_gate.py
- fp:c7fcf02aae697ae4f0d349a7966aca0b676849754e2935891aa5f9cbc924391e  core/hooks/herdr_bridge.py
- fp:d6443b3a27ca299052a896fca62d6f42b33f04ab153dbeb80973d30144ebb8be  core/hooks/workflow.py
- fp:d81cabaaae5e86f10b2d0100bb2c9e4508e557609907a32be2a52ea84f1cd1ba  scripts/token_report.py
- fp:738ceffcbfa77d13e3f837891ed57ffadfe4fccfda5e9ad664c10e2319b79f9b  tests/test_intake_bugs_250a1.py

## Geprüfte Dateien

- sha256:441f2f019b27b2670eb2335e251ae62d25337c85720f704497be660d523f62e8  core/hooks/bash_gate.py
- sha256:5db9ebb376f0847803e84894568602e5a80db529c2ffc53d0582c98195a1fa4e  core/hooks/herdr_bridge.py
- sha256:c68a9649b61ea9e355a7bd2146e40fb0c260f518ed292f1318549c8ee7a05fc8  core/hooks/workflow.py
- sha256:471a4ada9933e88cd30aa901099958e09dc9f3a2b9a08b7627b8d794cf275e2e  scripts/token_report.py
- sha256:95a685271393d2e923a36bd95dac05d50a6f2feb02d3c49c1e098398671e4b96  tests/test_intake_bugs_250a1.py

## Prüfbasis

- base: 2311758857fdef1abdfda5b59d8ee16a454f1c07
- blob:79f2270e603aed3f4bd3a7fd558f244ad3c2e62c  core/hooks/bash_gate.py
- blob:13787926714370ace1a715aa5a5d30ef5a4f504c  core/hooks/herdr_bridge.py
- blob:dd7b9a5ba252ef972345d2cdeac3d929df2203d5  core/hooks/workflow.py
- blob:04144a08944d1521fa5f3649dbd3c4467388cf81  scripts/token_report.py
- blob:388ec2bcfeb58cff0460ea38c2022df2687b4cb0  tests/test_intake_bugs_250a1.py
- fp:9810b84d326c9b66649bd53ccde311b7c0e15bcacc18872f5eec120530ca5348  core/hooks/bash_gate.py
- fp:c7fcf02aae697ae4f0d349a7966aca0b676849754e2935891aa5f9cbc924391e  core/hooks/herdr_bridge.py
- fp:d6443b3a27ca299052a896fca62d6f42b33f04ab153dbeb80973d30144ebb8be  core/hooks/workflow.py
- fp:d81cabaaae5e86f10b2d0100bb2c9e4508e557609907a32be2a52ea84f1cd1ba  scripts/token_report.py
- fp:738ceffcbfa77d13e3f837891ed57ffadfe4fccfda5e9ad664c10e2319b79f9b  tests/test_intake_bugs_250a1.py

## Geprüfte Dateien

- sha256:441f2f019b27b2670eb2335e251ae62d25337c85720f704497be660d523f62e8  core/hooks/bash_gate.py
- sha256:5db9ebb376f0847803e84894568602e5a80db529c2ffc53d0582c98195a1fa4e  core/hooks/herdr_bridge.py
- sha256:c68a9649b61ea9e355a7bd2146e40fb0c260f518ed292f1318549c8ee7a05fc8  core/hooks/workflow.py
- sha256:471a4ada9933e88cd30aa901099958e09dc9f3a2b9a08b7627b8d794cf275e2e  scripts/token_report.py
- sha256:95a685271393d2e923a36bd95dac05d50a6f2feb02d3c49c1e098398671e4b96  tests/test_intake_bugs_250a1.py

## Prüfbasis

- base: 2311758857fdef1abdfda5b59d8ee16a454f1c07
- blob:79f2270e603aed3f4bd3a7fd558f244ad3c2e62c  core/hooks/bash_gate.py
- blob:13787926714370ace1a715aa5a5d30ef5a4f504c  core/hooks/herdr_bridge.py
- blob:dd7b9a5ba252ef972345d2cdeac3d929df2203d5  core/hooks/workflow.py
- blob:04144a08944d1521fa5f3649dbd3c4467388cf81  scripts/token_report.py
- blob:388ec2bcfeb58cff0460ea38c2022df2687b4cb0  tests/test_intake_bugs_250a1.py
- fp:9810b84d326c9b66649bd53ccde311b7c0e15bcacc18872f5eec120530ca5348  core/hooks/bash_gate.py
- fp:c7fcf02aae697ae4f0d349a7966aca0b676849754e2935891aa5f9cbc924391e  core/hooks/herdr_bridge.py
- fp:d6443b3a27ca299052a896fca62d6f42b33f04ab153dbeb80973d30144ebb8be  core/hooks/workflow.py
- fp:d81cabaaae5e86f10b2d0100bb2c9e4508e557609907a32be2a52ea84f1cd1ba  scripts/token_report.py
- fp:738ceffcbfa77d13e3f837891ed57ffadfe4fccfda5e9ad664c10e2319b79f9b  tests/test_intake_bugs_250a1.py

## Freigabe trotz AMBIGUOUS

PO-Entscheidung 2026-12-07 21:59 MEZ: nach F007-Fix (Test rot->gruen) ausliefern ohne weitere Pruefrunde

(workflow.py override-ambiguous, 2026-12-07T22:03:20)

## Herkunft der Vorbedingungen
Kein Sprachprofil konfiguriert (`precondition_origins.default_lang`), deshalb keine Tabelle. Vorbedingung `workflow_type == "direct"`: Die einzige Schreibstelle in der Produktion ist `cmd_start`, und `set-field` lehnt den Wert ab (AC-7). Den echten Weg haben die Prüfer in Runde 1–4 e2e per CLI in Wegwerf-Repos durchlaufen. `direct_untracked_at_start` setzt ebenfalls nur `cmd_start`.

## Geprüfte Dateien

- sha256:441f2f019b27b2670eb2335e251ae62d25337c85720f704497be660d523f62e8  core/hooks/bash_gate.py
- sha256:5db9ebb376f0847803e84894568602e5a80db529c2ffc53d0582c98195a1fa4e  core/hooks/herdr_bridge.py
- sha256:c68a9649b61ea9e355a7bd2146e40fb0c260f518ed292f1318549c8ee7a05fc8  core/hooks/workflow.py
- sha256:471a4ada9933e88cd30aa901099958e09dc9f3a2b9a08b7627b8d794cf275e2e  scripts/token_report.py
- sha256:95a685271393d2e923a36bd95dac05d50a6f2feb02d3c49c1e098398671e4b96  tests/test_intake_bugs_250a1.py

## Prüfbasis

- base: a6bbd1b1f5e12f46ddf235016acbd80fc7fc5a8c
- blob:79f2270e603aed3f4bd3a7fd558f244ad3c2e62c  core/hooks/bash_gate.py
- blob:13787926714370ace1a715aa5a5d30ef5a4f504c  core/hooks/herdr_bridge.py
- blob:dd7b9a5ba252ef972345d2cdeac3d929df2203d5  core/hooks/workflow.py
- blob:04144a08944d1521fa5f3649dbd3c4467388cf81  scripts/token_report.py
- blob:388ec2bcfeb58cff0460ea38c2022df2687b4cb0  tests/test_intake_bugs_250a1.py
- fp:9810b84d326c9b66649bd53ccde311b7c0e15bcacc18872f5eec120530ca5348  core/hooks/bash_gate.py
- fp:c7fcf02aae697ae4f0d349a7966aca0b676849754e2935891aa5f9cbc924391e  core/hooks/herdr_bridge.py
- fp:d6443b3a27ca299052a896fca62d6f42b33f04ab153dbeb80973d30144ebb8be  core/hooks/workflow.py
- fp:d81cabaaae5e86f10b2d0100bb2c9e4508e557609907a32be2a52ea84f1cd1ba  scripts/token_report.py
- fp:738ceffcbfa77d13e3f837891ed57ffadfe4fccfda5e9ad664c10e2319b79f9b  tests/test_intake_bugs_250a1.py
