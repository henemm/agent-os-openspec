bump: patch

### Changed — Gemeinsame Vorlage für Projekt-CLAUDE.md (#1714)
- Neue Vorlage `templates/projekt-claude-md.md`: Rollen (PO bestimmt Was und Warum, Claude entscheidet Wie), Qualitätsvorgaben und Ablauf je Ticket ohne Phasen und ohne Freigabewörter; der Rollen-Block steht in jedem Projekt wortgleich.
- Die CLAUDE.md dieses Repos folgt der Vorlage: Phasen, Adversary-Limit und Workflow-Zustand sind daraus entfernt, Projektfakten (Tests, Ausliefern, Hook-Regeln, generierte Dateien) bleiben. Tests, die Phasenregeln in der CLAUDE.md festhielten, prüfen sie nur noch in den Befehlen.
