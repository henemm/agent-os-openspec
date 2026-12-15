---
spec_file: docs/specs/fast/dirigent-epic-abnahme-916.md
spec_sha256: 8f50f81c03519e6cfad5b9af80c915e2f970d8d5b66717ea3e2b6d892dc456e2
spec_frozen_sha256: 931563f9d5d19a8771930e2f528e2ea8153dad026667b6cc45b15085d7139b06
---

# PO-Briefing: dirigent-epic-abnahme-916

- **Spec:** docs/specs/fast/dirigent-epic-abnahme-916.md
- **Issue:** #916
- **Erstellt:** 2026-12-15

## Was gebaut wird

Der Dirigent prüft ein Epic als Ganzes, schließt es bei Erreichen und meldet Dauerwiederholungen ohne Wirkung als Störung.

## Definition of Done

Echtlauf auf dem Server zeigt eine Epic-Abnahmesitzung samt ausgewertetem Kommentar; das echte Protokoll ergibt aus der Ausfallserie genau eine Störung.

## Wie geprüft wird

Automatische Tests mit Attrappen decken alle 14 Kriterien ab; sie beweisen nicht, wie gut das Modell ein Epic inhaltlich beurteilt.

## Kritische Anmerkungen

- Zusatz: Nach drei Runden ohne Erfolg stoppt der Dienst und der PO entscheidet; im Ticket nicht verlangt.
- Die Schwellen (3 Starts, 10 sonstige Wiederholungen) setzt die Spec, das Ticket nennt keine.

## Freigabe-Frage

Keine – Ampel gruen.

## Ampel

Ampel: gruen
