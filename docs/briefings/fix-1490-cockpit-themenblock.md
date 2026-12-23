---
spec_file: docs/specs/fast/cockpit-themenblock-1490.md
spec_sha256: d9fe105c5fb48c8a49bbbcfdadad542bf61d6ef5bad4928f350f8ab30fb3d46f
spec_frozen_sha256: a4aa3240515d1d2e4cdbca168ff1c4c3272eab6c2a7788ec118c0d630aef6b1d
---

# PO-Briefing: fix-1490-cockpit-themenblock

- **Spec:** docs/specs/fast/cockpit-themenblock-1490.md
- **Issue:** #1490
- **Erstellt:** 2026-12-23

## Was gebaut wird

Das Cockpit zeigt wieder alle Projektzeilen, und „Für dich entschieden“ listet nur frische Leitstand-Entscheidungen.

## Sichtbare Änderung

- **Heute:** Der Themenblock oben belegt immer 440 Punkt, auch bei drei Zeilen. Die Projektzeilen sind nicht sichtbar. Darunter stehen auch deine eigenen Entscheidungen der letzten 7 Tage.
- **Danach:** Der Block ist so hoch wie sein Inhalt, höchstens 440 Punkt. Projektzeilen stehen darunter. Es erscheinen nur Entscheidungen des Leitstands der letzten 24 Stunden, höchstens 5.
- **Was wegfällt oder schlechter wird:** Deine eigenen Entscheidungen und alle bisherigen Themen ohne Absender-Vermerk erscheinen nie mehr unter „Für dich entschieden“, auch keine älteren Leitstand-Entscheidungen.

## Definition of Done

Auf drei Bildern der echten App (nur Entschiedenes, nur Offenes, nichts) sind Projektzeilen sichtbar, und beide Rechner sind eingerichtet.

## Wie geprüft wird

Automatische Tests belegen Aufbau, Absender-Vermerk und Filter; die Sichtbarkeit der Projektzeilen und die Einrichtung belegen nur Bilder und manuelle Abnahme.

## Kritische Anmerkungen

- Der Zeitraum 24 Stunden ist von der Spec gewählt und begründet; das Ticket verlangte nur eine begründete Festlegung.
- Das Limit „höchstens 5“ steht nicht im Ticket.

## Freigabe-Frage

Keine – Ampel gruen.

## Ampel

Ampel: gruen
