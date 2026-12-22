# Adversary Dialog — entfernen-plan-anzeige-1383
Spec: docs/specs/fast/entfernen-plan-anzeige-1383.md
Datum: 2026-12-22 06:16

## Checkliste
- [x] **AC-1:** Given der Plan-Pane-Block in `core/hooks/herdr_bridge.py` / When #1383 umgesetzt ist / Then sind `open_plan_pane`, `open_plan_pane_for_active`, `plan_pane_enabled`, der Runner (`run_plan_pane`, `_pp_open`, `_pp_sweep`, `_pp_spawn_watcher`, Sweep-/Lock-/Owner-Helfer), `run_plan_pane_close` und die CLI-Modi `plan-pane` und `plan-pane-close` entfernt; ein Aufruf mit diesen Modi endet weiter still mit Exit 0.
- [x] **AC-2:** Given die geteilten Helfer / When der Block entfernt ist / Then bleiben `_pp_log`, `_pp_call`, `_pp_flock`, `_pp_quick`, `_pp_store`, `_pp_list`, `_pp_tokens` und `plan_pane_settings().machines` unverändert funktionsfähig (Handoff, Start, Abschluss-Aufräumen und die Übersicht der Leitstände nutzen sie).
- [x] **AC-3:** Given `workflow.py` und `session_banner.py` / When ein Workflow startet, eine Sitzung beginnt oder ein Auftrag aufgenommen wird / Then wird kein Plan-Pane mehr geöffnet (`open_plan_pane` beim Start, `_queue_open_plan_pane`, `open_plan_pane_for_active`, der Aufruf in `_record_started`); `workflow.py plan` (einmalige Ausgabe) funktioniert unverändert, `plan --open` und `plan --watch` samt Watch-Hilfen entfallen.
- [x] **AC-4:** Given die Hook-Registrierung im Plugin und im Projekt / When die Konfiguration geladen wird / Then fehlt der SessionEnd-Hook `plan-pane-close`; alle anderen SessionEnd-Hooks bleiben, beide JSON-Dateien sind gültig.
- [x] **AC-5:** Given `config.yaml` und `scripts/e2e_plan_pane.sh` / When aufgeräumt ist / Then sind `herdr.plan_pane.enabled` und `ratio` und das E2E-Skript entfernt; `plan_pane.machines` bleibt.
- [x] **AC-6:** Given die Tests / When die betroffenen Tests laufen / Then sind `test_herdr_plan_pane_reuse_493` und `test_plan_pane_lifecycle_496` entfernt, `test_herdr_plan_pane_476`, `_478`, `_765`, `test_rueckbau_autoclear_663` und weitere Fundstellen angepasst, und alle betroffenen Tests sowie die Handoff-Tests sind grün.
- [x] **AC-7:** Given die neue Herdr-App / When die Entfernung geprüft wird / Then ist per Suche nach `plan_pane`, `open_plan_pane` und `plan-pane` belegt, dass `hc`/`herdr-app`-Aufrufer, `dirigent_*.py` und die App-Labels (`_app_labels`) keinen entfernten Teil verwenden.

## Dialog

### Runde 1
**Adversary:** Alle 7 ACs geprüft: Namen weg bzw. Helfer da (hasattr), `plan-pane`/`plan-pane-close` Exit 0 ohne Ausgabe, pyflakes ohne undefinierte Namen, `workflow.py plan`/`--watch`/`--open` Exit 0 ohne Hänger, beide JSON-Dateien gültig (43 → 42 Hook-Befehle, nur plan-pane-close entfallen), config.yaml nur noch `machines`, e2e-Skript weg, Suche nach plan_pane/open_plan_pane/plan-pane nur Rückwärtsverträglichkeit, 121 + 149 Tests grün. Code reference: core/hooks/herdr_bridge.py:1938 (CLI-Zweig ohne plan-pane-Modi), core/hooks/herdr_bridge.py:1053 (_record_started ohne open_plan_pane), core/hooks/workflow.py:4515 (cmd_plan einmalig), core/hooks/session_banner.py:1001 (main ohne open_plan_pane_for_active). Verdict Runde 1: VERIFIED. Hinweis ohne Befund: tests/test_wortlaut_proben_817.py:19,94 nennt die gelöschte 496-Datei als tote Ausnahme (kosmetisch).
**Implementierer:** Kein Befund, nichts zu beheben; Hinweis zur toten Ausnahme in 817 ist kosmetisch und bleibt (Test grün).

### Runde 2
**Adversary:** `sync_cloud_hooks.py --check` synchron (42 Einträge); keine Referenzen auf e2e_plan_pane oder gelöschte Testdateien in .github, scripts, skills, commands; keine Aufrufer mit entfernten Schlüsseln (enabled/ratio/res["plan"]); Start-Smoke im leeren Repo (start, plan, SessionStart-Banner, handoff, queue add/list, handoff-cleanup) ohne Traceback/NameError. Verdict Runde 2: VERIFIED.
**Implementierer:** Kein Befund.

## Herkunft der Vorbedingungen

Keine Vorbedingungen aus Fremdquellen; Entfernung bestehenden Codes.

## Verdict
VERDICT: VERIFIED

## Belege (Code reference)
Code reference: core/hooks/herdr_bridge.py:1938
Code reference: core/hooks/herdr_bridge.py:1053
Code reference: core/hooks/workflow.py:4515
Code reference: core/hooks/session_banner.py:1001

## Geprüfte Dateien

- sha256:01000baaf7a4a2818ede74a80e47278ab278a5615442be187722cbb915ac0a83  core/hooks/herdr_bridge.py
- sha256:cbc5d4d5974476545ad50bd73c9a1ca9844691662e08b979c079bff1331e7909  core/hooks/session_banner.py
- sha256:acd39f8f6817dd6dd28baf8bbd750751138f65563c94dd951acaba06e7e1cf4e  core/hooks/workflow.py

## Prüfbasis

- base: a2f0dd737c4115df9ba96a1a1b52bd6e297db910
- blob:ac8f1b3379ff46675d32a1624744faf66af4d628  core/hooks/herdr_bridge.py
- blob:5145fe9bae78ed4b5ff68b3b37d06503d89a9b7e  core/hooks/session_banner.py
- blob:c17a43ddfefc4644db79be4683970e8eec03e6f9  core/hooks/workflow.py
- fp:bb67e5cd7659718a6607f842e4efb07f8e46664215355abf14e0fc476e40a9c4  core/hooks/herdr_bridge.py
- fp:3d52951fa3be66214e0a055a6bbb159f606770cfea569cd79a1b198352dafcb6  core/hooks/session_banner.py
- fp:44476629c7dd353b267e82e5f1a9582eceadd6a894c40554f1247ced7fe81052  core/hooks/workflow.py
