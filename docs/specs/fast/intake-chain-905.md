# Mini-Spec: Kette nach /00-intake setzt sich fort (#905)

## Acceptance Criteria
- **AC-1:** Given Auto-Modus und ein frisch gestarteter Workflow / When `core/commands/00-intake.md` gelesen wird / Then enthält die Datei ein Phasenende mit `workflow.py chain` und dem Folgeskill je Track (Fast Track `30-write-spec`, voller Prozess `10-context`).
- **AC-2:** Given der Aufruf `model-switch --start` meldet nicht `STARTED=yes` / When 00-intake endet / Then ruft Claude bei `CHAIN=call` den Folgeskill sofort selbst auf, und die ⏳-Zeile erscheint nur bei `handoff`.
- **AC-3:** Given alle Phasenbefehle mit Auto-Folgeschritt (00, 10, 20, 30, 40, 50) / When der neue Test läuft / Then verlangt er in jedem einen `workflow.py chain <skill>`-Aufruf, und der Test ist rot, sobald einer fehlt.
- **AC-4:** Given `skills/00-intake/SKILL.md` ist generiert / When `sync_skills.py` läuft / Then enthält sie dieselbe chain-Zeile wie die Quelle.

## Was darf sich nicht ändern
- Direkt-Weg endet weiter ohne Folgeskill; `model-switch --start` mit `STARTED=yes` endet weiter mit `FOOTER=`.

## Manuelle Test-Schritte
1. Keine; vollständig automatisiert.

## Inline-Test (wird während Implementierung geschrieben)
- [ ] tests/test_chain_phasenbefehle_905.py
