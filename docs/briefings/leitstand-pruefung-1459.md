---
spec_file: docs/specs/fast/leitstand-pruefung-1459.md
spec_sha256: 8f363ba4d6815681ab3642a47eb820343812342ab238f7d3b0aea0f100957266
spec_frozen_sha256: 902e510cd023b2fbb461f2100f619e7712b9e453b0e97c17fe035491d186f9f3
---

# PO-Briefing: leitstand-pruefung-1459

- **Spec:** docs/specs/fast/leitstand-pruefung-1459.md
- **Issue:** #1459
- **Erstellt:** 2026-12-22

## Was gebaut wird

Ein Leitstand kann dich nicht mehr mit „Sitzung X wartet auf dich“ belästigen, wenn die Sitzung längst weiterläuft: Eine Sperre prüft den echten Zustand und hält die veraltete Meldung an.

## Definition of Done

Die Sperre hält veraltete Warte-Hinweise an und lässt aktuelle durch; die Tests dazu laufen grün; Notizdatei liegt bei.

## Wie geprüft wird

Tests mit nachgestelltem Sitzungszustand (wartet nicht mehr, wartet noch, unlesbar, andere Rolle). Der Einsatz im Alltag prüft kein Test.

## Kritische Anmerkungen

- Nur die Sperre. Prüffrage im Auftrag, Stand-Datei (#1466) und Cockpit (#1374/#1315) sind eigene Schritte.
- Die Sperre erkennt Hinweise nach Muster (Terminal-Nummer, „wartet auf dich“); ungewöhnliche Formulierungen rutschen durch.

## Freigabe-Frage

Keine – Ampel gruen.

## Ampel

Ampel: gruen
