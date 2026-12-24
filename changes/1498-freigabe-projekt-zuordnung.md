bump: patch

### Fixed — „approved“ gilt nur dem Workflow des eigenen Projekts (#1498)

- Liegt der aktive Workflow in einem anderen Projektordner als die Sitzung, setzt `phase_listener.py` keine Freigabe, kein GREEN und keinen Override mehr; stattdessen erscheint eine Warnung mit dem Projektnamen. Der Not-Aus (Stop-Lock) wirkt weiter.
