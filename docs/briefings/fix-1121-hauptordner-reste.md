---
spec_file: docs/specs/fix-1121-hauptordner-reste.md
spec_sha256: 587ba06834964410b15c37f0e5d7271844720f788437f6aef8d10f8c46ac44a2
spec_frozen_sha256: 2652369b16870450dfac0fb505e71cde54a387ce8df9bc8cc8bd6b8cb4ef7121
---

# PO-Briefing: fix-1121-hauptordner-reste

- **Spec:** docs/specs/fix-1121-hauptordner-reste.md
- **Issue:** #1121
- **Erstellt:** 2026-12-17

## Was gebaut wird

Das Nachziehen des Hauptordners klappt auch, wenn dort inhaltsgleiche, nicht versionierte Dateien liegen; abweichende werden mit Pfad genannt.

## Definition of Done

Ein Hauptordner mit gleichen Dateien zieht per sync-main nach, bei abweichenden Dateien bleibt alles unberührt und die Meldung nennt sie.

## Wie geprüft wird

Automatische Tests mit echtem Git belegen jede Anforderung dieser Spec; der Betrieb auf Server und iMac wird hier nicht nachgewiesen.

## Kritische Anmerkungen

- Schreibsperre für Worktree-Sitzungen, Heilung des zweiten Falls und Betriebsnachweis fehlen hier (ausgelagert: #1142, #1141); das Ticket ist nur teilweise erfüllt.
- Gleiche Dateien werden verschoben statt gelöscht (Ticket: entfernen); sie bleiben als Kopie im Git-Ordner erhalten.
- Langsame Merges werden nicht mehr abgebrochen und protokolliert; beides geht laut Spec auf Ticket-Forderungen zurück.

## Freigabe-Frage

Ist es richtig, dass #1121 nur das Nachziehen liefert und Schreibsperre sowie Heilung des zweiten Falls erst mit #1142 und #1141 kommen?

## Ampel

Ampel: rot
