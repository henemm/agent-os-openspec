# Mini-Spec: worktree-pflicht-git-main-1573 (Issue #1573)

Eine Sitzung in einer Arbeitskopie kann per `git -C <Haupt-Ordner> commit` oder
`cd <Haupt-Ordner> && git commit` den Git-Stand eines Haupt-Ordners mit Worktree-Pflicht
verändern; `session_singleton_guard._do_guard` beendet bei Worktree-cwd sofort mit 0.

## Scope

- In: `core/hooks/session_singleton_guard.py` (Bash-Prüfung im Worktree-Zweig), Test.
- Out: `bash -c`, Variablen, Skripte (Schutz vor Versehen, #452/#734); andere Hooks.

## Was ändert sich

- Neue Funktion `_foreign_main_git_target`: zerlegt den Bash-Befehl in Segmente
  (`&&`, `||`, `;`, `|`), verfolgt `cd` und `git -C`, und meldet den Haupt-Ordner
  (Git-Wurzel mit `.git`-Ordner und `.claude/`, nicht unter `.claude/worktrees/`),
  wenn der Unterbefehl `commit`, `checkout`, `switch`, `reset`, `merge` oder `rebase` ist.
- Neue Funktion `_target_requires_worktree`: liest `worktree: required: false` aus der
  Projekt-Konfigurationsdatei des **Ziel-Repos** (nicht des Arbeitsordners, nicht
  `worktree_required`, das nur das eigene Projekt kennt); Fehler → Pflicht gilt.
- Im Worktree-Zweig von `_do_guard`: Treffer + Pflicht des Ziel-Repos + kein
  Override-Token → Exit 2 mit Hinweis `git -C <Haupt-Ordner> worktree add …`.

## Acceptance Criteria

- **AC-1:** `git -C <Haupt-Ordner> <commit|checkout|switch|reset|merge|rebase>` aus einer Arbeitskopie (eigenes und fremdes Projekt) endet mit Exit 2.
- **AC-2:** `cd <Haupt-Ordner> && git <dieselben Unterbefehle>` aus einer Arbeitskopie endet mit Exit 2; relatives `-C` wird gegen cwd aufgelöst.
- **AC-3:** Frei (Exit 0) bleiben `worktree add`, `fetch`, `status`, `log`, `git commit` in der eigenen Arbeitskopie, `-C`/`cd` auf eine Arbeitskopie und `echo git commit`.
- **AC-4:** Mit Override-Token, mit `worktree: required: false` in der Konfiguration des **Ziel-Repos** (auch bei fremdem Projekt, dessen Pflicht-Schalter nicht der des Arbeitsordners sein muss) und für Repos ohne `.claude/`-Ordner (Wegwerf-Repos) bleibt der Befehl frei; `required: false` nur im Arbeitsordner gibt ein fremdes Ziel nicht frei.
- **AC-5:** Nicht berührt, weil vor dem Worktree-Zweig beendet (je ein Test, Exit 0): Cloud-Sitzung (`CLAUDE_CODE_REMOTE=true`) und Leitstand-Hauptsitzung (`agent_type` leitstand) auch mit `git -C <Haupt-Ordner> commit`. `sync-main` (`python3 session_singleton_guard.py sync-main`) ist kein git-Unterbefehl der Liste und wird vom Erkennen nicht erfasst (Test: Exit 0 aus einer Arbeitskopie).

## Test Plan

`tests/test_issue_1573_git_main_ordner.py`: je Schreibweise (`-C`, `cd &&`, relatives `-C`) für eigenes und fremdes Projekt Exit 2; Gegenproben für die freien Fälle Exit 0 (je ein Test: Override-Token; `required: false` im Ziel-Repo; `required: false` nur im Arbeitsordner gibt fremdes Ziel nicht frei, echte Konfigurationsdateien in tmp-Repos; Repo ohne `.claude/`; Cloud; Leitstand; `sync-main`); Bestandstests `tests/test_session_singleton_guard.py` bleiben grün.

## Definition of Done

Tests grün (neu und Bestand), Notizdatei `changes/1573-git-main-sperre.md`, Beleg im Issue, Version veröffentlicht.
