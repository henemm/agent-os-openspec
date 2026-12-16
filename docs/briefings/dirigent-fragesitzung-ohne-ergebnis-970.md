---
spec_file: docs/specs/fast/fix-970-fragesitzung-ohne-ergebnis.md
spec_sha256: 7d946a479db3337ae5db5dc3678adc5ce64368883f5f8e8c083f52835e10c5f0
spec_frozen_sha256: d80f16a3ef42e03a2a4ce66fa5f3cb85aa1bd8f29fce47d08b58755d5aa962f0
---

# PO-Briefing: dirigent-fragesitzung-ohne-ergebnis-970

- **Spec:** docs/specs/fast/fix-970-fragesitzung-ohne-ergebnis.md
- **Issue:** #970
- **Erstellt:** 2026-12-16

## Was gebaut wird

„Wartet auf dich“ erscheint nur, wenn du gefragt bist; ergebnislose Fragesitzungen werden begrenzt neu versucht.

## Definition of Done

Tests bestehen, die Änderung ist ausgeliefert, und das Protokoll zeigt, dass Fall #948 über eine neue Fragesitzung weiterlief.

## Wie geprüft wird

Tests mit nachgestellten Sitzungen prüfen Warteliste, Offenhalten, Anläufe und deine Antwort, nicht das Verhalten echter Sitzungen.

## Kritische Anmerkungen

- Ruhende Sitzungen mit Frage ohne „❗ Du:“-Kennzeichen gelten als ergebnislos und werden ersetzt.
- Nach drei Fehlversuchen schreibst du im Issue „nochmal“ als Kommentarbeginn oder schließt es.
- Der Rückweg in die Arbeit wird für Epics nicht eigens geprüft.

## Freigabe-Frage

Keine – Ampel gruen.

## Ampel

Ampel: gruen
