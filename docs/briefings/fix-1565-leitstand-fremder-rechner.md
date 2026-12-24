---
spec_file: docs/specs/fast/fix-1565-leitstand-fremder-rechner.md
spec_sha256: 1407a2ded69fbe7a2252825fd73320b1ddef9e43d5a9089cfe51a5d57f354c3f
spec_frozen_sha256: 04637879601e6b2744086762672d471236a7acc8e84ac11af866f4e1cc99fb1b
---

# PO-Briefing: fix-1565-leitstand-fremder-rechner

- **Spec:** docs/specs/fast/fix-1565-leitstand-fremder-rechner.md
- **Issue:** #1565
- **Erstellt:** 2026-12-24

## Was gebaut wird

Das Cockpit auf dem MacBook erkennt einen auf dem Server laufenden Leitstand und schickt die Themen-Wahl dorthin.

## Sichtbare Änderung

- **Heute:** Das Cockpit meldet „läuft nicht, kein Ordner hinterlegt“, obwohl der Leitstand auf dem Server läuft. Die Wahl geht ins Leere.
- **Danach:** Der Leitstand steht als laufend da, zum Beispiel „Rückfrage“, und die Wahl kommt bei ihm an.
- **Was wegfällt oder schlechter wird:** Nichts.

## Definition of Done

Das Cockpit auf dem MacBook zeigt den Server-Leitstand als laufend, und die Themen-Wahl erreicht ihn.

## Wie geprüft wird

Ein automatischer Test mit den echten Feldern des Leitstands beweist die Erkennung; das echte Zusammenspiel auf dem MacBook bleibt manuelle Abnahme.

## Kritische Anmerkungen

- Keine — Spec deckt die Anfrage ab, jede Anforderung hat einen Test.

## Freigabe-Frage

Keine – Ampel gruen.

## Ampel

Ampel: gruen
