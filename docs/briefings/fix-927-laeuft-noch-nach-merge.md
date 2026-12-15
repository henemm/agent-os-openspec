---
spec_file: docs/specs/fast/fix-927-laeuft-noch-nach-merge.md
spec_sha256: 71bd6126bccb7a4a92390958d99a5d54b20f531e539640f3be4fba2561b55607
spec_frozen_sha256: da4508d6407f420f25853e8de4e43e169479e19230ecde55cdce4ed34a2e181f
---

# PO-Briefing: fix-927-laeuft-noch-nach-merge

- **Spec:** docs/specs/fast/fix-927-laeuft-noch-nach-merge.md
- **Issue:** #927
- **Erstellt:** 2026-12-15

## Was gebaut wird

Die Fußzeile zeigt nach gemergtem PR und geschlossenem Issue nicht mehr „läuft noch“, sondern den Auftrag als erledigt.

## Definition of Done

Bei gemergtem PR und geschlossenem Issue meldet der Endzustand „erledigt“, der Auftrag liegt im Archiv, und der Fehler tritt auch ohne Auslieferungsskript nicht mehr auf.

## Wie geprüft wird

Automatische Tests mit simulierter GitHub-Abfrage decken alle sechs Kriterien ab; echtes GitHub und die Fußzeile selbst werden nicht getestet.

## Kritische Anmerkungen

- Nur Titel von Issue #927 lag vor, nicht der Volltext; Deckung der Anfrage ist daher nur gegen den Titel geprüft.
- Die Spec schreibt nun beim bloßen Statusabruf Zustand (archiviert, Auftrag abgehakt); das verlangt der Titel nicht ausdrücklich.

## Freigabe-Frage

Keine – Ampel gruen.

## Ampel

Ampel: gruen
