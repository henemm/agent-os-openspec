bump: patch

### Fixed — Warte-Hinweis nennt nur Sitzungen, die der PO im Cockpit findet (#1478)
- `leitstand_warte_hinweis.py` hält eine Leitstand-Antwort an, die eine noch wartende Sitzung ohne Ticket (Label `openspec.ticket`, sonst `#N` im Namen) als Ort für die Freigabe nennt.
- Leitstand-Anleitung: Ort nennen, den der PO ohne Raten öffnet, sonst selbst freigeben (#1368) oder im Cockpit neu starten.
