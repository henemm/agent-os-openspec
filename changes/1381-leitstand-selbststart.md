bump: minor

### Added — Leitstand startet selbst, wenn eine Sitzung wartet (#1381)

- Neues Modul `core/hooks/leitstand_start.py sicherstellen`: läuft auf keinem Rechner (eigener und `~/.openspec/leitstand.json`) ein Leitstand des Projekts, startet es genau einen ohne Fenster (`hc run --bg --no-parent --keep` mit `openspec.rolle=leitstand` und `openspec.projekt=<repo>`) auf dem Rechner aus `sitzung-starten.sh --ort`. Claim je Projekt auf dem Zielrechner (120 s), Entprellung 60 s, kein Start bei nicht erreichbarem Rechner oder fehlender Agent-JSON.
- Der Stop-Hook `herdr_needs_you.py` ruft es losgelöst auf, wenn eine Sitzung wartet und selbst kein Leitstand ist; abschaltbar mit `OPENSPEC_LEITSTAND_SELBSTSTART=0`.
- Jede Entscheidung steht als Zeile in `~/.claude/openspec-leitstand/selbststart.log`; Anleitung und Leitstand-Rolle nennen den Selbststart.
