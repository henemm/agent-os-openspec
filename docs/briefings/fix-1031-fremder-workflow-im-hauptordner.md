---
spec_file: docs/specs/fix-1031-fremder-workflow-im-hauptordner.md
spec_sha256: 30e285d8a5935a2a6547824ba733c310fc667badd9d676af93725bc74bada566
spec_frozen_sha256: 691f650b6c11cc4bddee7d1a3c0ca0f2f20d5e7dd5630ce00b1449fd9572b6e3
---

# PO-Briefing: fix-1031-fremder-workflow-im-hauptordner

- **Spec:** docs/specs/fix-1031-fremder-workflow-im-hauptordner.md
- **Issue:** #1031
- **Erstellt:** 2026-12-16

## Was gebaut wird

Eine neue Sitzung im Haupt-Ordner übernimmt nicht mehr den Workflow einer fremden Sitzung; die führende Sitzung behält ihn.

## Definition of Done

Eine neue Sitzung neben einem fremden laufenden Workflow zeigt keinen fremden Pflicht-Schritt, keine fremde Übergabe-Datei und keine fremde herdr-Nummer; alle Tests grün.

## Wie geprüft wird

Automatische Tests mit zwei Sitzungen und echten Hook-Prozessen belegen alle Kriterien; die Abnahme an einer echten Abnahmesitzung folgt erst nach Veröffentlichung.

## Kritische Anmerkungen

- Neustart ohne herdr bei anderer lebender Sitzung: kein automatischer Workflow mehr, `resume` nötig (dokumentierte Einschränkung).
- Issue bleibt bis zur Abnahme an einer echten Sitzung nach Veröffentlichung offen.

## Freigabe-Frage

Keine – Ampel gruen.

## Ampel

Ampel: gruen
