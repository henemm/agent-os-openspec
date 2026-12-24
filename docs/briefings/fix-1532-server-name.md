---
spec_file: docs/specs/fast/issue-1532-server-ein-name.md
spec_sha256: 9cc36dd1c130af7656d460d912a38f535475f41d8a548dc713c5cb11de4a8546
spec_frozen_sha256: 880489ac0e34b5ae2fb9c40c90d383798507032bb1645d0eb0d9a7c02ec443b5
---

# PO-Briefing: fix-1532-server-name

- **Spec:** docs/specs/fast/issue-1532-server-ein-name.md
- **Issue:** #1532
- **Erstellt:** 2026-12-24

## Was gebaut wird

Der Hetzner-Server heißt im Cockpit überall „rennwienix“ und steht nur noch einmal da.

## Sichtbare Änderung

- **Heute:** Derselbe Rechner heißt teils „Server“, teils „rennwienix“; von einem Mac aus steht er doppelt in der Auslastung.
- **Danach:** Im Cockpit steht nur „rennwienix“, auch bei Sitzungen, Tickets und noch nicht laufenden Leitständen. Reihenfolge: iMac, MacBook Pro, rennwienix. „debian-ha“ behält seinen Namen.
- **Was wegfällt oder schlechter wird:** Der Rechnername „Server“ und der zweite, doppelte Auslastungseintrag verschwinden.

## Definition of Done

Ein Bild des Cockpits am MacBook Pro zeigt „rennwienix“ je Liste einmal und nirgends „Server“ als Rechnernamen.

## Wie geprüft wird

Automatische Tests prüfen Namen, Doppeleinträge und Reihenfolge; die echte Cockpit-Ansicht belegt erst das Bild.

## Kritische Anmerkungen

- Meldungen außerhalb des Cockpits nennen den Rechner weiterhin „Server“, trotz deines „überall“.
- Das Bild entsteht erst nach der Auslieferung; vorher ist die echte Ansicht ungeprüft.

## Freigabe-Frage

Keine – Ampel gruen.

## Ampel

Ampel: gruen
