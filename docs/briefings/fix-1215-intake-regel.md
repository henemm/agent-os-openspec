---
spec_file: docs/specs/fast/intake-regel-1215.md
spec_sha256: 12a15a53945edddd722d17f7cecd5df2c23b9f2177fd2eb5c297c0e9a324a3c5
spec_frozen_sha256: e768ef792a5afd4d49ba7cff6a1607763fe269087f4ac47732dc36824579751b
---

# PO-Briefing: fix-1215-intake-regel

- **Spec:** docs/specs/fast/intake-regel-1215.md
- **Issue:** #1215
- **Erstellt:** 2026-12-18

## Was gebaut wird

Jede Sitzung wählt zu Beginn nach fester Regel den Workflow; der volle Prozess gilt nur bei Risiko und großem Umfang.

## Definition of Done

Die Regel liefert für Kleinkram, normale und riskant-große Vorhaben direct, fast bzw. full; ein Feature-Start ohne Begründung zeigt einen Hinweis.

## Wie geprüft wird

Automatische Tests prüfen die drei Regel-Ergebnisse, den Hinweis und dass beide Anleitungstexte die Regel nennen; nicht geprüft wird, ob Sitzungen sie befolgen.

## Kritische Anmerkungen

- Der Hinweis ist nur eine Leitplanke: Ein Feature-Start ohne Begründung wird nicht gesperrt, sondern nur gemeldet.
- Große, aber nicht riskante Features laufen nur als Fast Track, nie voll.

## Freigabe-Frage

Keine – Ampel gruen.

## Ampel

Ampel: gruen
