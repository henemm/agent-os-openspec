---
spec_file: docs/specs/fast/dirigent-verwaiste-registrierung-1143.md
spec_sha256: 67e3c2f1c146ea0d777b91c8ba7fddf20095172f008b1f9bc16c2abfb541f89f
spec_frozen_sha256: 05b8fe123900362e687020cbc1261e9aa2bd0dcc097ba8f7d36b28598819d3b5
---

# PO-Briefing: fix-1143-verwaiste-registrierung

- **Spec:** docs/specs/fast/dirigent-verwaiste-registrierung-1143.md
- **Issue:** #1143
- **Erstellt:** 2026-12-17

## Was gebaut wird

Verwaiste Auftragsaufgaben werden nach 30 Minuten neu gestartet oder, falls unsicher, gemeldet.

## Definition of Done

Tests sind grün, die Version ist veröffentlicht, und das Dienstprotokoll zeigt eine echte Freigabe oder Meldung.

## Wie geprüft wird

Nachgestellte Fälle prüfen Freigabe, Wartefrist, Meldungen und Schutzregeln, nicht den echten Betrieb.

## Kritische Anmerkungen

- Nur eigene Aufgaben innerhalb eines Auftrags werden beobachtet; andere verwaiste Aufgaben bleiben ohne Freigabe und Meldung.
- Im Betrieb reicht laut Spec auch eine Meldung; ein echter Neustart bleibt dann unbewiesen.
- Bei unbekanntem Sitzungsrechner müssen auch mobile antworten; Altfälle wie #1072 werden womöglich nur gemeldet.

## Freigabe-Frage

Reicht es, nur Aufgaben innerhalb eines Auftrags freizugeben oder zu melden und alle anderen unverändert zu lassen?

## Ampel

Ampel: rot
