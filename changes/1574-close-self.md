bump: minor
### Fixed — Sitzungen schließen sich auch auf dem Server selbst (#1574)
- Neuer Befehl `workflow.py close-self`: ohne App-Fenster `hc kill` auf das eigene Terminal, mit Fenster `space.close --id` nur bei alleiniger Sitzung im Bereich (Untersitzungen und Nachfolgerin bleiben, #1312).
- Start-Hinweis, Leitstand-Rolle und Übergabe-Text nennen `close-self`.
