---
spec_file: docs/specs/feat-926-no-build-ausgang.md
spec_sha256: f8a4a180281f7a89213845629d8089e245c252bab5a2ac3f7bcf891138bc5394
spec_frozen_sha256: 06dd35e51c236dd5bb639fc9a49198bffed568e91fed85b0a6479ba2e6689696
---

# PO-Briefing: no-build-ausgang-926

- **Spec:** docs/specs/feat-926-no-build-ausgang.md
- **Issue:** #926
- **Erstellt:** 2026-12-15

## Was gebaut wird

Der PO kann „keine Auslieferung" auch nach Umsetzungsbeginn entscheiden und den Workflow sauber beenden, mit passendem Hinweis in der Fußzeile.

## Definition of Done

In Umsetzung, Gegenprüfung und Validierung lässt sich ein Workflow als „nichts bauen" markieren und mit sichtbarem Grund archivieren; die Fußzeile nennt den Weg.

## Wie geprüft wird

Automatische Tests prüfen alle Phasen, Sperre nach Abschluss, Fußzeile, Archivierung und Doku; ein echter Auto-Modus-Lauf wird nicht nachgewiesen.

## Kritische Anmerkungen

- Bereits erzeugter Code im Arbeitsverzeichnis oder Pull Request wird nicht automatisch verworfen; das bleibt manuell (dokumentierte Einschränkung).
- Auto-Modus-Aufruf von /99-reset wird nur über die Hook-Freigabe getestet, nicht in einem realen Lauf.

## Freigabe-Frage

Keine – Ampel gruen.

## Ampel

Ampel: gruen
