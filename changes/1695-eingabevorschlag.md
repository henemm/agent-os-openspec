bump: patch

### Fixed — Leitstand hält Eingabevorschlag nicht mehr für eine PO-Antwort (#1695)

- `core/agents/leitstand.md`: Text in der Eingabezeile einer Sitzung (`hc read`) ist nie eine Antwort des PO, sondern
  meist der graue Eingabevorschlag von Claude Code; er wird weder abgeschickt noch gemeldet.
