# Mini-Spec: Alte Zweige des früheren herdr in Brücke, Workflow und Vorschlag entfernen (#1386)

Teil von Epic #1217. Rein technischer Rückbau: das alte herdr ist abgeschaltet, in der neuen
Herdr-App (`hc`) ändert sich nichts. Code, den `dirigent_*.py` noch braucht (`_binary`,
`_pp_*`, `start_session_remote`, `close_pane_workspace`, `prompt_pane`, `pane_lesen`,
`kein_agent`, `next_suggestion._fetch_session`, `fetch(scope=…)`), bleibt bis #1155 stehen.

## Acceptance Criteria
- **AC-1:** Given `herdr_bridge.py` / When der Rückbau fertig ist / Then fehlen `run_herdr`,
  `_base_args`, `_next_seq`, `parse_session_scope`, `session_scope`, `_pane` (falls ohne Aufrufer),
  `_hc_pane_info`, `_hc_close_workspace` und `_hc_drop_auftrag`, und `grep` findet im Modul keinen
  `pane report-metadata`-, `pane get`-, `pane close`-, `tab close`-, `workspace close`- oder
  `agent wait`-Aufruf des alten herdr mehr in den `_hc_*`-, Anzeige- und Eigenkennungs-Funktionen.
- **AC-2:** Given eine Sitzung in der neuen App / When `eigene_sitzung`, `_steuerung`, `clear`,
  `report_workflow`, `report_active` laufen / Then gilt nur noch der App-Weg (Terminal-ID, `hc label`);
  ausserhalb der App (kein `HC_TERMINAL_ID`) sind sie wie bisher ein stilles No-op bzw. `None`,
  und `HERDR_PANE_ID` wird nirgends mehr gelesen.
- **AC-3:** Given `_hc_state`, `_hc_wait`, `_hc_open_reason`, `_hc_close`, `close_predecessor` /
  When sie mit dem `hc`-Binary laufen / Then verhalten sie sich unverändert (Zustand per
  `herdr_app.zustand`, Warten per `ruht_abwarten`, Schliessen per `hc kill`); der Rückfall auf
  `HERDR_BIN_PATH`/`HERDR_PANE_ID` in `close_predecessor` entfällt (ohne `hc` kommt
  `False` mit klarem Grund, kein Absturz).
- **AC-4:** Given `workflow.py` / When der Rückbau fertig ist / Then fehlen `_session_scope` und
  `_in_herdr_session`, `_refresh_suggestion` holt den Vorschlag ohne Sitzungs-Epic (`scope=None`),
  und der Zeiger je Sitzung (`_write_own_pointer`) trägt die Terminal-ID der neuen App oder `""`.
- **AC-5:** Given `next_suggestion.py` und `hook_utils.py` / When der Rückbau fertig ist / Then fehlt
  `next_suggestion._workspace` (Cache hängt nicht mehr am Workspace) und `auftrag_owner_key`
  liest `HERDR_WORKSPACE_ID` nicht mehr, sondern nur `CLAUDE_CODE_SESSION_ID` (`session-<id>`).
- **AC-6:** Given die Tests / When `test_herdr_sidebar_466`, `test_sitzungs_backlog_613_610`,
  `test_anzeige_auto_modus_1072` und alle weiteren Tests, die alte Zweige prüften, laufen /
  Then prüfen sie den Weg der neuen App (Labels `openspec.*`, `session-<id>`-Schlüssel), tote
  Prüfungen des alten Wegs sind entfernt, und die ganze Gruppe der herdr-berührenden Tests ist grün
  (Ausgangsstand: 3504 grün, 21 übersprungen).

## Was darf sich nicht ändern
- Dirigent-Code und seine Tests (Fernstart, `pane_lesen`, `prompt_pane`, `close_pane_workspace`).
- Verhalten der neuen App: gleiche Labels, gleiches Schliessen der Vorgängerin per `hc kill`,
  gleicher Start per `herdr_app.starten`.

## Manuelle Test-Schritte
1. Keine (alles automatisiert, nichts Sichtbares).

## Inline-Test (wird während Implementierung geschrieben)
- [ ] Test, dass die entfernten Namen nicht mehr existieren (AC-1, AC-4, AC-5)
- [ ] Bestehende App-Tests (`test_herdr_app_*`, `test_fix_706_vorgaengerin`, `test_issue_1382_*`) bleiben grün

## Scope
`core/hooks/herdr_bridge.py`, `core/hooks/workflow.py`, `core/hooks/next_suggestion.py`,
`core/hooks/hook_utils.py` (nur Entfernen alter Zweige) sowie die betroffenen Tests unter `tests/`.

## Definition of Done
Alle AC erfüllt, Gruppe der herdr-berührenden Tests grün, Notizdatei `changes/1386-alte-zweige.md`.

## Test Plan
Bestehende Tests auf die App-Umgebung (`HC_TERMINAL_ID`, Fake-`hc`) umstellen oder entfernen, wenn sie
nur den alten Weg prüften; ein Test pinnt das Fehlen der entfernten Namen.
