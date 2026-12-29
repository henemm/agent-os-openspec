bump: minor

### Removed — Eigenständige Ablauf-Gates entfernt, Teil 1 von #1712

- Entfernt: `edit_gate`, `tdd_enforcement`, `post_implementation_gate` (Edit/Write), `footer_gate` (Stop), `skill_gate` (Skill) und `agent_spawn_gate` (Agent|Task), samt Registrierung in `hooks/hooks.json` und den Cloud-Hooks. Schutzprüfungen (Secrets, CLAUDE.md, Worktree-Pflicht, Hauptordner) bleiben unverändert (Epic #1709).
- Migrationsweg: `setup.py <Projekt> --update` entfernt im Copy-Modus die Registrierung der entfernten Gates (`RETIRED_HOOKS`); eigene Hooks bleiben. Plugin-Modus ist mit dem Update automatisch konsistent; Cloud-Konsumenten bleiben auf ihren Release-Tag gepinnt, bis sie aktualisieren. Rücknahme: vorherige Plugin-Version installieren.
- `docs/bedienung.md`, `docs/architektur.md` und README angepasst; Tests der entfernten Gates gelöscht.
