bump: patch

### Changed — workflow.py liest keinen Workflow-State mehr (#1712, Teil 4f)

- `read_active_workflow_fast`, die Suche nach Workflow-Dateien für `base-ref` und die toten Helfer (`_score_stage`, `_worktree_root_if_any`, `_atomic_write`, `_read_workflow`) entfallen; `hook_utils.workflow_base_ref` ebenso.
- `workflow.py base-ref` meldet den Standardzweig von `origin` (`origin/HEAD`, sonst `origin/main`); ein Argument wird hingenommen und nicht mehr gebraucht.
- Das eigene Issue für `handoff` kommt aus dem Sitzungsregister, sonst aus der führenden Nummer im Namen der Arbeitskopie (`1712-rueckbau` → #1712).
- `autonomy.session_model.deep` wirkt nicht mehr (hing an Score und Phasenbefehl); es gilt nur `default`.
