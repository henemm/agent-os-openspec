bump: patch

### Fixed — ship.py wartet nicht auf Veröffentlichung ohne release.yml (#1685)
- `ship.py --merge` wartet nur dann auf eine Veröffentlichung, wenn der Hauptstand `.github/workflows/release.yml` hat; sonst sofort `RELEASE=none`.
