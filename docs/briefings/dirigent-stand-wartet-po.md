---
spec_file: docs/specs/fast/dirigent-stand-wartet-po-958.md
spec_sha256: 9ddd6424ff7b53996ee7929143778e17c3f048a0566e38ef3823319d234d82e4
spec_frozen_sha256: 850359af343d85b7824717f62f14783c6b585d23f099a45bcdfe9fbea482fa16
---

# PO-Briefing: dirigent-stand-wartet-po

- **Spec:** docs/specs/fast/dirigent-stand-wartet-po-958.md
- **Issue:** #958
- **Erstellt:** 2026-12-16

## Was gebaut wird

Wartet ein Teil eines Epics auf den PO, zeigt die Lage das Ausrufezeichen beim Epic statt unter „ohne Vorhaben".

## Definition of Done

Ein Epic, dessen Teil oder das selbst auf den PO wartet, zeigt in der Lage das Ausrufezeichen, und die Warteliste ist nie kurz leer.

## Wie geprüft wird

Automatische Tests prüfen Epic-Zuordnung, fremde Issues, einmaliges Schreiben der Warteliste und Fehlerfälle; echte Lage-Anzeige nur per manuellem Lauf.

## Kritische Anmerkungen

- Die Tests nennen nicht jeden Wartefall einzeln (wartende Abnahme-, Epic- und Abschluss-Sitzungen); Abdeckung hängt von der Umsetzung ab.

## Freigabe-Frage

Keine – Ampel gruen.

## Ampel

Ampel: gruen
