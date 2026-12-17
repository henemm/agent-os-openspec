---
spec_file: docs/specs/fast/feat-1099-leitstand-wecken.md
spec_sha256: 0710a6107a209eb052eca67940edc3e0388daabbad84e9a64b050422167e1709
spec_frozen_sha256: 29633efbfbc37f1648977ea829f0d3b532be3485c12e45ce7ca09d829a5c431c
---

# PO-Briefing: feat-1099-leitstand-wecken

- **Spec:** docs/specs/fast/feat-1099-leitstand-wecken.md
- **Issue:** #1099
- **Erstellt:** 2026-12-17

## Was gebaut wird

Die ruhende Leitstand-Sitzung bekommt eine gebündelte Nachricht, wenn eine Aufgabe auf den PO wartet, hängt oder fertig ist.

## Definition of Done

Im Betrieb meldet die ruhende Sitzung ein echtes Ereignis genau einmal, belegt durch Protokoll und Sitzung, erst danach wird geschlossen.

## Wie geprüft wird

Automatische Tests mit nachgestelltem Herdr-Programm decken alle zehn Kriterien ab; das echte Verhalten im Betrieb beweisen nur die Abnahme danach.

## Kritische Anmerkungen

- Zusätzlich zur Herdr-App wird das alte herdr weiter bedient; verlangt war nur die App.
- Die Tests sind noch nicht geschrieben (Inline-Test offen).
- Eine Nachfolgerin in neuem Terminal muss das Vorhaben neu anmelden, sonst gehen Weckrufe ins Leere.

## Freigabe-Frage

Keine – Ampel gruen.

## Ampel

Ampel: gruen
