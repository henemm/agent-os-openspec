---
spec_file: docs/specs/fast/fix-1214-selbst-schliessen.md
spec_sha256: ab6182dcfeee8e53690e26c85526396edb3e8471e2b8cfb22fd7cd5d22232894
spec_frozen_sha256: 0d60b4186e61fad52071a1c216cedb2f5be9745e9d987b416d8d8566eeb649f2
---

# PO-Briefing: fix-1214-selbst-schliessen

- **Spec:** docs/specs/fast/fix-1214-selbst-schliessen.md
- **Issue:** #1214
- **Erstellt:** 2026-12-18

## Was gebaut wird

Fertige Sitzungen in der neuen Herdr-App räumen sich nach „✅ Erledigt“ und geschlossenen Issues selbst weg.

## Definition of Done

Nach „✅ Erledigt“ mit geschlossenem Issue verschwindet das Terminal nach etwa 20 Sekunden aus der Liste; bei offenem Issue bleibt es stehen.

## Wie geprüft wird

Automatische Tests mit simulierten Werkzeugen decken alle sechs Kriterien ab; zusätzlich läuft eine Wegwerf-Sitzung, aber nicht die ganze echte Flotte.

## Kritische Anmerkungen

- Das Aufräumen eigener Helfer-Sitzungen und das Netz im Dirigenten sind bewusst ausgeklammert (#1221).
- Neue Abschaltmöglichkeit per Umgebungsvariable und 20-Sekunden-Verzögerung wurden nicht verlangt, sind aber harmlos.

## Freigabe-Frage

Keine – Ampel gruen.

## Ampel

Ampel: gruen
