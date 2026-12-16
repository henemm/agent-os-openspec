---
spec_file: docs/specs/fast/dirigent-seitenleiste-962.md
spec_sha256: fcff85fbf0eac0c78fdc1859a8e9e4e01e98f75376c75ab40ad218a39f8fa413
spec_frozen_sha256: 5ebecf1e4698a306399a674493e7776a9e60263edcbe0ddaf56df6db710ca18d
---

# PO-Briefing: dirigent-seitenleiste-962

- **Spec:** docs/specs/fast/dirigent-seitenleiste-962.md
- **Issue:** #962
- **Erstellt:** 2026-12-16

## Was gebaut wird

Die Seitenleiste zeigt oben, was dich braucht, mit Wartedauer, Titeln, freien Plätzen, Lebenszeichen und eingeklappten Fertigen.

## Definition of Done

Die echte Leiste auf dem Server zeigt alle Neuerungen laut Entwurf A, die Tests sind grün, und die Issues 670 und 714 sind geschlossen.

## Wie geprüft wird

Automatische Tests mit gestellten Antworten belegen Punkte eins bis acht; der Server-Lauf mit echtem Epic wird nur manuell im Issue belegt.

## Kritische Anmerkungen

- Die Wartedauer beginnt beim ersten Sehen der Leiste, nicht beim tatsächlichen Wartebeginn; neue Merkdatei entsteht dafür.
- Plätze je Rechner stammen aus einer Ersatzliste, solange die Rechnerdatei fehlt; deren Pflege gehört zu Issue 963.

## Freigabe-Frage

Keine – Ampel gruen.

## Ampel

Ampel: gruen
