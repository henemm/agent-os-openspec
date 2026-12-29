bump: patch

### Fixed — Selbstfortsetzung bleibt nicht mehr liegen (#1745)
- `workflow.py context` und der Stop-Hook entscheiden über dieselbe Funktion (`herdr_kontext.kontext_grund`).
- `handoff --same --start` ohne gesicherten Stand sichert ihn selbst (Ordner, Zweig, offene Änderungen) und setzt fort.
- Jede Entscheidung des Stop-Hooks schreibt eine Zeile ins `kontext.log`, auch „unter Schwelle, nichts zu tun“.
