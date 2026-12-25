bump: minor

### Removed — Alter Dirigenten-Dienst entfernt (#1617)

- Der seit 18.12. angehaltene Dirigenten-Dienst ist gelöscht: 17 Module unter `core/hooks/` (`dirigent.py` und `dirigent_*` außer Auslastung, Messung, Rechner) samt Tests, der Hook `dirigent_sitzung` in `hooks/hooks.json` und der Projekt-Hook-Konfiguration, `hook_utils.dirigent_uebernehmen` und `_normalize_dirigent` sowie der Taktgeber `scripts/dirigent-takt.sh` (Schritt 4 von 6 aus #1161, Epic #1156).
- Der Befehl `/dirigent` ist entfernt (`core/commands/dirigent.md`, `skills/dirigent`); `setup.py --refresh-aliases` räumt seine Alias-Kopien in den Projekten ab.
- `docs/dirigent.md` beschreibt nur noch, was bleibt: Rechnerdatei, Auslastung im Cockpit, Wartestellen und Label-Vertrag des Leitstands. `docs/bedienung.md`, `docs/architektur.md`, `docs/WORKFLOW_GUIDE.md` und `README.md` nennen den Dienst und den Befehl nicht mehr.
- Auslastung (`dirigent_auslastung.py`), Messung, Rechnerliste und die Leitstand-Wartestellen laufen unverändert weiter; die Daten in `~/.openspec/dirigent/` bleiben liegen.
