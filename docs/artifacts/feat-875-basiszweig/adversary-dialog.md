# Adversary Dialog — feat-875-basiszweig
Spec: docs/specs/feat-875-basiszweig.md
Datum: 2026-12-11 07:31

## Checkliste
- [x] **Input:** `workflow.py start <name> --base <zweig>` (optional); später `workflow.py set-base origin/<zweig> [--force <grund>]`.
- [x] **Output:** Commit-Sperre und Prüfbasis arbeiten gegen `origin/<zweig>`; Meldungen nennen den tatsächlichen Zweignamen.
- [x] **Side effects:** Feld `base_branch` im Workflow-State; Eintrag im `phase_log` bei `set-base`.
- [x] **AC-1:** Gate 5b lässt zu, wenn nicht hinter `origin/<zweig>`.
- [x] **AC-2:** Gate 5b blockt hinter dem Basiszweig, Meldung nennt `origin/<zweig>`.
- [x] **AC-3:** Ohne Basiszweig unverändert `origin/main`, ohne Existenzprüfung.
- [x] **AC-4:** Fehlender Basiszweig-Ref blockt mit Zweigname.
- [x] **AC-5:** Fehlgeschlagener fetch mit lokaler Ref blockt nicht.
- [x] **AC-6:** Ungültige Eingaben werden abgelehnt, State unverändert.
- [x] **AC-7:** `--base feature-x` ergibt `origin/feature-x`.
- [x] **AC-8:** `set-base` prüft Existenz und protokolliert im `phase_log`.
- [x] **AC-9:** `set-base` nach Adversary-Stempel nur mit `--force <grund>`.
- [x] **AC-10:** `set-field base_branch` wird abgewiesen.
- [x] **AC-11:** Alter State ohne Feld liefert `origin/main`.
- [x] **AC-12:** `_review_base` und `_phase8_base` nutzen den Basiszweig; ohne `wf` `origin/main`.

## Dialog

### Runde 1
**Adversary:** Tests und Code gelesen: `tests/test_base_branch_875.py` 12 passed, Regression 198 passed. Befunde F001 (LOW): Code reference: core/hooks/bash_gate.py:1863 — `bool(wf.get("base_branch"))` behandelt nicht-String-Werte als explizit, `workflow_base_ref` ignoriert sie; nur per Handedit des States erreichbar. F002 (LOW): Code reference: core/hooks/bash_gate.py:1 — `_QA_STAMP_PHASES =(...)` Leerzeichen verloren, nur Formatierung. F003 (LOW): Code reference: core/hooks/hook_utils.py:2584 — `origin/origin` bleibt unverändert, konsistent, Docstring genügt.
**Implementierer:** Alle drei LOW, kein Spec-Verstoß; nur durch Handedit des States bzw. rein kosmetisch. Kein Fix-Zyklus nach VERIFIED (Adversary-Limit), als Nachsorge notiert.

### Runde 2
**Adversary:** Eigene Szenarien in Wegwerf-Repos: ungültige Eingaben (Steuerzeichen, Unicode, `--upload-pack=x`, `a..b`, `.lock`, 196 Zeichen) abgelehnt; Gate mit fehlendem Ref blockt auch offline, mit lokaler Ref bei fetch-Fehler nicht; Default ohne Feld unverändert. Code reference: core/hooks/workflow.py:4695 (`cmd_set_base`), core/hooks/adversary_dialog.py:845 (`_review_base`), core/hooks/adversary_dialog.py:1543 (`_phase8_base`), core/hooks/hook_utils.py:2565 (`workflow_base_ref`). AC-9 nur per Test und Codelesung belegt (Hook verhinderte Stempel im Wegwerf-State).
**Implementierer:** Bestätigt; AC-9 durch `test_set_base_refused_after_adversary_stamp_unless_force` belegt.

## Belege

Code reference: core/hooks/bash_gate.py:1863
Code reference: core/hooks/bash_gate.py:1893
Code reference: core/hooks/bash_gate.py:1899
Code reference: core/hooks/hook_utils.py:2565
Code reference: core/hooks/hook_utils.py:2584
Code reference: core/hooks/adversary_dialog.py:845
Code reference: core/hooks/adversary_dialog.py:1543
Code reference: core/hooks/workflow.py:3999
Code reference: core/hooks/workflow.py:4554
Code reference: core/hooks/workflow.py:4695

## Herkunft der Vorbedingungen

Kein Sprachprofil konfiguriert (`precondition_origins.default_lang`). Schreibstellen von `base_branch`: Code reference: core/hooks/workflow.py:3999 (`start --base`, normalisiert und validiert) und core/hooks/workflow.py:4720 (`set-base`, validiert, Existenz geprüft, Stempel geprüft). `set-field` ist geschützt (core/hooks/workflow.py:4554). Lesestellen: core/hooks/hook_utils.py:2565, core/hooks/bash_gate.py:1863.

## Verdict
**VERIFIED**

## Geprüfte Dateien

- sha256:67aebd7631b8dec82f5b2eff85be136e8d12a9fa3f4ea297671bbf9732950893  core/hooks/adversary_dialog.py
- sha256:4164a43d6fca4def05714a7e85e184b1acc0ed50f57c4010de9d2c99613860a3  core/hooks/bash_gate.py
- sha256:c69141f422a6b52b94c1060816a7f97bdcdd27ec988c543e8aa38ebe646ae025  core/hooks/hook_utils.py
- sha256:ac5ab7ddca4a9c3e25d3422046a1ad044d9aef802d4e903fd164f9f25534e00a  core/hooks/workflow.py

## Prüfbasis

- base: ae53e1634ec2b936470fdb5425c0e9d9f8913bb7
- blob:dbaebd878f046b886cf44c758bda2fd015c7ee7a  core/hooks/adversary_dialog.py
- blob:5612b081bc4e2bd7c8d7d2c2c4f492a4b7425bdb  core/hooks/bash_gate.py
- blob:ecf9a8f9f8398082ef7877d9475aeb3e266f2d53  core/hooks/hook_utils.py
- blob:e3afc4d02986348e6f1d654dbbeaeb3d391e931d  core/hooks/workflow.py
- fp:8ac40f5c0a68d1863b52a7e75e0806db2370db27347ba631492f8e5f862c2df8  core/hooks/adversary_dialog.py
- fp:f01f8395d2dedf946988aa55fab7b0b332465f2c7f8ad12b1b6c671a2f920fc4  core/hooks/bash_gate.py
- fp:2db113abec36d3a65044ae22b567f3ae182e7473a22ab38f137de3f7111d7659  core/hooks/hook_utils.py
- fp:12eab34556265705e9c55cb62864545cbfb28a8bbc40493fd9aee07c2a9c49ae  core/hooks/workflow.py

## Geprüfte Dateien

- sha256:67aebd7631b8dec82f5b2eff85be136e8d12a9fa3f4ea297671bbf9732950893  core/hooks/adversary_dialog.py
- sha256:4164a43d6fca4def05714a7e85e184b1acc0ed50f57c4010de9d2c99613860a3  core/hooks/bash_gate.py
- sha256:c69141f422a6b52b94c1060816a7f97bdcdd27ec988c543e8aa38ebe646ae025  core/hooks/hook_utils.py
- sha256:ac5ab7ddca4a9c3e25d3422046a1ad044d9aef802d4e903fd164f9f25534e00a  core/hooks/workflow.py

## Prüfbasis

- base: ae53e1634ec2b936470fdb5425c0e9d9f8913bb7
- blob:dbaebd878f046b886cf44c758bda2fd015c7ee7a  core/hooks/adversary_dialog.py
- blob:5612b081bc4e2bd7c8d7d2c2c4f492a4b7425bdb  core/hooks/bash_gate.py
- blob:ecf9a8f9f8398082ef7877d9475aeb3e266f2d53  core/hooks/hook_utils.py
- blob:e3afc4d02986348e6f1d654dbbeaeb3d391e931d  core/hooks/workflow.py
- fp:8ac40f5c0a68d1863b52a7e75e0806db2370db27347ba631492f8e5f862c2df8  core/hooks/adversary_dialog.py
- fp:f01f8395d2dedf946988aa55fab7b0b332465f2c7f8ad12b1b6c671a2f920fc4  core/hooks/bash_gate.py
- fp:2db113abec36d3a65044ae22b567f3ae182e7473a22ab38f137de3f7111d7659  core/hooks/hook_utils.py
- fp:12eab34556265705e9c55cb62864545cbfb28a8bbc40493fd9aee07c2a9c49ae  core/hooks/workflow.py
