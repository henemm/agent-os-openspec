bump: patch

### Fixed — Teilagenten starten auch unter hoher Rechnerlast (#1656)
- Die Startprüfung für Teilagenten (`agent_spawn_gate.py`) hat jetzt 30 statt 5 Sekunden Zeit. Bisher riss sie die Grenze bei stark belastetem Rechner, und der Start wurde verweigert.
