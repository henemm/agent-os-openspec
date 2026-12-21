---
spec_file: docs/specs/fast/fix-1358-titelrahmen.md
spec_sha256: 2510bcad0870b69fe63017e967aabc12f02336ee0032e5648b27cba83eb6c52f
spec_frozen_sha256: ace7042f0282b69b00477cb393213f79af51faa19dfcb3f68d67028c94782a82
---

# PO-Briefing: fix-1358-titelrahmen

- **Spec:** docs/specs/fast/fix-1358-titelrahmen.md
- **Issue:** #1358
- **Erstellt:** 2026-12-21

## Was gebaut wird

Ruhende Sitzungen mit langem Titel erhalten neue Plugin-Versionen wieder von selbst.

## Sichtbare Änderung

- **Heute:** Ist der Sitzungstitel so lang, dass er abgeschnitten über der Eingabezeile steht, bleibt die ruhende Sitzung dauerhaft auf der alten Version.
- **Danach:** Eine solche Sitzung mit leerer Eingabezeile lädt die neue Version nach. Steht dort getippter Text, bleibt sie unberührt.
- **Was wegfällt oder schlechter wird:** Nichts.

## Definition of Done

Die bisher hängende Sitzung am iMac zeigt nach der Veröffentlichung von selbst die neue Version.

## Wie geprüft wird

Tests belegen, dass die Titellinie erkannt und getippter Text geschützt wird; das Nachladen auf echten Rechnern belegen sie nicht.

## Kritische Anmerkungen

- Ticketziel „alle Rechner binnen 15 Minuten“ wird nur an einer iMac-Sitzung geprüft, ohne Zeitvorgabe.
- Eine zweite Stelle, die den Bildschirm liest, wird nicht repariert; ein gleicher Fehler würde nur gemeldet.

## Freigabe-Frage

Keine – Ampel gruen.

## Ampel

Ampel: gruen
