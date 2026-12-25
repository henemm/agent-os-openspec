---
spec_file: docs/specs/fast/auto-modus-rueckfrage-wartet-1633.md
spec_sha256: 4310d80b4b3c6546017b6f90cddd36538629ef801a8d230ce14d6bcfb1cebf50
spec_frozen_sha256: 3f91d4c1b8c938f80d9c48bce3b3d9fff7c6ce3509f6039f2a2662fed3b1723f
---

# PO-Briefing: auto-modus-rueckfrage-wartet

- **Spec:** docs/specs/fast/auto-modus-rueckfrage-wartet-1633.md
- **Issue:** #1633
- **Erstellt:** 2026-12-25

## Was gebaut wird

Zeigt eine Sitzung die Auto-Modus-Rückfrage „Run anyway?“, gilt sie sofort als wartend auf den PO statt als Stillstand.

## Sichtbare Änderung

- **Heute:** Bei der Rückfrage meldet der Leitstand nach 10 Minuten „steht still“ und könnte die Sitzung anschreiben.
- **Danach:** Sofort erscheint „wartet auf Erlaubnis des PO“, die Sitzung steht auf „du“ (PO am Zug). Beispiel: Aufruf angehalten, Meldung einmal, keine Stillstandsmeldung.
- **Was wegfällt oder schlechter wird:** Nichts. Bildschirme ohne Rückfrage und gesperrte Sitzungen verhalten sich unverändert.

## Definition of Done

Bei „Run anyway?“ am Bildschirm erscheint sofort einmalig „wartet auf Erlaubnis des PO“, nie eine Stillstandsmeldung, und die Sitzung antwortet nicht selbst.

## Wie geprüft wird

Automatische Tests mit nachgebautem Bildschirm prüfen Meldung, Zuständigkeit, Einmaligkeit und unverändertes Altverhalten; echtes Auto-Modus-Verhalten wird nicht live geprüft.

## Kritische Anmerkungen

- Der Nachweis, dass keine Tasten gesendet werden (Anforderung 5), steht nicht ausdrücklich im Testplan.

## Freigabe-Frage

Keine – Ampel gruen.

## Ampel

Ampel: gruen
