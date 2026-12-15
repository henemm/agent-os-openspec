---
spec_file: docs/specs/fast/fix-600-teilschritt-nicht-fertig.md
spec_sha256: 0cbf003cc70e6b4ab7f67ed7f74f233a31daa5735639bc5ea628da25d7bd1895
spec_frozen_sha256: aae5b93e1fa25e8b74227c9be263b975d311868fc5c040c3b4c64938bd3f7ae8
---

# PO-Briefing: fix-600-teilschritt-nicht-fertig

- **Spec:** docs/specs/fast/fix-600-teilschritt-nicht-fertig.md
- **Issue:** #600
- **Erstellt:** 2026-12-15

## Was gebaut wird

Bei einem Epic mit offenen Unter-Issues meldet das System „Teilschritt fertig, Issue bleibt offen“ statt „#N ist fertig“.

## Definition of Done

Schliesst man einen Teil-Workflow eines Epics mit offenen Unter-Issues ab, zeigen Abschlussmeldung, Plan-Ende und Seitenleiste dieselbe Teilschritt-Zeile.

## Wie geprüft wird

Automatische Tests belegen jedes der fünf Kriterien; die echte Darstellung in Seitenleiste und Plan-Ende wird nicht visuell geprüft.

## Kritische Anmerkungen

- Ohne Netz erscheint weiterhin „#N ist fertig“; die Spec belässt das bewusst wie heute.
- Ein Issue, das nur offen ist, aber keine Unter-Issues hat, bleibt „fertig“.

## Freigabe-Frage

Keine – Ampel gruen.

## Ampel

Ampel: gruen
