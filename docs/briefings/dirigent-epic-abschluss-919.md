---
spec_file: docs/specs/fast/dirigent-epic-abschluss-919.md
spec_sha256: ea06360f204622a4ad803c00e275a472b55a2593eb626819e3a4165dc821fdea
spec_frozen_sha256: b79f59f5be374d961bc7af19f027a31bbfd7eaf862f6166b72331d0758075a06
---

# PO-Briefing: dirigent-epic-abschluss-919

- **Spec:** docs/specs/fast/dirigent-epic-abschluss-919.md
- **Issue:** #919
- **Erstellt:** 2026-12-15

## Was gebaut wird

Ist ein Epic fertig, stellt der Dienst es dir in einem Kurzbericht mit vorbereiteter Vorführung vor, bevor es schliesst.

## Definition of Done

Ein Probelauf an einem kleinen abgeschlossenen Epic zeigt Bericht und Vorführung im Arbeitsbereich und im Epic, und die Seitenleiste zeigt die Sitzung als wartend.

## Wie geprüft wird

Automatische Tests mit Attrappen decken alle zwölf Kriterien ab; ob Bericht und Vorführung inhaltlich gut sind, zeigt nur der Probelauf.

## Kritische Anmerkungen

- Zusätzlich eingebaut: Befehl, der für ein schon geschlossenes Epic nachträglich einen Bericht anfordert; nötig für den Probelauf.
- Die Anzeige als wartend erfordert eine Änderung in einem anderen Projekt, als eigenes Issue.
- Das Epic schliesst schon mit dem Bericht, nicht erst nach deiner Antwort; Einwände öffnen es wieder.

## Freigabe-Frage

Keine – Ampel gruen.

## Ampel

Ampel: gruen
