---
spec_file: docs/specs/fast/intake-chain-905.md
spec_sha256: abc025c7076ce7c65da04cdfd00c3e3a3e7d729e529c6eb85982c417021d46e0
spec_frozen_sha256: 474757b0233f8a9a8732a1053f1d49f21dc1f7f6c01e031227449fc88ea50a2c
---

# PO-Briefing: intake-chain-905

- **Spec:** docs/specs/fast/intake-chain-905.md
- **Issue:** #905
- **Erstellt:** 2026-12-14

## Was gebaut wird

Nach dem Start-Schritt läuft die Automatik im Auto-Modus selbstständig zum nächsten Schritt weiter, statt stehenzubleiben.

## Definition of Done

Im Auto-Modus folgt auf den Start-Schritt automatisch der richtige nächste Schritt je Track, und ein Test schlägt fehl, falls ein Phasenbefehl das nicht tut.

## Wie geprüft wird

Ein automatischer Test prüft alle sechs Phasenbefehle auf den Weiterlauf-Aufruf; das tatsächliche Verhalten in einem echten Lauf wird nicht geprüft.

## Kritische Anmerkungen

- Nur eine Testdatei genannt; ob die Wartezeile-Regel (AC-2) und die erzeugte Skill-Kopie (AC-4) dort geprüft werden, ist unklar.
- Manuelle Abnahme entfällt komplett; ein echter Auto-Lauf nach dem Start wird nicht getestet.

## Freigabe-Frage

Keine – Ampel gruen.

## Ampel

Ampel: gruen
