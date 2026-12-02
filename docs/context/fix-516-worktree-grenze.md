# Context: fix-516-worktree-grenze

## Request Summary

Issue #516 (Folge zu #509, Adversary-Befund F001, MEDIUM). Zwei Teile:

1. **Grenze:** Artefakt-Pfade, die unter `<hauptrepo>/.claude/worktrees/<anderer>/`
   liegen, gelten heute als „innerhalb des Projekts“, weil die Hauptrepo-Wurzel als
   Grenze dient und fremde Worktrees physisch darunter liegen. Eine Worktree-Sitzung
   kann so den Beleg (GREEN-Log, Dialog-Artefakt, RED-Artefakt) einer anderen Sitzung
   registrieren. Fremde Worktrees sollen ausgenommen werden, der eigene nicht.
2. **Vereinheitlichung:** Die Auflösung „Worktree vor Hauptrepo“ steht dreimal im Code;
   eine gemeinsame Funktion in `hook_utils` mit derselben Grenzregel.

## Related Files

| Datei | Stelle | Rolle |
|-------|--------|-------|
| `core/hooks/workflow.py` | `_worktree_root_if_any` (~Z. 67), `_worktree_first_root` (~Z. 84), `_worktree_first_path` (~Z. 98) | Worktree-zuerst-Auflösung für Spec, Briefing, Artefakte |
| `core/hooks/workflow.py` | `_green_artifact_file` (~Z. 6727) | GREEN-/Skip-Beleg: reguläre Datei, innerhalb Wurzel; absolute Pfade gegen `[worktree, hauptrepo]` |
| `core/hooks/workflow.py` | `_briefing_path_inside_project` (~Z. 214), `set-briefing` (~Z. 4252) | Briefing-Grenze gegen `_worktree_first_root` |
| `core/hooks/workflow.py` | Aufrufer von `_green_artifact_file`: `_auto_green_decision`, `_skip_evidence_intact`, `_skip_evidence_check`, `_reconcile_tests_green` (#514) | erben die Grenze |
| `core/hooks/tdd_enforcement.py` | `_resolve_artifact_path` (~Z. 209), `_validate_artifact` (~Z. 230) | RED-Artefakte; absolute Pfade werden ohne jede Grenze akzeptiert |
| `core/hooks/adversary_dialog.py` | `_resolve_artifact_path` (~Z. 1201), `_outside_roots` (~Z. 1238), `check_dialog_evidence` (~Z. 1284) | Dialog-Artefakt; Grenze `[worktree, hauptrepo]` |
| `core/hooks/hook_utils.py` | `find_project_root` (Z. 1632), `find_worktree_root`/`_find_worktree_root` (Z. 2021/2041) | Wurzel-Bestimmung; `_find_worktree_root` ist Patch-Punkt für Tests |

## Existing Patterns

- Wurzeln: `find_project_root()` löst Worktrees auf das Hauptrepo auf (geteilter State),
  `find_worktree_root()` gibt den eigenen Arbeitsbaum oder None.
- Grenzprüfung nach `resolve()` (Symlinks aufgelöst) mit `is_relative_to` bzw.
  `r == resolved or r in resolved.parents`.
- `_green_artifact_file`: `os.lstat` + `S_ISREG` vor `resolve(strict=True)` (#471).
- Tests: `tests/test_auto_green_worktree_509.py` (Worktree-Simulation per tmp_path,
  `.git`-Datei im Worktree, monkeypatch von cwd/`_find_worktree_root`).

## Dependencies / Dependents

- Abhängig: `hook_utils` (keine zirkulären Importe: `workflow.py` hält eine eigene
  Kopie `_worktree_root_if_any`, `hook_utils` spiegelt sie).
- Dependents: auto-green (#471/#509), Phase-Skip/Reconcile (#514), TDD-RED-Gate
  (`tdd_enforcement`), Adversary-Dialog-Gate (#259/#342), Briefing-Gate (#470).

## Existing Specs

- Specs zu #471, #509, #259 unter `docs/specs/` (Grenzregeln, Symlink/regulär).

## Risks

- **Fail-closed vs. Regression:** Neue Grenze darf Hauptrepo-Sitzungen nicht brechen
  (dort ist `.claude/worktrees/*` immer fremd; eigener Worktree = None).
- Worktrees außerhalb des Hauptrepos (Test `test_worktree_outside_main_repo_gives_done`) müssen weiter gehen.
- Eigener Worktree liegt selbst unter `<hauptrepo>/.claude/worktrees/` → Ausnahme nötig.
- `tdd_enforcement` akzeptiert absolute Pfade heute grenzenlos; eine neue Grenze dort
  ist eine Verschärfung — bestehende Tests mit absoluten tmp-Pfaden prüfen.
- Bestehende Test-Patch-Punkte (`_find_worktree_root`, `_worktree_root_if_any`) müssen erhalten bleiben.
- Hochrisiko-Dateien (Gates) → Adversary mit ≥2 Runden.

## Analysis

**Type:** Bugfix (Sicherheitslücke, fail-open der Grenzprüfung) + Refactoring (Vereinheitlichung).

### Affected Files

| Datei | Change | Inhalt |
|-------|--------|--------|
| `core/hooks/hook_utils.py` | MODIFY | neue Helfer `resolve_worktree_first(rel, wt=None, main=None)`, `is_foreign_worktree_path(resolved, wt, main)`, `inside_own_roots(path, wt=None, main=None)`; Defaults `_find_worktree_root()` / `find_project_root()` (Patch-Punkte bleiben) |
| `core/hooks/workflow.py` | MODIFY | `_worktree_first_root`, `_briefing_path_inside_project`, `set-briefing`, `_green_artifact_file` auf Helfer; `_worktree_root_if_any` bleibt (Wrapper/Patch-Punkt) |
| `core/hooks/adversary_dialog.py` | MODIFY | `_resolve_artifact_path`, `_outside_roots` auf Helfer (volle Regel) |
| `core/hooks/tdd_enforcement.py` | MODIFY | `_resolve_artifact_path` auf Helfer; `_validate_artifact`: nur Fremd-Worktree-Ausschluss (gegen übergebenen `project_root`), KEINE Positivgrenze (sonst bricht `/tmp/red.log`) |
| `tests/test_worktree_boundary_516.py` | CREATE | RED-Tests |
| CHANGELOG.md, `.claude-plugin/plugin.json` | MODIFY | Version (Patch) |

### Scope / Risk

~100 LoC Produktiv, ~150 LoC Tests, 4 Gate-Dateien → Risiko hoch, Adversary ≥2 Runden.

### Technical Approach

Fremd-Worktree-Erkennung (Variante B + A):
- **B:** Vorfahre des aufgelösten Pfads (unterhalb `main`) mit `.git`-DATEI, deren `gitdir:` nach `<main>/.git/worktrees/` zeigt (Submodule ausgenommen; Muster `config_loader.py:513-524`), und der nicht der eigene Worktree ist.
- **A (Zusatz):** Präfix `<main>/.claude/worktrees/<x>/` mit `<x>` ≠ eigener Worktree — greift auch, wenn Vorfahren nicht existieren.
- Alle Vergleiche nach `resolve()` (Symlinks).
- Regel: erlaubt = unter eigenem Worktree ODER (unter `main` UND nicht unter fremdem Worktree). Hauptrepo-Sitzung: jeder Worktree ist fremd. Worktrees außerhalb `main` unberührt.
- Varianten-Abwägung: `git worktree list` (C) verworfen — Subprozess je Prüfung, Fehlerfall entweder fail-open oder blockierend, nicht patchbar.

Reihenfolge: RED-Tests (Helfer + je ein Fall pro Gate) → Helfer → workflow → adversary_dialog → tdd_enforcement → volle Suite → Adversary.

### Dependencies

Aufrufer erben die Grenze: auto-green (#471/#509), Phase-Skip/Reconcile (#514), set-briefing/Briefing-Gate (#470/#144), Dialog-Gate (#259/#342), TDD-RED-Gate (#1478).

### Open Questions

Keine Produktfrage. Technische Festlegungen (in Spec dokumentieren):
- Hauptsitzung kann Belege aus Subagent-Worktrees nicht mehr registrieren (gewollt laut Issue).
- `CLAUDE_PROJECT_DIR` vs. cwd-Widerspruch: unverändert zum Ist-Stand.
- Meldungstexte bleiben wortgleich.
- Positivgrenze für absolute Pfade in `tdd_enforcement` → nicht Teil dieses Issues (Folge-Issue).
