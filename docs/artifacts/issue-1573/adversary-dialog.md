# Adversary Dialog — issue-1573
Spec: docs/specs/fast/worktree-pflicht-git-main-1573.md
Datum: 2026-12-24 23:03

## Checkliste
- [x] **AC-1:** `git -C <Haupt-Ordner> <commit|checkout|switch|reset|merge|rebase>` aus einer Arbeitskopie (eigenes und fremdes Projekt) endet mit Exit 2.
- [x] **AC-2:** `cd <Haupt-Ordner> && git <dieselben Unterbefehle>` aus einer Arbeitskopie endet mit Exit 2; relatives `-C` wird gegen cwd aufgelöst.
- [x] **AC-3:** Frei (Exit 0) bleiben `worktree add`, `fetch`, `status`, `log`, `git commit` in der eigenen Arbeitskopie, `-C`/`cd` auf eine Arbeitskopie und `echo git commit`.
- [x] **AC-4:** Mit Override-Token, mit `worktree: required: false` in der Konfiguration des **Ziel-Repos** (auch bei fremdem Projekt, dessen Pflicht-Schalter nicht der des Arbeitsordners sein muss) und für Repos ohne `.claude/`-Ordner (Wegwerf-Repos) bleibt der Befehl frei; `required: false` nur im Arbeitsordner gibt ein fremdes Ziel nicht frei.
- [x] **AC-5:** Nicht berührt, weil vor dem Worktree-Zweig beendet (je ein Test, Exit 0): Cloud-Sitzung (`CLAUDE_CODE_REMOTE=true`) und Leitstand-Hauptsitzung (`agent_type` leitstand) auch mit `git -C <Haupt-Ordner> commit`. `sync-main` (`python3 session_singleton_guard.py sync-main`) ist kein git-Unterbefehl der Liste und wird vom Erkennen nicht erfasst (Test: Exit 0 aus einer Arbeitskopie).

## Dialog

### Runde 1
**Adversary:** AC-1 bis AC-5 per Probe-Skript geprüft und bewiesen; Befund F1 (MEDIUM, edge_case): `re.split` in `_foreign_main_git_target` ignoriert Anführungszeichen, `git -C <main> commit -m "a && b"` wirft shlex ValueError, Ergebnis None, Sperre umgangen. Code reference: core/hooks/session_singleton_guard.py:291. F2 (LOW, laut Spec ausgenommen): Subshell, `FOO=1 git`, `sudo git`. F3 (LOW): `--git-dir=` eher zu streng. Verdict: BROKEN (F1).
**Implementierer:** F1 behoben mit neuer Hilfsfunktion `_split_segments` (Code reference: core/hooks/session_singleton_guard.py:247), Trenner nur außerhalb von Anführungszeichen, ValueError je Segment mit continue. Neue Tests zuerst rot (docs/artifacts/issue-1573/red-fix-f1.txt), danach 193 passed (docs/artifacts/issue-1573/green-targeted.txt).

### Runde 2
**Adversary:** Erster Lauf nur statisch, Probe war blockiert (AMBIGUOUS wegen Ausführung, nicht wegen Spec). Wiederholung mit bereitgestellter Probe-Datei: 10 Befehle für `_split_segments` ausgeführt, F1 behoben (`-m "a && b"`, `'a && b'`, `"a;b"` bleiben ein Segment; echte Trenner trennen; Escapes korrekt). Code reference: core/hooks/session_singleton_guard.py:247-276. Beide Testdateien 193 passed. Hinweis: offenes Anführungszeichen bleibt unerkannt (Shell-Syntaxfehler, Schutz vor Versehen). Verdict: VERIFIED.
**Implementierer:** Keine weiteren Änderungen.

### Belege (Codestellen)

Code reference: core/hooks/session_singleton_guard.py:247
Code reference: core/hooks/session_singleton_guard.py:279
Code reference: core/hooks/session_singleton_guard.py:318

## Herkunft der Vorbedingungen

Keine zusätzlichen Vorbedingungen außerhalb der Spec.

## Verdict
**VERIFIED**

## Geprüfte Dateien

- sha256:2d02283a453c8d801dc0206c03167d5e1fd2db506b21d08e0ebc48006d4e8dff  core/hooks/session_singleton_guard.py

## Prüfbasis

- base: 44ed70d32320fddfdfc17408053bf8b3ea874ff0
- blob:bb2e6717608d16b8cc2d77dd36a1131a6fea9c54  core/hooks/session_singleton_guard.py
- fp:4a96202407dc0a67ad8a69b1ee99f5fec8778ef12b7aece69d01a956d8685efb  core/hooks/session_singleton_guard.py

## Geprüfte Dateien

- sha256:2d02283a453c8d801dc0206c03167d5e1fd2db506b21d08e0ebc48006d4e8dff  core/hooks/session_singleton_guard.py

## Prüfbasis

- base: 44ed70d32320fddfdfc17408053bf8b3ea874ff0
- blob:bb2e6717608d16b8cc2d77dd36a1131a6fea9c54  core/hooks/session_singleton_guard.py
- fp:4a96202407dc0a67ad8a69b1ee99f5fec8778ef12b7aece69d01a956d8685efb  core/hooks/session_singleton_guard.py
