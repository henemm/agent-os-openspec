---
spec_file: docs/specs/fast/freigabe-projekt-zuordnung-1498.md
spec_sha256: 51ba2023d3260cff960c88ebf3bf02a793906ed828994b46e7a7f005a4dcc03d
spec_frozen_sha256: 76bf7a98f8346293671ec5c28f7f8de656e4d537abb309b8e9152ba6660e1562
---

# PO-Briefing: freigabe-projekt-zuordnung-1498

- **Spec:** docs/specs/fast/freigabe-projekt-zuordnung-1498.md
- **Issue:** #1498
- **Erstellt:** 2026-12-24

## Was gebaut wird

Ein „approved“ gibt nur noch den Workflow des eigenen Projekts frei; aus einem fremden Projektordner wird abgelehnt und gewarnt.

## Definition of Done

Ein „approved“ aus einem fremden Projektordner setzt keine Freigabe und zeigt eine Warnung; im eigenen Projekt, auch im Unterordner, wirkt es wie bisher.

## Wie geprüft wird

Tests prüfen fremdes Projekt (abgelehnt), gleiches Projekt, Unterordner (freigegeben) und Not-Aus bei Projektabweichung; Worktree-Ordner sind nicht eigens getestet.

## Kritische Anmerkungen

- Der Not-Aus-Test akzeptiert die Sperre in einem der beiden Projekte; er belegt nicht, in welchem sie landet.

## Freigabe-Frage

Keine – Ampel gruen.

## Ampel

Ampel: gruen
