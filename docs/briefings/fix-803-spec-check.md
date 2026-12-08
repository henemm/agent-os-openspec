---
spec_file: docs/specs/fast/fix-803-spec-check.md
spec_sha256: 9b06c5797265cb968656fea928cba0c365f172a789eb91545cbb8dd876104043
spec_frozen_sha256: a0544326c8f6df3508dae973b609b342c3daac7968faf58032fe528d2460f82f
---

# PO-Briefing: fix-803-spec-check

- **Spec:** docs/specs/fast/fix-803-spec-check.md
- **Issue:** #803
- **Erstellt:** 2026-12-08

## Was gebaut wird

Beim Schreiben einer Spec liest nur noch ein Prüf-Agent sie; die Formprüfung übernimmt ein günstiges Prüfprogramm.

## Definition of Done

Fertig, wenn die neue Version erscheint und Ausgangs- sowie spätere Nachmessung des Verbrauchs als Kommentar am Ticket stehen.

## Wie geprüft wird

Tests weisen nach, dass das Prüfprogramm vollständige, lückenhafte und fehlende Specs richtig meldet; die Ersparnis zeigt erst die spätere Nachmessung.

## Kritische Anmerkungen

- Anders als im Ticket empfohlen gelöst: Prüfprogramm statt Zusammenlegen; Lösungswahl war laut Auftrag Tech-Lead-Sache.
- Nachmessung über fünf Tickets im vollen Prozess statt Fast Track, weil nur dort gespart wird.
- Im Fast Track ändert sich nichts; dort lief schon nur ein Prüf-Agent.

## Freigabe-Frage

Keine – Ampel gruen.

## Ampel

Ampel: gruen
