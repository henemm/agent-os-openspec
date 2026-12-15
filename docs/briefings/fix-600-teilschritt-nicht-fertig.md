---
spec_file: docs/specs/fast/fix-600-teilschritt-nicht-fertig.md
spec_sha256: c983198388f0a6be9266aa4599bce31927320c413b9843bed2f1e7a30a8d1a6b
spec_frozen_sha256: dafa07d2af640fb54a0276c6472695de7dddd602286cb126ff4ee8009fb821f1
---

# PO-Briefing: fix-600-teilschritt-nicht-fertig

- **Spec:** docs/specs/fast/fix-600-teilschritt-nicht-fertig.md
- **Issue:** #600
- **Erstellt:** 2026-12-15

## Was gebaut wird

Die Abschlusszeile meldet bei einem offenen Epic nur den erledigten Teilschritt und "bleibt offen", statt fälschlich "ist fertig".

## Definition of Done

Nach einem Teil-Workflow eines offenen Epics nennt die Fußzeile den Teilschritt und "bleibt offen"; normale Issues und Fälle ohne Netz zeigen weiter "ist fertig".

## Wie geprüft wird

Automatische Tests mit gefälschtem GitHub-Zugriff belegen alle fünf Kriterien; ein Lauf gegen echtes GitHub oder echte Epics ist nicht vorgesehen.

## Kritische Anmerkungen

- Zusatz über das Ticket hinaus: Ein bereits ausgeliefertes, aber noch offenes Issue gilt ebenfalls als Teilschritt, auch ohne Epic.
- Kein eigener Test für "start ohne Netz verhält sich wie heute" (AC-5); nur Epic-Warnung ist geplant getestet.

## Freigabe-Frage

Keine – Ampel gruen.

## Ampel

Ampel: gruen
