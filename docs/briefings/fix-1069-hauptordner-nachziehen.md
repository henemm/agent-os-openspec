---
spec_file: docs/specs/fix-1069-hauptordner-nachziehen.md
spec_sha256: 4c0ac125ddd5be3500aa69bb4bf2dacc7c939eeaa2209f99e5c85a36a854959e
spec_frozen_sha256: 1f159823ba6b60cae9e5e533f22aad2429627de1a76a466ca65eb101aed2b8ff
---

# PO-Briefing: fix-1069-hauptordner-nachziehen

- **Spec:** docs/specs/fix-1069-hauptordner-nachziehen.md
- **Issue:** #1069
- **Erstellt:** 2026-12-17

## Was gebaut wird

Nach einer Übernahme auf main aus einem Worktree zieht das Plugin den Hauptordner selbst nach, sonst gibt es einen Hinweis.

## Definition of Done

Ein Push aus dem Worktree auf main lässt den sauberen Hauptordner ohne Zutun aktuell zurück, und `sync-main` wirkt auch aus dem Worktree.

## Wie geprüft wird

Automatische Tests mit echtem Git belegen Nachziehen, jeden Ausschlussgrund, Abschaltbarkeit und gesperrte Git-Befehle; Übernahmen im Browser und `gh pr merge --auto` bleiben ungeprüft.

## Kritische Anmerkungen

- Nicht erfasst: `gh pr merge --auto` und Übernahmen im Browser; der Hauptordner wird erst später nachgezogen (dokumentiert).
- Zusätzlich gebaut: gebündelte Hinweise als ein Ausgabeobjekt und Versionssprung auf 4.53.0; Hinweise gehen an Claude, nicht direkt an den Nutzer.

## Freigabe-Frage

Keine – Ampel gruen.

## Ampel

Ampel: gruen
