# Adversary Dialog — herdr-alte-zweige-1386
Spec: docs/specs/fast/herdr-alte-zweige-1386.md
Datum: 2026-12-22 11:19

## Checkliste
- [x] **AC-1:** Given `herdr_bridge.py` / When der Rückbau fertig ist / Then fehlen `run_herdr`, `_base_args`, `_next_seq`, `parse_session_scope`, `session_scope`, `_pane` (falls ohne Aufrufer), `_hc_pane_info`, `_hc_close_workspace` und `_hc_drop_auftrag`, und `grep` findet im Modul keinen `pane report-metadata`-, `pane get`-, `pane close`-, `tab close`-, `workspace close`- oder `agent wait`-Aufruf des alten herdr mehr in den `_hc_*`-, Anzeige- und Eigenkennungs-Funktionen.
- [x] **AC-2:** Given eine Sitzung in der neuen App / When `eigene_sitzung`, `_steuerung`, `clear`, `report_workflow`, `report_active` laufen / Then gilt nur noch der App-Weg (Terminal-ID, `hc label`); ausserhalb der App (kein `HC_TERMINAL_ID`) sind sie wie bisher ein stilles No-op bzw. `None`, und `HERDR_PANE_ID` wird nirgends mehr gelesen.
- [x] **AC-3:** Given `_hc_state`, `_hc_wait`, `_hc_open_reason`, `_hc_close`, `close_predecessor` / When sie mit dem `hc`-Binary laufen / Then verhalten sie sich unverändert (Zustand per `herdr_app.zustand`, Warten per `ruht_abwarten`, Schliessen per `hc kill`); der Rückfall auf `HERDR_BIN_PATH`/`HERDR_PANE_ID` in `close_predecessor` entfällt (ohne `hc` kommt `False` mit klarem Grund, kein Absturz).
- [x] **AC-4:** Given `workflow.py` / When der Rückbau fertig ist / Then fehlen `_session_scope` und `_in_herdr_session`, `_refresh_suggestion` holt den Vorschlag ohne Sitzungs-Epic (`scope=None`), und der Zeiger je Sitzung (`_write_own_pointer`) trägt die Terminal-ID der neuen App oder `""`.
- [x] **AC-5:** Given `next_suggestion.py` und `hook_utils.py` / When der Rückbau fertig ist / Then fehlt `next_suggestion._workspace` (Cache hängt nicht mehr am Workspace) und `auftrag_owner_key` liest `HERDR_WORKSPACE_ID` nicht mehr, sondern nur `CLAUDE_CODE_SESSION_ID` (`session-<id>`).
- [x] **AC-6:** Given die Tests / When `test_herdr_sidebar_466`, `test_sitzungs_backlog_613_610`, `test_anzeige_auto_modus_1072` und alle weiteren Tests, die alte Zweige prüften, laufen / Then prüfen sie den Weg der neuen App (Labels `openspec.*`, `session-<id>`-Schlüssel), tote Prüfungen des alten Wegs sind entfernt, und die ganze Gruppe der herdr-berührenden Tests ist grün (Ausgangsstand: 3504 grün, 21 übersprungen).

## Dialog

### Runde 1
**Adversary:** Spec-Abgleich AC-1 bis AC-6 per Diff gegen c70e9404, grep nach Aufrufern entfernter Namen, Import aller core/hooks/*.py, Probelauf ohne `hc`.
**Implementierer:** Alle sechs AC bestätigt. Entfernte Namen haben keine Aufrufer ausser dem Pin-Test. 
Code reference: core/hooks/herdr_bridge.py:276
Code reference: core/hooks/herdr_bridge.py:1373
Code reference: core/hooks/workflow.py:6961
Code reference: core/hooks/workflow.py:2735
Code reference: core/hooks/next_suggestion.py:647
Code reference: core/hooks/hook_utils.py:3238
Dirigent-Code unverändert. Gesamtlauf 9343 passed, 39 skipped, 0 failed.

### Runde 2
**Adversary:** F001 LOW: nach /clear wechselt der Owner-Key von dirigent_uebernehmen; Test deckt den Fall CLAUDE_PID gleich/Session-ID neu nicht mehr ab. F002 LOW: herdr_env.py und dirigent_* lesen HERDR_PANE_ID weiter (ausserhalb Scope, Dirigent bis #1155). F003 LOW: Befehlstexte klaeren/bauen/pruefen nennen noch das alte herdr (Doku, ausserhalb Scope).
**Implementierer:** Alle drei ohne Blockade: F001 ist die in AC-5 vorgesehene Folge (Fallback über _auftrag_predecessor), F002/F003 liegen ausserhalb des Scopes; Folgearbeit separat.

## Herkunft der Vorbedingungen

Keine Vorbedingungen ausserhalb der Spec.

## Verdict
VERDICT: VERIFIED

## Geprüfte Dateien

- sha256:5b9db5b665582ee197864a5aa55d1576d375cf396f47c4740273ba33d5162a52  core/hooks/herdr_bridge.py
- sha256:3db4ef3a1f67adfb1c609a219fa9c77e121e543d467ac61f8ccc9dae63fe807a  core/hooks/hook_utils.py
- sha256:c4a32f467a21385f2cdf400cbea95040439fc7da7a5e71fe668510b75ae80489  core/hooks/next_suggestion.py
- sha256:7d5dd36161d0d40f3c140078c1a97e532ebc33d3789248c6c7c9b14289e3b71a  core/hooks/workflow.py

## Prüfbasis

- base: c70e9404ea9239774e52177ea2efb2270c452a42
- blob:6569966c2551d23398e3f934cd86cfbf5ebc2059  core/hooks/herdr_bridge.py
- blob:566f822f7f53e835ab8237deb4553a7abd45ce72  core/hooks/hook_utils.py
- blob:b9ae8c844056bb9a1b76fc456a3dfd5fb1eb0bff  core/hooks/next_suggestion.py
- blob:a4b3c9e0638dbfe34c7b818f6a540533b59d382d  core/hooks/workflow.py
- fp:ce566543d7e5dc41ff8bdb9bee4cc753853cdc764b5538b924f1ef4280043790  core/hooks/herdr_bridge.py
- fp:6b5156a4b0696fd306dc40d3fb4ca0d2884a19e3040483ed5448294cfc9f5107  core/hooks/hook_utils.py
- fp:1b592a29e81fbee6cac177427b33b019b4e44ee9242cdbe9d1cf794d2f5b3bda  core/hooks/next_suggestion.py
- fp:7d2717864b0e7a8844df8d3676398ae8bea43ae20b2aea98ec8aa688b5b27d4e  core/hooks/workflow.py

## Geprüfte Dateien

- sha256:5b9db5b665582ee197864a5aa55d1576d375cf396f47c4740273ba33d5162a52  core/hooks/herdr_bridge.py
- sha256:3db4ef3a1f67adfb1c609a219fa9c77e121e543d467ac61f8ccc9dae63fe807a  core/hooks/hook_utils.py
- sha256:c4a32f467a21385f2cdf400cbea95040439fc7da7a5e71fe668510b75ae80489  core/hooks/next_suggestion.py
- sha256:7d5dd36161d0d40f3c140078c1a97e532ebc33d3789248c6c7c9b14289e3b71a  core/hooks/workflow.py

## Prüfbasis

- base: e915921cd06f72ed4763ad04aec2f3235eb72390
- blob:6569966c2551d23398e3f934cd86cfbf5ebc2059  core/hooks/herdr_bridge.py
- blob:566f822f7f53e835ab8237deb4553a7abd45ce72  core/hooks/hook_utils.py
- blob:b9ae8c844056bb9a1b76fc456a3dfd5fb1eb0bff  core/hooks/next_suggestion.py
- blob:a4b3c9e0638dbfe34c7b818f6a540533b59d382d  core/hooks/workflow.py
- fp:ce566543d7e5dc41ff8bdb9bee4cc753853cdc764b5538b924f1ef4280043790  core/hooks/herdr_bridge.py
- fp:6b5156a4b0696fd306dc40d3fb4ca0d2884a19e3040483ed5448294cfc9f5107  core/hooks/hook_utils.py
- fp:1b592a29e81fbee6cac177427b33b019b4e44ee9242cdbe9d1cf794d2f5b3bda  core/hooks/next_suggestion.py
- fp:7d2717864b0e7a8844df8d3676398ae8bea43ae20b2aea98ec8aa688b5b27d4e  core/hooks/workflow.py
