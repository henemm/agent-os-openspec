---
spec_file: docs/specs/fast/fix-1454-mehrere-projekte.md
spec_sha256: fbd1651f42ee4fc3504eb9533a7da462ad1702ca5be13876f5e37a1ff933f827
spec_frozen_sha256: 38b9e0381ccc2a5799bb04890f488e2ece68040d77246a56eb1009abc91e90ca
---

# PO-Briefing: fix-1454-mehrere-projekte

- **Spec:** docs/specs/fast/fix-1454-mehrere-projekte.md
- **Issue:** #1454
- **Erstellt:** 2026-12-22

## Was gebaut wird

Ein Leitstand darf mehrere Projekte betreuen, und seine Freigabe zählt für jedes davon.

## Definition of Done

Ein Leitstand mit zwei Projekten gibt Freigaben für beide, ein drittes wird abgelehnt; Änderung ist veröffentlicht, eingeschaltet und mit Notizdatei dokumentiert.

## Wie geprüft wird

Automatische Tests prüfen Annahme, Ablehnung, Leerzeichen, leere Listenelemente, Suche und Doku-Text; das echte Zusammenspiel mit laufenden Leitständen bleibt ungeprüft.

## Kritische Anmerkungen

- Keine — Spec deckt die Anfrage ab, jede Anforderung hat einen Test.

## Freigabe-Frage

Keine – Ampel gruen.

## Ampel

Ampel: gruen
