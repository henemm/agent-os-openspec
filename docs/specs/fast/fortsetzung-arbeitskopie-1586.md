# Mini-Spec: Fortsetzung nach dem Leeren startet in der Arbeitskopie (#1586)

Befund (henemm-infra#444): Nach dem automatischen Leeren (#1178) arbeitet die Sitzung im
Hauptordner und setzt dort mit `workflow.py resume` fort. Ursache: `handoff_clear_prompt`
(`core/hooks/workflow.py`) nennt nur "in diesem Worktree", ohne Pfad; die frische Sitzung
startet im Hauptordner.

## Acceptance Criteria
- **AC-1:** Given ein aktiver Workflow, dessen Sitzung in einer Arbeitskopie läuft / When
  `handoff_clear_prompt` den Fortsetzungsauftrag erzeugt / Then ist Schritt 1 der Wechsel per
  `EnterWorktree` mit dem Pfad der Arbeitskopie, vor dem Lesen des Stands mit `workflow.py resume`.
- **AC-2:** Given ein Workflow im Hauptordner (keine Arbeitskopie) / When der Auftrag erzeugt
  wird / Then bleibt er wortgleich wie bisher, ohne `EnterWorktree`-Schritt.
- **AC-3:** Given `handoff_same_prompt` ohne `worktree`-Argument (alle bisherigen Aufrufer) /
  When er aufgerufen wird / Then ist die Ausgabe unverändert.

## Was darf sich nicht ändern
- `handoff --same`, `--close-prev` und die Schließen-Zeile bleiben unberührt.

## Manuelle Test-Schritte
1. Automatisiert: `tests/test_fix_1586_fortsetzung_arbeitskopie.py`; echter Beleg nachgelagert.

## Inline-Test (wird während Implementierung geschrieben)
- [ ] Auftrag mit Worktree nennt Pfad vor `resume`
- [ ] Ohne Worktree kein `EnterWorktree`

## Scope
- `core/hooks/workflow.py`: `handoff_same_prompt` (neues optionales Argument `worktree`),
  `handoff_clear_prompt`, neuer Helfer `_clear_worktree_path`. Doku: `docs/befehle/80-workflow.md`
  falls der Auftragstext dort beschrieben ist.

## Definition of Done
- [ ] Tests grün, Auslieferung veröffentlicht; echter Beleg (Sitzung nach automatischem Leeren
  arbeitet in der Arbeitskopie) nachgelagert im Issue.

## Test Plan
- `tests/test_fix_1586_fortsetzung_arbeitskopie.py` (rot vor, grün nach der Änderung) plus
  `tests/test_herdr_kontext_1178.py`, `tests/test_feat_739_uebergabe_datei.py`,
  `tests/test_fix_706_vorgaengerin.py`, `tests/test_feat_696_handoff_same.py`.
