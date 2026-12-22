# Mini-Spec: alten-startweg-entfernen-1385 (Issue #1385)

Das alte herdr ist seit 18.12.2026 auf allen Rechnern abgeschaltet (Epic #1217). `_start_session` in
`core/hooks/herdr_bridge.py` enthält noch den alten Start über Arbeitsbereich, Tab und Split. Dieser Zweig ist tot.

## Scope

- In: `_start_session` behält nur den Start über die neue Herdr-App (`_start_app`); ohne App-Ziel klarer Fehlschlag
  (`ok=False`, Grund „keine Herdr-App“), nie ein Start über den alten Weg. Entfernt werden die nur dafür genutzten Helfer
  `_ss_verified`, `_env_args`, `_ss_workspace`, `_ss_run_workspace`, `_ss_tab`, `_ss_split` samt veraltetem Docstring.
  Tests, die nur den alten Weg prüfen, werden angepasst oder entfernt.
- Out: `_ss_field`, `_ss_done`, `remote_cwd`, `_start_session_remote` und `_ssr_*` (Dirigent, bleibt bis #1155);
  die Signatur von `start_session` (Parameter `workspace`, `handoff`) bleibt, damit Aufrufer nicht brechen.

## Acceptance Criteria

- **AC-1:** `herdr_bridge` enthält die Helfer `_ss_verified`, `_env_args`, `_ss_workspace`, `_ss_run_workspace`, `_ss_tab`, `_ss_split` nicht mehr; Test prüft per `hasattr`.
- **AC-2:** Mit App-Ziel startet `start_session` unverändert über die neue Herdr-App (`_start_app`); Pane landet in `info["pane"]`.
- **AC-3:** Ohne App-Ziel liefert `start_session` `(False, <Grund mit „Herdr-App“>)`, ruft kein herdr-Programm mit `workspace create`, `tab create` oder `pane split` auf und wirft nie.
- **AC-4:** `_ss_field`, `_ss_done`, `remote_cwd` und der Fernstart (`start_session_remote`) arbeiten unverändert; die zugehörigen Tests bleiben grün.
- **AC-5:** Die gesamte Testsuite ist grün; Tests des alten Wegs sind entfernt oder auf den neuen Weg umgestellt.

## Alternative

Alten Zweig als Rückfall behalten: verworfen, das alte herdr existiert nirgends mehr; ein Rückfall wäre toter Code, der Fehler verdeckt.

## Test Plan

- Neuer Test: Helfer weg (AC-1), Start ohne App-Ziel schlägt klar fehl und ruft nichts Altes auf (AC-3), Start mit App-Ziel (AC-2).
- Alte Tab/Split/Arbeitsbereich-Tests (`test_handoff_tab_694`, `test_handoff_workspace_743`, `test_handoff_667`, `test_fix_728_handoff_plugin` u. a.) anpassen oder löschen; Gesamtlauf `pytest -n 4`.

## Definition of Done

- Tests zuerst rot, dann grün; Suite grün; Notizdatei `changes/1385-alten-startweg-entfernen.md`.
