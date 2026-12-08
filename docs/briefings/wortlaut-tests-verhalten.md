---
spec_file: docs/specs/fast/wortlaut-tests-verhalten.md
spec_sha256: b8930662d45f954729bb3d6bf6c5ee31e7efe2017a713adfe0e6ff8d08e2c228
spec_frozen_sha256: be35544ce834598609e131e8c95170b207821d8b1439217106b40d27f78ba33e
---

# PO-Briefing: wortlaut-tests-verhalten

- **Spec:** docs/specs/fast/wortlaut-tests-verhalten.md
- **Issue:** #817
- **Erstellt:** 2026-12-08

## Was gebaut wird

Prüfungen, die bei Versionssprung oder neuem Änderungsprotokoll-Abschnitt grundlos brechen, prüfen künftig nur noch die eigentliche Aussage.

## Definition of Done

Bestandsliste mit Entscheidung je Fall liegt vor, ein Versionssprung bricht nur noch die zentrale Versionsprüfung, alle Prüfungen laufen grün.

## Wie geprüft wird

Proben gegen ein verändertes Änderungsprotokoll und eine erfundene Versionsnummer belegen die Robustheit; dass die Folgetickets angelegt sind, prüft kein Test.

## Kritische Anmerkungen

- Nur Versions- und Protokoll-Prüfungen: rund 118 Vorlagen-Prüfungen folgen in eigenen Tickets, gemäss deiner Regel „ein Schritt je Issue“.
- Reine Prosa-Wörter entfallen aus Prüfungen; welche Stichwörter tragend sind, entscheidet der Umsetzer, Prüfungen werden dadurch etwas gröber.

## Freigabe-Frage

Keine – Ampel gruen.

## Ampel

Ampel: gruen
