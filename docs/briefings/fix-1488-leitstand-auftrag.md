---
spec_file: docs/specs/fast/fix-1488-leitstand-auftrag.md
spec_sha256: 03a6eaa6f500d5e79ea8c9ccfb7fc9c6d447b1dc2a3ecc9c4942ac5afd634bdf
spec_frozen_sha256: 1637e0ee7c1faf8d866d0913d99497a8e3ab5c0ef8593425bd3cb14cc7eba497
---

# PO-Briefing: fix-1488-leitstand-auftrag

- **Spec:** docs/specs/fast/fix-1488-leitstand-auftrag.md
- **Issue:** #1488
- **Erstellt:** 2026-12-23

## Was gebaut wird

Laufende Leitstände erfahren von geänderten Regeln und sollen Spec-Freigaben selbst erteilen, statt dich zu fragen.

## Sichtbare Änderung

- **Heute:** Ein laufender Leitstand behält die Regeln von seinem Start. Einer durfte deshalb noch nicht freigeben und bat dich um dein „approved“.
- **Danach:** Haben sich die Regeln geändert, bekommt er bei der nächsten Nachricht den Hinweis, sie neu zu lesen. Beispiel: Er erfährt, dass er Specs selbst freigeben darf.
- **Was wegfällt oder schlechter wird:** Nichts. „Override“, „go“ und „Test möglich“ bleiben bei dir.

## Definition of Done

Ein Leitstand mit altem Startauftrag sendet in einem echten Lauf nach dem Hinweis selbst die Freigabe.

## Wie geprüft wird

Automatische Tests belegen, wann der Hinweis erscheint; ob ein Leitstand ihm folgt, zeigt nur der echte Lauf.

## Kritische Anmerkungen

- Unbelegt, ob bereits laufende Leitstände die Neuerung ohne Neustart erhalten; sonst wirkt sie erst danach.
- Die im Ticket vorgeschlagene Ausnahme für die Auto-Modus-Prüfung entfällt: Diese lehnte keine Freigabe ab.
- Der zweimal angehaltene Start eines Nachfolge-Leitstands bleibt ungelöst; die Spec erwähnt ihn nicht.

## Freigabe-Frage

Keine – Ampel gruen.

## Ampel

Ampel: gruen
