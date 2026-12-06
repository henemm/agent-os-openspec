---
spec_file: docs/specs/fast/fix-741-sperren-messung.md
spec_sha256: b927a21d626456e1fa4348792cec6fd84fc668f1b1e5cf1a1903a803a3667ffb
spec_frozen_sha256: e8de5f6ccbc223808827d70355a738b0fed8868e71445bdd5052770a133f7bf5
---

# PO-Briefing: fix-741-sperren-messung

- **Spec:** docs/specs/fast/fix-741-sperren-messung.md
- **Issue:** #741
- **Erstellt:** 2026-12-06

## Was gebaut wird

Alle Sperren bleiben dauerhaft in der Messung, und Verwaltungsbefehle der Sitzungen werden im Haupt-Ordner nicht mehr fälschlich blockiert.

## Definition of Done

Sperren erscheinen auch nach Entfernen der Arbeitskopie im Protokoll, Verwaltungsbefehle laufen im Haupt-Ordner, und eine Auswertungstabelle je Rückbau-Kandidat liegt als Kommentar bei #734.

## Wie geprüft wird

Automatische Tests belegen Protokollierung, die enge Befehls-Ausnahme und die Tabellenausgabe; der Kommentar an #734 und die fachliche Einstufung "zu Recht" sind nicht getestet.

## Kritische Anmerkungen

- Die Ausnahme erlaubt auch "start" im Haupt-Ordner, obwohl das nicht rein lesend ist; Folge: kleine Aufweichung der Worktree-Pflicht.
- Wie "zu Recht blockiert" bestimmt wird, ist in der Spec nicht festgelegt; Auswertung könnte Geschmackssache sein.

## Freigabe-Frage

Keine – Ampel gruen.

## Ampel

Ampel: gruen
