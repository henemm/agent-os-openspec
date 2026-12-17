---
spec_file: docs/specs/fix-885-worktree-config.md
spec_sha256: 241a5057ba0f7f77ed156a55be4eb1d5bce9a2f67027026fc90c2121eb70083f
spec_frozen_sha256: 0231bdf992c5183e90358e1e8e9cfdece7582a1bbd5f59efc80e89fd15f2c2f8
---

# PO-Briefing: fix-885-worktree-config

- **Spec:** docs/specs/fix-885-worktree-config.md
- **Issue:** #885
- **Erstellt:** 2026-12-17

## Was gebaut wird

Arbeitssitzungen im Worktree lesen die Projekt-Einstellungen aus dem gemergten Stand, nicht mehr aus einem veralteten Haupt-Ordner.

## Definition of Done

Im Wegwerf-Repo mit altem Haupt-Ordner meldet der Qualitäts-Lauf im Worktree nicht mehr "Kein Testbefehl konfiguriert", und alle bisherigen Tests bleiben grün.

## Wie geprüft wird

Automatische Tests mit echten Wegwerf-Worktrees belegen jede der 16 Anforderungen; echte Netz- oder Fetch-Aktualität wird nicht geprüft.

## Kritische Anmerkungen

- Abweichung vom Wunsch "Config aus dem Worktree": gewählt ist der gemergte Stand; nur im Zweig geänderte Config wirkt erst nach Merge.
- Der gemergte Stand ist nur so aktuell wie der letzte Fetch; ohne Fetch kann er trotzdem veraltet sein.

## Freigabe-Frage

Keine – Ampel gruen.

## Ampel

Ampel: gruen
