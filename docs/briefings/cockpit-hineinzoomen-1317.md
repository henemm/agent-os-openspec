---
spec_file: docs/specs/fast/cockpit-hineinzoomen-1317.md
spec_sha256: 3a2a2963cc863841287446d8163874680146cdcb287d1a40454c5da0d8830372
spec_frozen_sha256: 01e834d6176d343de8bfc99407a4b7002e03f2f5bc11a64bd434deac1f045c01
---

# PO-Briefing: cockpit-hineinzoomen-1317

- **Spec:** docs/specs/fast/cockpit-hineinzoomen-1317.md
- **Issue:** #1317
- **Erstellt:** 2026-12-20

## Was gebaut wird

Im Cockpit zoomt man per Klick in ein Projekt und dann in ein Epic und sieht je Issue den Stand.

## Definition of Done

Klick auf Projekt und Epic zeigt Epics und Issues mit Stand in Klartext, Zurück und Esc funktionieren, hell und dunkel am Bildschirm gezeigt.

## Wie geprüft wird

Automatische Tests mit erfundenen Daten prüfen Zahlen, Stand-Texte und Quelltexte; das echte Aussehen prüft nur die Bildschirmabnahme auf dem iMac.

## Kritische Anmerkungen

- Ohne laufende Sitzung zeigt das Cockpit keine Phase, nur „offen“ oder „fertig“; echter Workflow-Status fehlt dort.
- Umschaltbare, gefilterte rechte Leiste fehlt bewusst und kommt in #1331.

## Freigabe-Frage

Keine – Ampel gruen.

## Ampel

Ampel: gruen
