---
spec_file: docs/specs/infra/fix-864-secrets-staging-worktree.md
spec_sha256: 12543ba0c6e7ccd01bc20fe3d3c751ef317baa72261e45a2c97d4d75eb0fb0df
spec_frozen_sha256: 3ff40dfc4d19c2131e21b897783c75aaab5ff74466f1eebff66c56c3d6ca9c4b
---

# PO-Briefing: fix-864-secrets-staging-worktree

- **Spec:** docs/specs/infra/fix-864-secrets-staging-worktree.md
- **Issue:** #864
- **Erstellt:** 2026-12-09

## Was gebaut wird

Die vom PO freigegebene Staging-Einrichtung funktioniert auch in Worktree-Sitzungen, und die Sperrmeldung nennt nur Wege, die wirklich wirken.

## Definition of Done

Im echten Worktree lässt der Schutz .env-Zugriffe nach Anlegen des Markers durch, Schlüsseldateien bleiben gesperrt, und die veröffentlichte Version ist nachgewiesen.

## Wie geprüft wird

Automatische Tests mit echtem Worktree belegen Durchlass, Sperre, Meldungstext und Sonderfälle; ob der PO die Freigabe wirklich erteilte, prüft kein Test.

## Kritische Anmerkungen

- Zusatz: Die Umgebungsvariable wirkt künftig auch im zweiten Schutz, und der Marker wird in die Ignorierliste aufgenommen.
- Der Marker lässt sich von der Sitzung selbst anlegen; die PO-Freigabe wird nicht technisch erzwungen.
- Test für die Umgebungsvariable deckt nur einen der beiden Schutzmechanismen ab, obwohl AC-5 beide nennt.

## Freigabe-Frage

Keine – Ampel gruen.

## Ampel

Ampel: gruen
