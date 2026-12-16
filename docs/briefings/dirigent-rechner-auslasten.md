---
spec_file: docs/specs/fast/dirigent-rechner-auslasten.md
spec_sha256: cc6ba927dd0edfd0cbe79d5920d13cd11a5a92a0caa25a4dd5af656bb157434b
spec_frozen_sha256: c533badf1fe4bfba3e35e25b5fd72740e61ec4a2ea06543813585468ebf957cf
---

# PO-Briefing: dirigent-rechner-auslasten

- **Spec:** docs/specs/fast/dirigent-rechner-auslasten.md
- **Issue:** #963
- **Erstellt:** 2026-12-16

## Was gebaut wird

Der Dirigent belegt die freien Plätze aller erreichbaren Rechner, auch des MacBook Pro, und beendet seinen Takt ohne Fehler.

## Definition of Done

Im echten Betrieb starten gleichzeitig Aufgaben auf iMac, Server und MacBook Pro, und die Tickets #929 sowie henemm-infra#671 sind geschlossen.

## Wie geprüft wird

Automatische Tests belegen Verteilung, Sperren und Ausfälle mit Attrappen; ob das echte MacBook Pro arbeitet, zeigt nur die Abnahme im Betrieb.

## Kritische Anmerkungen

- Sperrschwellen (kritischer Speicherdruck, Last gleich Kernzahl) hat die Spec selbst gewählt; das Ticket nennt keine Werte.
- Zusätzlich eingebaut: Ordnerzuordnung je Rechner, sodass nur eingetragene Projekte auf dem MacBook Pro laufen.

## Freigabe-Frage

Keine – Ampel gruen.

## Ampel

Ampel: gruen
