---
spec_file: docs/specs/fast/dirigent-doppelstart-938.md
spec_sha256: 57a43d938cfdcb82b33e191f17f0825eec637068f26c2e17b01a333657f781bb
spec_frozen_sha256: 6c423b021c0f79812678cd41269738e9ec30fdbd401e14547c3e0ca707a84b1b
---

# PO-Briefing: dirigent-doppelstart

- **Spec:** docs/specs/fast/dirigent-doppelstart-938.md
- **Issue:** #938
- **Erstellt:** 2026-12-15

## Was gebaut wird

Der Dirigent startet kein Issue mehr doppelt, auch wenn die laufende Sitzung kein Token trägt.

## Definition of Done

Alle Dirigent-Tests und die Qualitätsprüfung sind grün, die Version ist veröffentlicht, und im echten Protokoll erscheint kein zweiter Start.

## Wie geprüft wird

Automatische Tests belegen Besetzt-Erkennung, Neustart-Grenze und Vorgänger-Prüfung; das Verhalten im Dauerbetrieb zeigt erst das echte Protokoll nach Auslieferung.

## Kritische Anmerkungen

- Ist der Vorgänger-Status nicht abfragbar, startet das Issue trotzdem; das ist eine Ergänzung der Spec, nicht im Ticket.

## Freigabe-Frage

Keine – Ampel gruen.

## Ampel

Ampel: gruen
