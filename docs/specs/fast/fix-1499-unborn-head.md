---
entity_id: fix-1499-unborn-head
type: bugfix
created: 2026-12-23
status: draft
issue: 1499
---

# Mini-Spec: Worktree-Pflicht in Repos ohne ersten Commit (#1499)

## Problem

In einem Repo mit `git init` ohne Commit sperrt `session_singleton_guard.py` alle schreibenden Tools.
`EnterWorktree` scheitert dort, der erste Commit kann nie entstehen.

## Lösung

In `_do_guard` neben dem #445-Ausstieg: ist HEAD „unborn“, endet der Guard mit Exit 0.
Reiner Dateisystem-Check, kein Subprozess: das erste `.git` aufwärts vom cwd ist ein Ordner, `HEAD`
enthält `ref: refs/…`, es gibt weder die lose Ref-Datei noch einen Eintrag in `packed-refs`
und keinen Ordner `.git/reftable` (dort liegen Refs nicht als Dateien). Jeder Zweifel (HEAD fehlt,
unlesbar, losgelöst) lässt die Sperre bestehen.

Datei: `core/hooks/session_singleton_guard.py`, Tests: `tests/test_session_singleton_guard.py`.

Nicht dabei: `.git` als Datei (Worktree, Submodul) bleibt unverändert.

## Acceptance Criteria

- **AC-1:** In einem Repo mit `git init` ohne Commit werden Bash, Write und Edit im Haupt-Ordner und in Unterordnern erlaubt.
- **AC-2:** In einem Repo mit einem Commit bleiben Bash, Write und Edit gesperrt, auch wenn die Ref nur in `packed-refs` steht.
- **AC-3:** Ein Repo mit `.git` als Datei bleibt wie bisher gesperrt, unabhängig vom Stand der Refs.
- **AC-4:** Bei losgelöstem HEAD, fehlender HEAD-Datei oder reftable-Format bleibt die Sperre bestehen.

## Scope

Eine Code-Datei (rund 25 Zeilen), eine Testdatei, eine Notizdatei unter `changes/`.

## Test Plan

Tests in `tests/test_session_singleton_guard.py`, je AC einer: echtes `git init` ohne Commit (AC-1),
Repo mit Commit inkl. `git pack-refs --all` (AC-2), `.git` als Datei (AC-3), losgelöster HEAD,
HEAD fehlt, Ordner `reftable` (AC-4). Zuerst rot, dann grün.

## Definition of Done

Neue Tests zuerst rot, danach grün; bestehende Guard-Tests grün; CI grün; Version veröffentlicht.

## Klarstellungen

- AC-2 „Repo mit einem Commit“ meint: der aktuelle Zweig hat einen Commit. Ein verwaister Zweig
  (`git checkout --orphan`) ist „unborn“ und bis zum ersten Commit frei; `git worktree add`
  scheitert dort ebenfalls (`invalid reference: HEAD`, geprüft).
