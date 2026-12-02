---
spec_file: docs/specs/feat-514-reconcile-phase-skip.md
spec_sha256: 8ab3b31d09465d56a582285ba70d7e3a8be7a25cd0a592ae146223cefc3ad95f
spec_frozen_sha256: c0057e6a18149f3f40fd5ec7037af9d31499c3f8db512f6666f6292c4d19a317
---

# PO-Briefing: feat-514-reconcile-phase-skip

- **Spec:** docs/specs/feat-514-reconcile-phase-skip.md
- **Issue:** #514
- **Erstellt:** 2026-12-02

## Was gebaut wird

Ein Workflow mit schon grünen Tests springt begründet und protokolliert weiter, statt ein vorgetäuschtes Rot zu brauchen.

## Definition of Done

Ein Sprung ohne Grund wird abgelehnt, ein gültiger Sprung steht mit Grund und Beleg im Protokoll, und alle Tests laufen grün.

## Wie geprüft wird

Automatische Tests belegen jede Anforderung; ob die Beleg-Datei wirklich echte Testläufe zeigt, prüfen sie nicht, nur grob.

## Kritische Anmerkungen

- Abweichung: Der Hinweis auf einen vorauslaufenden Hauptzweig erscheint nur nach vorherigem Abgleich, nicht automatisch bei jedem Prompt.
- Der Abgleich erkennt "Tests grün" nur aus vorhandenen Belegen und führt selbst keine Tests aus.
- Nach dem Sprung bleiben Code-Änderungen ohne echtes Rot gesperrt, bewusst so dokumentiert.

## Freigabe-Frage

Keine – Ampel gruen.

## Ampel

Ampel: gruen
