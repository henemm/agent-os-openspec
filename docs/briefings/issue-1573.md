---
spec_file: docs/specs/fast/worktree-pflicht-git-main-1573.md
spec_sha256: 2a4833d60270b83e2cdcb2d450981a981f2aec2f10ecce4f52983fd3c513fbb5
spec_frozen_sha256: e8ba67fc7fa11cae12b94b9f0831fe31d6f722ef60eb3ceab4840d37f24f59f2
---

# PO-Briefing: issue-1573

- **Spec:** docs/specs/fast/worktree-pflicht-git-main-1573.md
- **Issue:** #1573
- **Erstellt:** 2026-12-24

## Was gebaut wird

Eine Sitzung in einer Arbeitskopie kann den Git-Stand eines geschützten Haupt-Ordners nicht mehr per Ordnerwechsel oder `-C` verändern.

## Sichtbare Änderung

- **Heute:** Aus einer Arbeitskopie lässt sich im Haupt-Ordner per `git -C <Haupt-Ordner> commit` oder `cd <Haupt-Ordner> && git commit` ungehindert ändern.
- **Danach:** Solche Befehle (commit, checkout, switch, reset, merge, rebase) werden mit Hinweis auf `worktree add` abgelehnt. Ob das Ziel geschützt ist, bestimmt die Konfiguration des Ziel-Repos, nicht die des Arbeitsordners.
- **Was wegfällt oder schlechter wird:** Nichts. Frei bleiben worktree add, fetch, Lesen, sync-main, Leitstand, Cloud-Sitzungen, Override und Ziele ohne Pflicht.

## Definition of Done

Ein Commit im Haupt-Ordner aus einer Arbeitskopie wird abgelehnt, die freien Fälle laufen weiter, und die Version ist veröffentlicht.

## Wie geprüft wird

Automatische Tests prüfen Sperre und freie Fälle samt Ziel-Konfiguration; Schreibweisen mit `bash -c`, Variablen oder Skripten sind bewusst nicht abgedeckt.

## Kritische Anmerkungen

- Umgehung über `bash -c`, Variablen oder Skripte bleibt möglich; die Spec nennt das als bewusst ausgenommen (Schutz vor Versehen).
- Leitstand wird in der Spec über die Sitzungsart erkannt, das Ticket nennt die Konfiguration „Rolle“; Test deckt die Sitzungsart.

## Freigabe-Frage

Keine – Ampel gruen.

## Ampel

Ampel: gruen
