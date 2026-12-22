bump: patch
### Removed — Plan-Anzeige des alten herdr entfernt (#1383)
- Der Plan-Pane-Mechanismus (Fenster „Workflow“ neben Claude, `plan --watch`, `plan --open`, SessionEnd-Hook `plan-pane-close`, `herdr.plan_pane.enabled`/`ratio`, `scripts/e2e_plan_pane.sh`) entfällt; das alte herdr ist seit 18.12.2026 abgeschaltet. `workflow.py plan` (einmalige Ausgabe) und `herdr.plan_pane.machines` bleiben; die Modi `plan-pane` und `plan-pane-close` enden weiter still mit Exit 0.
