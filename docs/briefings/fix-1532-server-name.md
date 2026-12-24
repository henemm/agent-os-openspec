---
spec_file: docs/specs/fast/issue-1532-server-ein-name.md
spec_sha256: 9884cee38f4b2ac634d8473f618e0f046e20b5b92474680457c434a4048672be
spec_frozen_sha256: eb0d077d7eea4f1113074c848c1d2edbd614c5054f0ebae93526b5d2310bdbbf
---

# PO-Briefing: fix-1532-server-name

- **Spec:** docs/specs/fast/issue-1532-server-ein-name.md
- **Issue:** #1532
- **Erstellt:** 2026-12-24

## Was gebaut wird

Der Hetzner-Server heißt im Cockpit überall „rennwienix“ und steht nicht mehr doppelt da.

## Sichtbare Änderung

- **Heute:** Derselbe Rechner heißt teils „Server“, teils „rennwienix“; von einem Mac aus steht er doppelt in der Auslastung.
- **Danach:** Überall steht „rennwienix“, auch bei Sitzungen, Tickets und wartenden Leitständen. Reihenfolge: iMac, MacBook Pro, rennwienix. „debian-ha“ bleibt.
- **Was wegfällt oder schlechter wird:** Der Name „Server“ als Rechnername und der doppelte Eintrag samt seiner Auslastungsanzeige verschwinden.

## Definition of Done

Ein Bild der Cockpit-Ansicht am MacBook Pro zeigt „rennwienix“ je Liste einmal und nirgends „Server“ als Rechnernamen.

## Wie geprüft wird

Automatische Tests prüfen Namen, Doppeleinträge und Reihenfolge; die echte Cockpit-Ansicht belegt nur ein Bild.

## Kritische Anmerkungen

- Das Bild entsteht erst nach der Auslieferung; bei Freigabe ist die echte Ansicht noch ungeprüft.
- Meldungen außerhalb des Cockpits nennen den Rechner weiterhin „Server“.

## Freigabe-Frage

Keine – Ampel gruen.

## Ampel

Ampel: gruen
