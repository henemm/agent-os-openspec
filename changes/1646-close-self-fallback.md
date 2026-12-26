bump: patch

### Fixed — close-self fällt auf hc kill zurück, wenn space.close scheitert (#1646)
- `workflow.py close-self` ruft bei einer Sitzung mit Label `herdr.space`, aber ohne echten App-Bereich (etwa `hc run --keep` ohne Fenster), nach gescheitertem `space.close --id` jetzt `hc kill` auf und schreibt den Fehlschlag samt Ausgabe in `~/.claude/close-self.log`, statt ihn zu verschlucken.
