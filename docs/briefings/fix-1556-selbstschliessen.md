---
spec_file: docs/specs/fast/fix-1556-selbstschliessen.md
spec_sha256: 10097e75e971ea1b8ca65d645bc833c572a1373f2113b6c0d97ed5d7890bae79
spec_frozen_sha256: 777b28c80eb2b1a7d516e82261f6668d1e9a3eb8839414eba7c4023e9eaa1213
---

# PO-Briefing: fix-1556-selbstschliessen

- **Spec:** docs/specs/fast/fix-1556-selbstschliessen.md
- **Issue:** #1556
- **Erstellt:** 2026-12-24

## Was gebaut wird

Eine Sitzung im Hauptordner darf sich selbst schliessen, auch zeitversetzt, während alle schreibenden Befehle gesperrt bleiben.

## Sichtbare Änderung

- **Heute:** Im Hauptordner blockt der Worktree-Zwang auch das Schliessen der eigenen Sitzung.
- **Danach:** `hc kill $HC_TERMINAL_ID` und `herdr-app do space.close --id <Kennung> --confirmed true` laufen durch, auch als `nohup sh -c "sleep 15; ..." &`.
- **Was wegfällt oder schlechter wird:** Nichts. Angehängte Fremdbefehle, fehlendes `--id` oder `--confirmed true` und Wartezeit über 120 Sekunden bleiben gesperrt.

## Definition of Done

Die genannten Selbstschliess-Befehle laufen im Hauptordner durch, schreibende und angehängte Fremdbefehle bleiben gesperrt, Tests grün.

## Wie geprüft wird

Automatische Tests belegen alle vier Kriterien über den Guard; echtes Schliessen einer Sitzung wird nicht ausprobiert.

## Kritische Anmerkungen

- Spec verlangt zusätzlich `--confirmed true` und höchstens 120 Sekunden Wartezeit; im Ticket nicht genannt, nur einschränkend.

## Freigabe-Frage

Keine – Ampel gruen.

## Ampel

Ampel: gruen
