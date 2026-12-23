# Adversary Dialog — fix-1499-unborn-head
Spec: docs/specs/fast/fix-1499-unborn-head.md
Datum: 2026-12-23 08:01

## Checkliste
- [x] **AC-1:** In einem Repo mit `git init` ohne Commit werden Bash, Write und Edit im Haupt-Ordner und in Unterordnern erlaubt.
- [x] **AC-2:** In einem Repo mit einem Commit bleiben Bash, Write und Edit gesperrt, auch wenn die Ref nur in `packed-refs` steht.
- [x] **AC-3:** Ein Repo mit `.git` als Datei bleibt wie bisher gesperrt, unabhängig vom Stand der Refs.
- [x] **AC-4:** Bei losgelöstem HEAD, fehlender HEAD-Datei oder reftable-Format bleibt die Sperre bestehen.

## Dialog

### Runde 1
**Adversary:** Gezielte Datei 137 passed. Echte Proben (Subprozess-Hook, echte Git-Repos) zu AC-1 bis AC-4; Mutationen an den Guard-Bedingungen.
**Implementierer:** (nicht befragt, Kontext-Isolation)

Ergebnis: AC-1 bis AC-4 belegt (Nachweise siehe Runde 2).

### Runde 2
**Adversary (erster Teil):** Gesamtlauf damals 9045 passed, 586 failed, 4 skipped; gegen Basis c467d9cb waren nur 15 Ausfaelle neu (tests/test_worktree_required.py, `_git_init` ohne ersten Commit). Befund F001 (CRITICAL, regression); dazu F002 (LOW, Spec-Klarstellung: verwaister Zweig bzw. init+fetch).
**Implementierer:** F001 behoben (Commit d49c4f0b), Stand auf origin/main v4.113.0 rebased. F002, Entscheidung Tech Lead: es gilt "Loesung" der Spec ("HEAD unborn"); AC-2 meint einen Zweig mit Commit. Auf verwaistem Zweig scheitert `git worktree add` ebenfalls, nach init+fetch ohne checkout liegt nichts im Arbeitsbaum. Spec bleibt unveraendert (#1500).
**Adversary (Nachpruefung, eng):** 20 Testdateien (beide Guard-Testdateien und alle, die singleton_guard nennen): 557 passed. Kein Volllauf (laeuft in der CI). Proben mit echtem Hook erneut: AC-1 bis AC-4 unveraendert; `git worktree add` vom verwaisten HEAD rc 128. F001 erledigt, F002 durch Entscheidung erledigt.

Confirmation:
  AC: AC-1
  Code reference: core/hooks/session_singleton_guard.py:811
  Evidence: unborn Root/Unterordner/.git/gestagt/Unicode-Branch Exit 0; nach erstem Commit Exit 2
  Status: CONFIRMED

Confirmation:
  AC: AC-2
  Code reference: core/hooks/session_singleton_guard.py:280
  Evidence: Zweig mit Commit, lose und packed-refs (gc, CRLF, Tag, Unterzweig, Symref, unlesbar): Exit 2
  Status: CONFIRMED

Confirmation:
  AC: AC-3
  Code reference: core/hooks/session_singleton_guard.py:275
  Evidence: .git-Datei (Worktree, Ziel ohne Commit, separate-git-dir): Exit 2
  Status: CONFIRMED

Confirmation:
  AC: AC-4
  Code reference: core/hooks/session_singleton_guard.py:274
  Evidence: losgeloest, HEAD fehlt/leer/Muell/binaer/Ordner, reftable: Exit 2
  Status: CONFIRMED

Nachweis F001 behoben:
  Code reference: tests/test_worktree_required.py:37
  Evidence: `_git_init` legt einen leeren ersten Commit an; Datei gruen im Lauf der 20 Testdateien

## Herkunft der Vorbedingungen

kein Sprachprofil konfiguriert (`precondition_origins.default_lang`)

## Verdict
VERDICT: VERIFIED
AC-1 bis AC-4 belegt, F001 behoben, F002 per Tech-Lead-Entscheidung geklaert. Gezielter Lauf: 557 passed, 0 failed. Volllauf auf diesem Stand nicht ausgefuehrt (CI).

## Geprüfte Dateien

- sha256:86fd86798d125839e28277dbeba92df3766feac06a3f4d3e56ffcc22054137fb  core/hooks/session_singleton_guard.py
- sha256:71237a4ada8c9a27d834475b1f3ac56726f163e286eaf8e0824a532f09f3307f  tests/test_worktree_required.py

## Prüfbasis

- base: 911a3707eef35eeccad674889799c1be9d09f507
- blob:44e7139d7b237adfc608b56660ac40c1e1a75e9a  core/hooks/session_singleton_guard.py
- blob:636f232ed281d5cb56e20eb65edf9713e70e4a15  tests/test_worktree_required.py
- fp:f253a43f9262b80c557016202d0e3b29ad16601a415c3ae802e9e975b4ae0143  core/hooks/session_singleton_guard.py
- fp:c018df77fee39d8b9260437e552b5be8c8dc3640e3acf0577f15b9e024b6d4ca  tests/test_worktree_required.py
