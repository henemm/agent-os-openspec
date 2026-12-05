---
spec_file: docs/specs/fix-728-handoff-plugin.md
spec_sha256: 3ff61daf0a627abdd4128a5402b46ea110f76efe99131477c7e59b62d5dd878d
spec_frozen_sha256: dafeec070a48e0aa515937ce9584bddae94a59d7de60ffef3eb5ee40691df96d
---

# PO-Briefing: fix-728-handoff-plugin

- **Spec:** docs/specs/fix-728-handoff-plugin.md
- **Issue:** #728
- **Erstellt:** 2026-12-05

## Was gebaut wird

Neue Übergabe-Sitzungen starten mit aktivem Framework, sodass Plan-Pane und Aufräumen der Vorgängerin wieder erscheinen.

## Definition of Done

Nach einer Übergabe in einem frischen Worktree öffnet sich im neuen Tab der Plan-Pane und die Vorgängerin wird aufgeräumt.

## Wie geprüft wird

Automatische Tests belegen das Freischalten; Plan-Pane und Aufräumen belegt nur ein einmaliger Echtlauf auf dem iMac, kein automatischer Test.

## Kritische Anmerkungen

- Meditationstimer, einer der zwei gemeldeten Fälle, bleibt ausgeklammert (Plugin dort nicht installiert); Einrichtung läuft separat.
- Issue-Text war nicht lesbar; Abgleich nur gegen Kontextdokument und Auftragsbeschreibung.

## Freigabe-Frage

Darf das Issue schließen, obwohl Meditationstimer erst nach separater Einrichtung profitiert?

## Ampel

Ampel: rot
