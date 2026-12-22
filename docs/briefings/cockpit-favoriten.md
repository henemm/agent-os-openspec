---
spec_file: docs/specs/fast/cockpit-favoriten-1373.md
spec_sha256: 8664a5f6ff68ced1bfe73d01e9100fbb783c13ac29483cc75d6cc98a9cf89cef
spec_frozen_sha256: 27ca8c569e34b1608171524a88d6fc1cb9114ec561f1b988906fef45ab15878b
---

# PO-Briefing: cockpit-favoriten

- **Spec:** docs/specs/fast/cockpit-favoriten-1373.md
- **Issue:** #1373
- **Erstellt:** 2026-12-21

## Was gebaut wird

Projekte lassen sich per Stern als Favorit merken; die übrigen stehen hinter „N weitere Projekte“, archivierte Repos verschwinden.

## Sichtbare Änderung

- **Heute:** Die Übersicht zeigt alle Projekte als volle Blöcke, auch ruhende, und wird lang.
- **Danach:** Mit Favoriten stehen nur diese als Blöcke da, darunter „3 weitere Projekte · 1 Frage wartet · 2 Sitzungen arbeiten“. Klick darauf zeigt die übrigen als Einzeilen mit ☆, Name und „ruhend · 2 offene Epics“. Der Stern sitzt rechts im Projektkopf.
- **Was wegfällt oder schlechter wird:** Mit Favoriten sind übrige Projekte erst nach Klick sichtbar und haben keine Zifferntaste. Archivierte Repos fehlen überall. Ohne Favoriten ändert sich nichts.

## Definition of Done

Mit gesetzten Sternen zeigt das Cockpit nur Favoriten plus Zeile „N weitere Projekte“, die Wahl überlebt den Neustart, archivierte Repos fehlen.

## Wie geprüft wird

Automatische Tests mit erfundenen Daten decken alle Kriterien außer dem Fensterbild; dieses folgt später am iMac und fehlt bis dahin.

## Kritische Anmerkungen

- Das Auf- oder Zuklappen von „weitere Projekte“ wird nicht gemerkt, nur die Favoriten; nach Neustart ist es zu.

## Freigabe-Frage

Keine – Ampel gruen.

## Ampel

Ampel: gruen
