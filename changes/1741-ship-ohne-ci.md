bump: patch

### Fixed — ship.py führt ohne CI nicht mehr still zusammen (#1741)
- Repos ohne CI-Workflow (Zustand `none`): Merge nur, wenn der PR-Text eine Zeile `Tests lokal: <Befehl> -> <Ergebnis>` trägt; sonst Hinweis und `MERGED=no`.
- Repos mit CI bleiben unverändert.
