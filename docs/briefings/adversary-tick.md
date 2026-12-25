---
spec_file: docs/specs/fast/adversary-tick-1631.md
spec_sha256: 065f23539010c7f0d1086cd6e346199633243809c87a779179c2581e412e0288
spec_frozen_sha256: 8c0504e8f9c4698c88664917923268d512d5c383d9caa42a83f4dbe57ad2940f
---

# PO-Briefing: adversary-tick

- **Spec:** docs/specs/fast/adversary-tick-1631.md
- **Issue:** #1631
- **Erstellt:** 2026-12-25

## Was gebaut wird

Der Prüfer-Agent hakt Punkte der Prüfliste über einen eigenen Befehl ab, der einen Beleg aus dem Dialog verlangt und mitschreibt.

## Definition of Done

Der Befehl hakt nur Punkte mit wörtlichem Dialog-Beleg ab, schreibt den Beleg dazu, und die bestehende Prüfung erkennt die Liste als erfüllt.

## Wie geprüft wird

Automatische Tests prüfen Abhaken, Ablehnungen und die Texte der Befehlsdateien; ob der Auto-Modus den neuen Befehl tatsächlich durchlässt, bleibt ungetestet.

## Kritische Anmerkungen

- Ob die Auto-Modus-Sperre den neuen Befehl wirklich nicht mehr trifft, zeigt sich erst im echten Einsatz.
- Der Beleg wird nur auf wörtliches Vorkommen im Dialog geprüft, nicht auf inhaltliche Passung zum Punkt.

## Freigabe-Frage

Keine – Ampel gruen.

## Ampel

Ampel: gruen
