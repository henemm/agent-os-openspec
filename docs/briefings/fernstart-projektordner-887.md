---
spec_file: docs/specs/fast/fernstart-projektordner-887.md
spec_sha256: 2e8f055fb8b8c9704274a5785e03d7f206493fe65428ab837c9aa3747486b0b7
spec_frozen_sha256: 5dfa572927c4a226cd8c8d72bcab330f729616396649d26ba73ef0bfd875e418
---

# PO-Briefing: fernstart-projektordner-887

- **Spec:** docs/specs/fast/fernstart-projektordner-887.md
- **Issue:** #887
- **Erstellt:** 2026-12-13

## Was gebaut wird

Ein Fernstart auf dem Mac öffnet die Sitzung im richtigen Projektordner statt im Home-Verzeichnis, und falsche Ordner brechen den Start ab.

## Definition of Done

Ein Fernstart landet im Projektordner des Macs; bei falschem Ordner oder Prüffehler wird nichts gestartet, der Arbeitsbereich geschlossen und Fehlschlag gemeldet.

## Wie geprüft wird

Automatische Tests mit simuliertem Mac decken alle fünf Kriterien ab; ein echter Fernstart auf einem echten Mac wird nicht getestet.

## Kritische Anmerkungen

- Meldet der Mac keinen Ordner, startet die Sitzung trotzdem ungeprüft; das Issue verlangt dazu nichts Ausdrückliches.
- Ordnerübersetzung ist fest auf Benutzer "hem" und den Entwicklerordner des Macs verdrahtet; andere Pfade werden unverändert durchgereicht.

## Freigabe-Frage

Keine – Ampel gruen.

## Ampel

Ampel: gruen
