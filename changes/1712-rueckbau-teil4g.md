bump: patch

### Changed — Sitzungsregister und Übergabe-Brücke ohne Workflow-State (#1712, Teil 4g)

- `session_singleton_guard`: Registereinträge tragen nur noch `worktree`, `branch` und ein per `claim` gesetztes `issue`; `workflow`, `phase` und `issue_claim_workflow` werden nicht mehr gesetzt und verschwinden aus Alteinträgen beim nächsten Schreiben.
- `herdr_bridge._hc_marker_for`: eine Übergabe belegen nur noch Startumgebung und Auftrag (`handoff.pane`), keine Workflow-States mehr.
- Tests der entfernten Workflow-Kopplung entfallen (u. a. `test_session_register_cwd_coupling_109.py`); neu `test_rueckbau_1712_teil4g.py`.
