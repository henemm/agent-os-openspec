---
entity_id: fix-1598-pruefbasis-fremdrepo
type: bugfix
created: 2026-12-25
updated: 2026-12-25
status: draft
workflow: adversary-fremdrepo-pruefbasis-1598
version: "1.0"
tags: [adversary, rebase, nachpruefung, issue-1598]
---

# Prüfbasis je Datei im eigenen Git-Repo (#1598)

## Approval

- [ ] Approved

## Purpose

Liegt ein geprüfter Prüfling in einem anderen Git-Repo als dem Bau-Repo (z. B. Wissensbasis), schrieb der Stempel
für ihn keinen Blob und keine Basis; nach einem Rebase im fremden Repo galt #289 nie, die Nachprüfung (#1006)
öffnete nie, das Limit #578 sperrte: Sackgasse ohne `override`. Künftig rechnen Stempel, validate und
`recheck_due` je Datei mit dem Git-Toplevel und der Basis des Repos, in dem die Datei liegt.

## Source

- **File:** `core/hooks/adversary_dialog.py`
- **Identifier:** `_review_base_block`, `_own_change_survived_rebase`, `_main_due`, `_parse_review_base_section`

## Scope

| File | Change Type | Description |
|------|-------------|-------------|
| `core/hooks/adversary_dialog.py` | MODIFY | `_file_top`, `fbase`-Zeilen, Repo je Datei |
| `tests/test_adversary_fremdrepo_1598.py` | CREATE | Regression: Fremdrepo-Sackgasse |
| `changes/1598-pruefbasis-fremdrepo.md` | CREATE | Notizdatei |

Code ca. +60/-23 LoC, eine Code-Datei.

## Acceptance Criteria

- AC-1: Der Stempel schreibt für eine Datei im Fremdrepo Blob, Fingerabdruck und (bei abweichender Basis) `- fbase:<sha>  <pfad>` in `## Prüfbasis`; Bau-Repo-Dateien und das Format ohne Fremdrepo bleiben unverändert.
- AC-2: Setzt das Fremdrepo konfliktfrei auf main auf, gilt der Nachweis weiter (#289).
- AC-3: Ändert main die Fremdrepo-Datei und der Nachweis überlebt nicht, ist `recheck_due` wahr (Nachprüfung ohne `override`).
- AC-4: Eigene Nacharbeit an der Fremdrepo-Datei entwertet den Nachweis und öffnet bei zwei VERIFIED nichts.
- AC-5: Bestehende Tests #289, #1006, #1081 bleiben grün; unbekannte Basis, ungelöster Merge: weiter fail-closed.

## Test Plan

`tests/test_adversary_fremdrepo_1598.py` in echten temporären Git-Repos (Bau-Repo plus Fremdrepo `kb`): Stempel-Inhalt, konfliktfreies Aufsetzen, Konflikt mit gelöstem Rebase (Nachprüfung fällig, Gate offen), Nacharbeit (gesperrt). Dazu die Suiten zu #289, #1006, #1081.

## Definition of Done

- Neuer Test rot vor, grün nach der Änderung.
- Bestehende Adversary-Tests grün, Notizdatei vorhanden, Version veröffentlicht.
