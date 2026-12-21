bump: minor

### Added — Rechnerleiste im Cockpit ein- und ausklappbar, wild-server sichtbar (#1370)

- Die Auslastung der Rechner steht standardmäßig als eine Zeile mit farbigen Marken („iMac 2/4 frei“) in fester Reihenfolge iMac, MacBook Pro, Server, danach die übrigen; „Details“ klappt die Tabelle auf, ein Klick auf ihre Kopfzeile wieder zu. Die Wahl steht im Merker `openspec.leitstand` (`rechnerOffen`).
- Hinweise wie „5 ruhende belegen Plätze“ stehen ausgeklappt vollständig in einer zweiten Zeile; im schmalen Fenster (unter 760) heißt es „MB Pro“ und „weg“.
- `dirigent_auslastung.py` zeigt zusätzlich Rechner aus `hc machine ls`, die nicht in der Rechnerliste des Dirigenten stehen, mit den Plätzen aus ihrer eigenen `rechner.json` (höchstens 20 s je Rechner). Nur Anzeige: `dirigent_rechner.laden()` und `dirigent_messung.messen()` bleiben unverändert.
