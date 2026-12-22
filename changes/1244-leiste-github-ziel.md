bump: patch

### Fixed — Leiste „Projekte“ ordnet Sitzungen außerhalb bekannter Ordner über ihr GitHub-Ziel zu (#1244)

- `openspec-projekte`: Sitzungen, die weder Label noch `rechner.json` noch ein Ordner unter dem Benutzerverzeichnis einem Projekt zuweist (z. B. `/opt/homeassistant`), stehen unter dem Repo aus `<Arbeitskopie>/.git/config` statt unter „Ohne Projekt“; ohne Ziel bleibt es dabei. Test: `tests/test_issue_1244_leiste_repo.py`.
