bump: patch

### Changed — Hooks ohne Auflösung des aktiven Workflows (#1712, Teil 4h)

- `hook_utils` ohne `resolve_active_workflow`, `get_active_workflow_name` und die Zeiger-/Besitzerin-Logik (`.claude/active_workflows/`).
- Override-Token gilt immer global (`__global__`); `bash_gate` prüft nur noch `has_valid_token()`.
- `post_bash` ohne Testlauf-Erkennung (`last_test_run`).
