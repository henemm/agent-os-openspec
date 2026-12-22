---
spec_file: docs/specs/fast/herdr-alte-zweige-1386.md
spec_sha256: f7c86a8289b2ba54e259877451cf53182e7f9398b5373ca17a208682ff096217
spec_frozen_sha256: 7457def9ab82db6296938cd8f43efbc56c35d2e2d1b19adb7da04f08e398b144
---

# PO-Briefing: herdr-alte-zweige-1386

- **Spec:** docs/specs/fast/herdr-alte-zweige-1386.md
- **Issue:** #1386
- **Erstellt:** 2026-12-22

## Was gebaut wird

Der Code für das abgeschaltete frühere herdr wird entfernt; die neue Herdr-App arbeitet unverändert weiter.

## Definition of Done

Alle sechs Kriterien erfüllt, die herdr-berührenden Tests (Ausgangsstand 3504 grün) laufen weiter grün, und die alten Namen existieren nicht mehr.

## Wie geprüft wird

Umgestellte Bestandstests und ein neuer Test belegen App-Verhalten und fehlende Altnamen; sichtbares Verhalten wird nicht eigens geprüft, da nichts Sichtbares ändert.

## Kritische Anmerkungen

- Bewusst stehen bleibt Altcode, den der Dirigent noch braucht, bis #1155; das Ticket verlangt vollständigen Rückbau nicht ausdrücklich.
- Nur Namensfehlen hat einen eigenen neuen Test; Verhalten ohne App (kein Absturz, stilles Nichtstun) hängt an umgestellten Bestandstests.

## Freigabe-Frage

Keine – Ampel gruen.

## Ampel

Ampel: gruen
