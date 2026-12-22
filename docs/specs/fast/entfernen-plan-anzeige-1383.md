# Mini-Spec: Plan-Anzeige des alten herdr entfernen (#1383, Epic #1217)

Das alte herdr ist seit 18.12.2026 abgeschaltet (henemm-infra#772). Der Plan-Pane-Mechanismus
(Fenster „Workflow“ rechts neben Claude, `plan --watch`) hat in der neuen Herdr-App keine Wirkung.

## Acceptance Criteria
- **AC-1:** Given der Plan-Pane-Block in `core/hooks/herdr_bridge.py` / When #1383 umgesetzt ist / Then sind `open_plan_pane`, `open_plan_pane_for_active`, `plan_pane_enabled`, der Runner (`run_plan_pane`, `_pp_open`, `_pp_sweep`, `_pp_spawn_watcher`, Sweep-/Lock-/Owner-Helfer), `run_plan_pane_close` und die CLI-Modi `plan-pane` und `plan-pane-close` entfernt; ein Aufruf mit diesen Modi endet weiter still mit Exit 0.
- **AC-2:** Given die geteilten Helfer / When der Block entfernt ist / Then bleiben `_pp_log`, `_pp_call`, `_pp_flock`, `_pp_quick`, `_pp_store`, `_pp_list`, `_pp_tokens` und `plan_pane_settings().machines` unverändert funktionsfähig (Handoff, Start, Abschluss-Aufräumen und die Übersicht der Leitstände nutzen sie).
- **AC-3:** Given `workflow.py` und `session_banner.py` / When ein Workflow startet, eine Sitzung beginnt oder ein Auftrag aufgenommen wird / Then wird kein Plan-Pane mehr geöffnet (`open_plan_pane` beim Start, `_queue_open_plan_pane`, `open_plan_pane_for_active`, der Aufruf in `_record_started`); `workflow.py plan` (einmalige Ausgabe) funktioniert unverändert, `plan --open` und `plan --watch` samt Watch-Hilfen entfallen.
- **AC-4:** Given die Hook-Registrierung im Plugin und im Projekt / When die Konfiguration geladen wird / Then fehlt der SessionEnd-Hook `plan-pane-close`; alle anderen SessionEnd-Hooks bleiben, beide JSON-Dateien sind gültig.
- **AC-5:** Given `config.yaml` und `scripts/e2e_plan_pane.sh` / When aufgeräumt ist / Then sind `herdr.plan_pane.enabled` und `ratio` und das E2E-Skript entfernt; `plan_pane.machines` bleibt.
- **AC-6:** Given die Tests / When die betroffenen Tests laufen / Then sind `test_herdr_plan_pane_reuse_493` und `test_plan_pane_lifecycle_496` entfernt, `test_herdr_plan_pane_476`, `_478`, `_765`, `test_rueckbau_autoclear_663` und weitere Fundstellen angepasst, und alle betroffenen Tests sowie die Handoff-Tests sind grün.
- **AC-7:** Given die neue Herdr-App / When die Entfernung geprüft wird / Then ist per Suche nach `plan_pane`, `open_plan_pane` und `plan-pane` belegt, dass `hc`/`herdr-app`-Aufrufer, `dirigent_*.py` und die App-Labels (`_app_labels`) keinen entfernten Teil verwenden.

## Was darf sich nicht ändern
- Handoff, Sitzungsstart, Abschluss-Aufräumen, App-Labels und `workflow.py plan` (einmalig).
- `lage_uebersicht.py` und alles, was `dirigent_*.py` noch braucht (bis #1155).

## Manuelle Test-Schritte
1. Suche nach `open_plan_pane` und `plan-pane` in core, hooks und scripts zeigt nur Rückwärtsverträglichkeit (Exit 0) oder nichts.
2. `python3 core/hooks/herdr_bridge.py plan-pane` endet mit Exit 0 ohne Wirkung.

## Inline-Test (wird während Implementierung geschrieben)
- [ ] Test: Start eines Workflows ruft keinen Plan-Pane-Runner auf; alte CLI-Modi enden still mit Exit 0.
