# Adversary Dialog — python-mindestversion-785
Spec: docs/specs/fast/python-mindestversion-785.md
Datum: 2026-12-24

## Checkliste
- [x] **AC-1:** Exit 1 + stderr-Zeile (3.10, gefundene Version, PATH/Homebrew) unter Python < 3.10
- [x] **AC-2:** Python >= 3.10 unveraendert still
- [x] **AC-3:** Docstring `_leader_exited_kqueue`
- [x] **AC-4:** README und CLAUDE.md nennen Python 3.10

## Dialog

### Runde 1
**Adversary:** Echtes /usr/bin/python3 (3.9.6) gegen alle 6 Module plus qa_gate aus Fremd-cwd (/) gestartet: jedes liefert "agent-os-openspec: Mindestversion Python 3.10 erforderlich, gefunden Python 3.9 (...). Bitte ein neueres python3 in den PATH legen, z. B. Homebrew (/opt/homebrew/bin)." und Exit 1. Angriff Fallback try/except ImportError: Guard fehlt nur, wenn py_version_guard.py nicht mitverteilt wird. Verteilung geprueft: setup.py:431 kopiert `core/hooks/*.py` per Glob (Guard inklusive), Plugin-Cache enthaelt das ganze core/hooks, migrate_to_plugin-Shims (hook_utils/config_loader) laden das Plugin-Modul per importlib; Test per importlib aus cwd / unter 3.9 -> Guard feuert (Fallback-sys.path-Insert greift). Kopie von hook_utils.py allein (ohne Guard) laeuft still: gewollter Fail-open, nur bei unvollstaendiger Kopie, keine reale Verteilung betroffen. plugin_refresh: Inline-Block steht nach `from __future__ import annotations` (ab 3.7 zulaessig) und vor der ersten Annotation/Import; Exit 1 bestaetigt. Guard-Syntax: nur sys, tuple-Vergleich, str.format/Konkatenation -> parst unter 3.6. Python>=3.10 (venv): alle 6 Module ohne Ausgabe, Exit 0. Gezielter Test tests/test_python_mindestversion_785.py: 4 passed. Docstring-Diff und README/CLAUDE.md-Diff gelesen.
**Implementierer:** (nicht beteiligt)

### Runde 2
**Adversary:** Nachgehakt: Massker-Risiko durch `except ImportError: pass` bei kaputtem Guard-Modul (nur ImportError, SyntaxError wuerde laut bleiben) -> akzeptabel. hooks.json unveraendert, Gate-Logik unveraendert (Diff nur Header-Bloecke + Docstring). Keine Befunde ausser LOW-Hinweis unten.

Finding F001:
  ID: F001
  Severity: LOW
  Category: anti_pattern
  Code reference: core/hooks/hook_utils.py:16
  Description: Der Guard-Block ist in 5 Modulen kopiert; fehlt py_version_guard.py (unvollstaendige Kopie), wird der Guard still uebersprungen.
  Spec requirement: AC-1
  Conflict: Nur in nicht vorkommenden Layouts relevant; setup.py-Glob und Plugin-Cache liefern den Guard mit.
  Remediation: Keine noetig; optional Test, dass setup.py den Guard kopiert.

Confirmation:
  AC: AC-1
  Code reference: core/hooks/py_version_guard.py:14
  Evidence: Echtes Python 3.9.6: Exit 1 und stderr-Zeile mit 3.10, 3.9, Homebrew fuer alle 6 Module.
  Status: CONFIRMED

Confirmation:
  AC: AC-1
  Code reference: core/hooks/config_loader.py:18
  Evidence: Guard-Import vor allen anderen Imports, Fallback-Pfad getestet.
  Status: CONFIRMED

Confirmation:
  AC: AC-1
  Code reference: core/hooks/dirigent_sitzung.py:15
  Evidence: Exit 1 unter 3.9.
  Status: CONFIRMED

Confirmation:
  AC: AC-1
  Code reference: core/hooks/herdr_resume.py:17
  Evidence: Exit 1 unter 3.9.
  Status: CONFIRMED

Confirmation:
  AC: AC-1
  Code reference: core/hooks/process_watchdog.py:23
  Evidence: Exit 1 unter 3.9.
  Status: CONFIRMED

Confirmation:
  AC: AC-1
  Code reference: core/hooks/plugin_refresh.py:31
  Evidence: Inline-Guard nach __future__, vor erster Annotation; Exit 1 unter 3.9.
  Status: CONFIRMED

Confirmation:
  AC: AC-2
  Code reference: core/hooks/hook_utils.py:16
  Evidence: Unter venv-Python >=3.10 alle 6 Module ohne Ausgabe, Exit 0; 4 Tests gruen.
  Status: CONFIRMED

Confirmation:
  AC: AC-3
  Code reference: core/hooks/qa_gate.py:646
  Evidence: Docstring nennt "Zombie oder bereits abgeholte PID" und "Fremde lebende Prozesse meldet kqueue bis zur Frist nicht (False)".
  Status: CONFIRMED

Confirmation:
  AC: AC-4
  Code reference: core/hooks/qa_gate.py:31
  Evidence: README.md (Requirement-Zeile) und CLAUDE.md:86 nennen Python 3.10; qa_gate laedt Guard ueber hook_utils vor erster Annotation (Exit 1 unter 3.9 belegt).
  Status: CONFIRMED

## Herkunft der Vorbedingungen
kein Sprachprofil konfiguriert (`precondition_origins.default_lang`)

## Verdict
**VERIFIED**

## Geprüfte Dateien

- sha256:9a1143c2d9e55902e47d6348e555dac901a448cb88b665e14fb5194dd49d24f4  core/hooks/config_loader.py
- sha256:9cf4e503de4108359f9a2056577eb1c0abd16a2d7ce870b4bf124b272e4ec225  core/hooks/dirigent_sitzung.py
- sha256:528c2b521ab6e3cf712cddf38fead698b4729950a8fd8c25cba4aac563f97324  core/hooks/herdr_resume.py
- sha256:176afc962267ac1bef857332749e78f3f1285f341e0c9edf616501a937802fb8  core/hooks/hook_utils.py
- sha256:62658ffc71f30ba0ae9946f4d3d7f68e9ac36faabf504dfbb81caf62324c5fb9  core/hooks/plugin_refresh.py
- sha256:97921c961d609909673f834024b5ae13d6ed3614b7425d069f15ff7681513940  core/hooks/process_watchdog.py
- sha256:f5ad672947915db51630d66f2af2be80727842f540b8bb4061ede72c329f5e54  core/hooks/py_version_guard.py
- sha256:a164474b7e614f148595f930a01516c69b83e3e6976c326d77be5e8823db52f3  core/hooks/qa_gate.py

## Prüfbasis

- base: 852bad97e3e364a17f431195ec34d54dc60f80df
- blob:6bb671119a7602775292c8468fb8bfeafa5fe98f  core/hooks/config_loader.py
- blob:10c95b8a51d0fba6fb4ee3ed470106eb8a705c53  core/hooks/dirigent_sitzung.py
- blob:a12a37be59a7f1119b618a3fee6d3947ee3860d3  core/hooks/herdr_resume.py
- blob:83f98827f82a38bf741406b8d0d1494dc600c8ea  core/hooks/hook_utils.py
- blob:cf482bbd92a3742443b2cf9bb53623048421533d  core/hooks/plugin_refresh.py
- blob:77e3836c0f923c2ad1b3cdfc8a50843cb96d9d94  core/hooks/process_watchdog.py
- blob:dff44c42166f00e5d00eb420ba9444f4c71f0ae7  core/hooks/py_version_guard.py
- blob:3c0b0781eb1b3b81dc44d2fe50fcac4ccbfd3dd6  core/hooks/qa_gate.py
- fp:813d889454ff325fcb4e37dcbc9fc0df924f825fff88edfa3dbe834d582e4738  core/hooks/config_loader.py
- fp:813d889454ff325fcb4e37dcbc9fc0df924f825fff88edfa3dbe834d582e4738  core/hooks/dirigent_sitzung.py
- fp:813d889454ff325fcb4e37dcbc9fc0df924f825fff88edfa3dbe834d582e4738  core/hooks/herdr_resume.py
- fp:813d889454ff325fcb4e37dcbc9fc0df924f825fff88edfa3dbe834d582e4738  core/hooks/hook_utils.py
- fp:e3b969952397db1e631ecc67b69ec0dc408f6cc376200eb5d36a15369bb5062c  core/hooks/plugin_refresh.py
- fp:813d889454ff325fcb4e37dcbc9fc0df924f825fff88edfa3dbe834d582e4738  core/hooks/process_watchdog.py
- fp:2b36db662cbefb62071b4c8a4cbaf8f1ca09752c569d552ba871d3c7dead39ae  core/hooks/py_version_guard.py
- fp:01ace1b2654d0e5a3ac392f4a1bd751061572a5c7f2b3f411050a602bbc847ce  core/hooks/qa_gate.py

## Geprüfte Dateien

- sha256:9a1143c2d9e55902e47d6348e555dac901a448cb88b665e14fb5194dd49d24f4  core/hooks/config_loader.py
- sha256:9cf4e503de4108359f9a2056577eb1c0abd16a2d7ce870b4bf124b272e4ec225  core/hooks/dirigent_sitzung.py
- sha256:528c2b521ab6e3cf712cddf38fead698b4729950a8fd8c25cba4aac563f97324  core/hooks/herdr_resume.py
- sha256:176afc962267ac1bef857332749e78f3f1285f341e0c9edf616501a937802fb8  core/hooks/hook_utils.py
- sha256:62658ffc71f30ba0ae9946f4d3d7f68e9ac36faabf504dfbb81caf62324c5fb9  core/hooks/plugin_refresh.py
- sha256:97921c961d609909673f834024b5ae13d6ed3614b7425d069f15ff7681513940  core/hooks/process_watchdog.py
- sha256:f5ad672947915db51630d66f2af2be80727842f540b8bb4061ede72c329f5e54  core/hooks/py_version_guard.py
- sha256:a164474b7e614f148595f930a01516c69b83e3e6976c326d77be5e8823db52f3  core/hooks/qa_gate.py

## Prüfbasis

- base: 852bad97e3e364a17f431195ec34d54dc60f80df
- blob:6bb671119a7602775292c8468fb8bfeafa5fe98f  core/hooks/config_loader.py
- blob:10c95b8a51d0fba6fb4ee3ed470106eb8a705c53  core/hooks/dirigent_sitzung.py
- blob:a12a37be59a7f1119b618a3fee6d3947ee3860d3  core/hooks/herdr_resume.py
- blob:83f98827f82a38bf741406b8d0d1494dc600c8ea  core/hooks/hook_utils.py
- blob:cf482bbd92a3742443b2cf9bb53623048421533d  core/hooks/plugin_refresh.py
- blob:77e3836c0f923c2ad1b3cdfc8a50843cb96d9d94  core/hooks/process_watchdog.py
- blob:dff44c42166f00e5d00eb420ba9444f4c71f0ae7  core/hooks/py_version_guard.py
- blob:3c0b0781eb1b3b81dc44d2fe50fcac4ccbfd3dd6  core/hooks/qa_gate.py
- fp:813d889454ff325fcb4e37dcbc9fc0df924f825fff88edfa3dbe834d582e4738  core/hooks/config_loader.py
- fp:813d889454ff325fcb4e37dcbc9fc0df924f825fff88edfa3dbe834d582e4738  core/hooks/dirigent_sitzung.py
- fp:813d889454ff325fcb4e37dcbc9fc0df924f825fff88edfa3dbe834d582e4738  core/hooks/herdr_resume.py
- fp:813d889454ff325fcb4e37dcbc9fc0df924f825fff88edfa3dbe834d582e4738  core/hooks/hook_utils.py
- fp:e3b969952397db1e631ecc67b69ec0dc408f6cc376200eb5d36a15369bb5062c  core/hooks/plugin_refresh.py
- fp:813d889454ff325fcb4e37dcbc9fc0df924f825fff88edfa3dbe834d582e4738  core/hooks/process_watchdog.py
- fp:2b36db662cbefb62071b4c8a4cbaf8f1ca09752c569d552ba871d3c7dead39ae  core/hooks/py_version_guard.py
- fp:01ace1b2654d0e5a3ac392f4a1bd751061572a5c7f2b3f411050a602bbc847ce  core/hooks/qa_gate.py

## Geprüfte Dateien

- sha256:9a1143c2d9e55902e47d6348e555dac901a448cb88b665e14fb5194dd49d24f4  core/hooks/config_loader.py
- sha256:9cf4e503de4108359f9a2056577eb1c0abd16a2d7ce870b4bf124b272e4ec225  core/hooks/dirigent_sitzung.py
- sha256:528c2b521ab6e3cf712cddf38fead698b4729950a8fd8c25cba4aac563f97324  core/hooks/herdr_resume.py
- sha256:176afc962267ac1bef857332749e78f3f1285f341e0c9edf616501a937802fb8  core/hooks/hook_utils.py
- sha256:62658ffc71f30ba0ae9946f4d3d7f68e9ac36faabf504dfbb81caf62324c5fb9  core/hooks/plugin_refresh.py
- sha256:97921c961d609909673f834024b5ae13d6ed3614b7425d069f15ff7681513940  core/hooks/process_watchdog.py
- sha256:f5ad672947915db51630d66f2af2be80727842f540b8bb4061ede72c329f5e54  core/hooks/py_version_guard.py
- sha256:a164474b7e614f148595f930a01516c69b83e3e6976c326d77be5e8823db52f3  core/hooks/qa_gate.py

## Prüfbasis

- base: 852bad97e3e364a17f431195ec34d54dc60f80df
- blob:6bb671119a7602775292c8468fb8bfeafa5fe98f  core/hooks/config_loader.py
- blob:10c95b8a51d0fba6fb4ee3ed470106eb8a705c53  core/hooks/dirigent_sitzung.py
- blob:a12a37be59a7f1119b618a3fee6d3947ee3860d3  core/hooks/herdr_resume.py
- blob:83f98827f82a38bf741406b8d0d1494dc600c8ea  core/hooks/hook_utils.py
- blob:cf482bbd92a3742443b2cf9bb53623048421533d  core/hooks/plugin_refresh.py
- blob:77e3836c0f923c2ad1b3cdfc8a50843cb96d9d94  core/hooks/process_watchdog.py
- blob:dff44c42166f00e5d00eb420ba9444f4c71f0ae7  core/hooks/py_version_guard.py
- blob:3c0b0781eb1b3b81dc44d2fe50fcac4ccbfd3dd6  core/hooks/qa_gate.py
- fp:813d889454ff325fcb4e37dcbc9fc0df924f825fff88edfa3dbe834d582e4738  core/hooks/config_loader.py
- fp:813d889454ff325fcb4e37dcbc9fc0df924f825fff88edfa3dbe834d582e4738  core/hooks/dirigent_sitzung.py
- fp:813d889454ff325fcb4e37dcbc9fc0df924f825fff88edfa3dbe834d582e4738  core/hooks/herdr_resume.py
- fp:813d889454ff325fcb4e37dcbc9fc0df924f825fff88edfa3dbe834d582e4738  core/hooks/hook_utils.py
- fp:e3b969952397db1e631ecc67b69ec0dc408f6cc376200eb5d36a15369bb5062c  core/hooks/plugin_refresh.py
- fp:813d889454ff325fcb4e37dcbc9fc0df924f825fff88edfa3dbe834d582e4738  core/hooks/process_watchdog.py
- fp:2b36db662cbefb62071b4c8a4cbaf8f1ca09752c569d552ba871d3c7dead39ae  core/hooks/py_version_guard.py
- fp:01ace1b2654d0e5a3ac392f4a1bd751061572a5c7f2b3f411050a602bbc847ce  core/hooks/qa_gate.py
