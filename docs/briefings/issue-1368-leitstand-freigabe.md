---
spec_file: docs/specs/fast/issue-1368-leitstand-freigabe.md
spec_sha256: b401d1cefc9d02efdf60e0b2f78ce1fdf196f8568178ddfe946d39a70deb7d94
spec_frozen_sha256: b882003e1bc18fe4b88a641bda37d1443f7da5c0bc2732dda462245e1d8fa2e9
---

# PO-Briefing: issue-1368-leitstand-freigabe

- **Spec:** docs/specs/fast/issue-1368-leitstand-freigabe.md
- **Issue:** #1368
- **Erstellt:** 2026-12-21

## Was gebaut wird

Dein Leitstand kann wartende Specs selbst freigeben, sodass du nicht mehr „approved“ tippen musst.

## Sichtbare Änderung

- **Heute:** Eine wartende Spec fragt dich. Schickt der Leitstand „approved“, passiert nichts.
- **Danach:** Die Spec geht an den Leitstand des Projekts. Er prüft sie und gibt sie frei; das Protokoll nennt ihn. Ist keiner erreichbar, wirst du wie bisher gefragt.
- **Was wegfällt oder schlechter wird:** Bei erreichbarem Leitstand entfällt die Aufforderung an dich in Fußzeile, „Needs you“ und Cockpit. Du siehst nicht mehr jede Spec vor ihrer Freigabe.

## Definition of Done

Im echten Durchlauf gibt ein Test-Leitstand die Spec einer zweiten Sitzung frei, und alle vier Rechner haben die neue Version eingeschaltet.

## Wie geprüft wird

Automatische Tests prüfen Freigaben und Ablehnungen; der echte Durchlauf mit zwei Sitzungen verlangt keinen Weg zwischen zwei Rechnern.

## Kritische Anmerkungen

- Kein Fälschungsschutz: Jede Sitzung kann sich selbst als Leitstand ausgeben. Geschützt wird nur vor Versehen.
- Von Rechnern ohne Maschinenliste, etwa iMac zum MacBook Pro, muss der Leitstand die Freigabe dort selbst schreiben.
- Der Leitstand darf selbst freigeben; dich sollen nur noch offene Produktfragen erreichen.

## Freigabe-Frage

Keine – Ampel gruen.

## Ampel

Ampel: gruen
