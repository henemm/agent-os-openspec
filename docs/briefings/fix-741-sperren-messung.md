---
spec_file: docs/specs/fast/fix-741-sperren-messung.md
spec_sha256: 5687c9a2a7624366413a885e4ca5bd299a2887423fb594046b034e5c854ca6ba
spec_frozen_sha256: 3ec3696b9c405e384536c9218b09f1ae54c1772714e3e78dde44098b24e376f4
---

# PO-Briefing: fix-741-sperren-messung

- **Spec:** docs/specs/fast/fix-741-sperren-messung.md
- **Issue:** #741
- **Erstellt:** 2026-12-06

## Was gebaut wird

Alle Sperren bleiben dauerhaft in der Messung, und Verwaltungsbefehle der Sitzungen werden im Haupt-Ordner nicht mehr fälschlich blockiert.

## Definition of Done

Sperren bleiben nach Entfernen der Arbeitskopie im Protokoll, Verwaltungsbefehle laufen im Haupt-Ordner, und eine Auswertungstabelle je Rückbau-Kandidat liegt bei #734.

## Wie geprüft wird

Automatische Tests belegen Protokollierung, die enge Befehls-Ausnahme und die Tabellenausgabe; der Kommentar an #734 und die Einstufung „zu Recht“ sind nicht getestet.

## Kritische Anmerkungen

- Die Ausnahme erlaubt auch „start“ im Haupt-Ordner, obwohl das nicht rein lesend ist; kleine Aufweichung der Worktree-Pflicht.
- Wie „zu Recht blockiert“ bestimmt wird, legt die Spec nicht fest; die Einstufung bleibt Ermessenssache.

## Freigabe-Frage

Keine – Ampel gruen.

## Ampel

Ampel: gruen
