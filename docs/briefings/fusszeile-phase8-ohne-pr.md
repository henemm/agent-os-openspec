---
spec_file: docs/specs/fix-947-fusszeile-nacharbeit.md
spec_sha256: c7b03ef598f618af76cc6b502c0ef0ccab7fcd200be38a835edb198de947cf6e
spec_frozen_sha256: 487fdbc56c3a578a9dfdd923b38089f80924b57c9c78c74478354cfcfc5aa306
---

# PO-Briefing: fusszeile-phase8-ohne-pr

- **Spec:** docs/specs/fix-947-fusszeile-nacharbeit.md
- **Issue:** #947
- **Erstellt:** 2026-12-15

## Was gebaut wird

Ein Auftrag ohne PR gilt nur als erledigt, wenn kein ungesicherter Code existiert; alte offene Fälle räumen sich selbst auf.

## Definition of Done

Geänderter oder nicht gepushter Code hält die Fußzeile auf „Läuft noch“, saubere Fälle zeigen ✅, und die sieben Serverfälle sind aufgeräumt.

## Wie geprüft wird

Sechs automatische Tests belegen alle Kriterien; der Aufräumlauf auf dem Server selbst wird nicht automatisch getestet, sondern per Beleg.

## Kritische Anmerkungen

- Arbeit in fremdem Arbeitsordner ohne Issue-Nummer im Zweignamen bleibt unsichtbar; dort kann weiter fälschlich ✅ erscheinen (dokumentierte Grenze).
- Serverbereinigung hängt vom Plugin-Update dort ab und ist nur manuell belegbar.

## Freigabe-Frage

Keine – Ampel gruen.

## Ampel

Ampel: gruen
