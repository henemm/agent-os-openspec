---
spec_file: docs/specs/fast/sitzungs-epic-kein-epic-1003.md
spec_sha256: 69971ec1d367235620ad5f821e7244a7767fe85eb584746428a3a43d1d03091c
spec_frozen_sha256: 5854f62647da62e21700763562125a8a04372d54afb140e2d9390008cd98ea77
---

# PO-Briefing: fix-1003-sitzungs-epic-kein-epic

- **Spec:** docs/specs/fast/sitzungs-epic-kein-epic-1003.md
- **Issue:** #1003
- **Erstellt:** 2026-12-16

## Was gebaut wird

Nach Abschluss einer Aufgabe wird ein einzelnes Teil nicht mehr fälschlich als leere Sammelaufgabe gemeldet.

## Definition of Done

Im nachgestellten Fall erscheint das übergeordnete Sammelthema oder kein Sammelaufgaben-Hinweis, niemals das Teil selbst.

## Wie geprüft wird

Automatische Tests mit nachgebildeten GitHub-Antworten decken alle fünf Kriterien ab, nicht jedoch das Verhalten mit echten Daten.

## Kritische Anmerkungen

- Scheitert das Abrufen der Aufgabendaten, kann die falsche Meldung aus dem Ticket weiterhin erscheinen.
- Ohne Kennzeichnung, Unteraufgaben oder offene Teile entfällt bei Sammelaufgaben künftig die Abschluss-Erinnerung.
- Ohne übergeordnetes Thema kommt womöglich ein anderer Vorschlag, statt wie im Ticket genannt keiner.

## Freigabe-Frage

Keine – Ampel gruen.

## Ampel

Ampel: gruen
