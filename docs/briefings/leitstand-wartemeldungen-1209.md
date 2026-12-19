---
spec_file: docs/specs/fast/leitstand-wartemeldungen-1209.md
spec_sha256: f0b9cddc97128a9825091e39c8a96cd6be2de9d89aea6fa996378acd60b86ea4
spec_frozen_sha256: 374ee9e65d9b6b2f6cac5a6781c15c8b8b8337f36ab3c3117a8ec1687a8643e7
---

# PO-Briefing: leitstand-wartemeldungen-1209

- **Spec:** docs/specs/fast/leitstand-wartemeldungen-1209.md
- **Issue:** #1209
- **Erstellt:** 2026-12-19

## Was gebaut wird

Der Leitstand erfährt selbst, wenn Sitzungen seines Projekts warten oder enden, auch fremd gestartete und auf dem anderen Rechner.

## Definition of Done

Tests laufen grün, die Funktion ist auf allen drei Rechnern eingeschaltet, und eine Messreihe im Issue zeigt jede Wartestelle beim Leitstand.

## Wie geprüft wird

Automatische Tests mit Attrappen prüfen Meldelogik und Fehlalarm; ob es zwischen echten Rechnern klappt, zeigt nur die manuelle Messreihe.

## Kritische Anmerkungen

- Abweichung: Der Leitstand holt Meldungen ab statt hc send, ohne Dirigent; entspricht dem ergänzenden Auftrag des Leitstands.
- Zusatz: Fehlalarm „Du: nichts“ wird mitbehoben, außerdem Meldung beendeter Sitzungen und Rechnerliste; beides nicht im Issue.
- Die Messreihe ist nicht automatisiert; ohne sie bleibt der Weg iMac nach MacBook Pro unbelegt.

## Freigabe-Frage

Keine – Ampel gruen.

## Ampel

Ampel: gruen
