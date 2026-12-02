---
entity_id: fix-516-worktree-grenze
type: bugfix
created: 2026-12-02
updated: 2026-12-02
status: draft
version: "1.0"
workflow: fix-516-worktree-grenze
tags: [workflow, worktree, artifacts, security, hook_utils, refactor]
---

# Artefakt-Pfade: fremde Worktrees aus der Hauptrepo-Grenze ausnehmen (Issue #516)

## Approval

- [ ] Approved

## Purpose

Mehrere Gates prüfen, ob ein Beleg (GREEN-Log, Dialog-Artefakt, RED-Artefakt, Briefing) „innerhalb des Projekts“ liegt, und nehmen dafür die Hauptrepo-Wurzel als Grenze. Fremde Worktrees liegen physisch unter `<main>/.claude/worktrees/<x>/` und zählen dadurch als „innerhalb“. Eine Worktree-Sitzung kann so den Beleg einer anderen Sitzung registrieren (Adversary-Befund F001 zu #509). Künftig sind fremde Worktrees aus der Grenze ausgenommen, der eigene nicht; die Worktree-zuerst-Auflösung steht dazu einmal in `hook_utils` statt dreimal verstreut im Code.

## Source

- **File:** `core/hooks/hook_utils.py`
- **Identifier:** neue Funktionen `resolve_worktree_first`, `is_foreign_worktree_path`, `inside_own_roots`; geändert: `workflow._green_artifact_file`, `workflow._worktree_first_root`, `workflow._briefing_path_inside_project`, `workflow` (Kommando `set-briefing`), `adversary_dialog._resolve_artifact_path`, `adversary_dialog._outside_roots`, `tdd_enforcement._resolve_artifact_path`, `tdd_enforcement._validate_artifact`

## Problem

1. **Grenze fail-open:** `_green_artifact_file` (workflow), `_outside_roots` (adversary_dialog) und das Briefing-Gate prüfen gegen `[eigener Worktree, Hauptrepo]`. Ein Pfad unter `<main>/.claude/worktrees/<fremd>/…` liegt unter dem Hauptrepo und wird akzeptiert, relativ über `..` wie absolut. `tdd_enforcement._validate_artifact` akzeptiert absolute Pfade ohne jede Grenze.
2. **Dreifache Auflösung:** „Worktree vor Hauptrepo“ steht in `workflow._worktree_first_root`, `tdd_enforcement._resolve_artifact_path` und `adversary_dialog._resolve_artifact_path`, mit je eigener Grenzlogik.

## Dependencies

| Entity | Type | Purpose |
|--------|------|---------|
| `hook_utils.find_project_root` | function | liefert die Hauptrepo-Wurzel (Worktrees aufgelöst, geteilter State) |
| `hook_utils._find_worktree_root` / `find_worktree_root` | function | liefert den eigenen Worktree oder `None`; bleibt Patch-Punkt der Tests |
| `workflow._worktree_root_if_any` | function | eigene Kopie (kein zirkulärer Import); bleibt als Wrapper und Patch-Punkt |
| `config_loader.py` (Zeilen 513–524) | module | Vorbild der Worktree-Erkennung über `.git`-Datei und `gitdir:` (Submodule ausgenommen) |
| auto-green (#471/#509), Phase-Skip/Reconcile (#514) | feature | erben die Grenze über `_green_artifact_file` |
| Briefing-Gate (#470/#144), Dialog-Gate (#259/#342), TDD-RED-Gate (#1478) | feature | erben die Grenze über die Helfer |
| `docs/specs/fix-509-auto-green-worktree.md` | spec | Vorgänger; AC-6 (relatives `..` aus dem Worktree abgelehnt) bleibt gültig |

## Scope

### In Scope

- Neue Helfer in `hook_utils` mit der Grenzregel unten.
- Umstellung von workflow (GREEN-/Skip-Beleg, Briefing, `set-briefing`), adversary_dialog (Dialog-Artefakt) und tdd_enforcement (nur Fremd-Worktree-Ausschluss).
- Patch-Version und CHANGELOG.

### Out of Scope

- **Positivgrenze für absolute Pfade in `tdd_enforcement`** (z. B. „muss unter eigenem Worktree oder Hauptrepo liegen“). Sie würde `/tmp/red.log`-Belege brechen und ist eine eigene Verschärfung; Folge-Issue.
- Änderung der Wurzel-Bestimmung (`find_project_root`, `CLAUDE_PROJECT_DIR` vs. `cwd`): unverändert zum Ist-Stand.
- Harte Verweise (`st_nlink > 1`), neue State-Felder, neue Hooks.

### Affected Files

| File | Change Type | Description |
|------|-------------|-------------|
| core/hooks/hook_utils.py | MODIFY | Helfer `resolve_worktree_first`, `is_foreign_worktree_path`, `inside_own_roots` |
| core/hooks/workflow.py | MODIFY | `_worktree_first_root`, `_green_artifact_file`, `_briefing_path_inside_project`, `set-briefing` auf Helfer; `_worktree_root_if_any` bleibt |
| core/hooks/adversary_dialog.py | MODIFY | `_resolve_artifact_path`, `_outside_roots` auf Helfer (volle Regel) |
| core/hooks/tdd_enforcement.py | MODIFY | `_resolve_artifact_path` auf Helfer; `_validate_artifact` mit Fremd-Worktree-Ausschluss |
| tests/test_worktree_boundary_516.py | CREATE | Helfer-Tests und je ein Fall pro Gate |
| CHANGELOG.md | MODIFY | Eintrag zu #516 |
| .claude-plugin/plugin.json | MODIFY | Version 4.31.0 auf 4.31.1 |

### Estimated Changes

- Files: 1 neu, 6 geändert
- LoC: +100/−40 Produktion, +150 Test
- Risk Level: HOCH (vier Gate-Dateien; die Änderung verschärft eine Freigabegrenze, Adversary mit mindestens 2 Runden)

## Implementation Details

### Grenzregel

Gegeben `main` (Hauptrepo-Wurzel) und `wt` (eigener Worktree oder `None`). Alle Vergleiche laufen nach `resolve()` aller Beteiligten (Pfad, `main`, `wt`), damit Symlinks nichts umgehen.

Ein aufgelöster Pfad `p` ist **erlaubt**, wenn:

- `p` unter `wt` liegt (eigener Worktree, auch wenn dieser selbst unter `main` liegt), oder
- `p` unter `main` liegt **und** nicht in einem fremden Worktree.

Ein Pfad außerhalb von `main` und `wt` ist für die Positivprüfung (`inside_own_roots`) nicht erlaubt; Worktrees, die außerhalb von `main` liegen, sind dabei „eigener Worktree“ und damit über `wt` erlaubt (Test `test_worktree_outside_main_repo_gives_done` aus #509).

**Fremder Worktree** (`is_foreign_worktree_path`), `p` liegt unter `main` und eine der Bedingungen trifft zu:

- **Variante B (Erkennung am Dateisystem):** Ein Vorfahre von `p` unterhalb von `main` (nicht `main` selbst, nicht der eigene Worktree) trägt eine `.git`-**Datei** (kein Ordner), deren Inhalt `gitdir: <pfad>` nach `<main>/.git/worktrees/` zeigt. Submodule (`gitdir:` zeigt nach `…/.git/modules/…`) und `.git`-Ordner zählen nicht als Worktree.
- **Variante A (Präfix, Zusatz):** `p` liegt unter `<main>/.claude/worktrees/<x>/` mit `<x>` ungleich dem Namen des eigenen Worktrees. Greift auch, wenn die Vorfahren nicht existieren (nicht existierender Pfad unter einem fremden Worktree-Namen).

Hauptrepo-Sitzung (`wt is None`): jeder Worktree ist fremd, `<x>` ist beliebig. Der eigene Worktree wird als `wt.resolve()` verglichen, nie über den Namen allein, wenn `wt` bekannt ist; Variante A vergleicht `<x>` mit dem Namen des aufgelösten `wt`, sofern `wt` unter `<main>/.claude/worktrees/` liegt.

Die Regel gilt nur für Pfade unter `main`. Worktrees außerhalb von `main` bleiben unberührt (kein Hauptrepo-Bezug).

### Neue Helfer in `hook_utils`

- `resolve_worktree_first(rel: str, wt: Path | None = None, main: Path | None = None) -> Path`: löst einen relativen Pfad zuerst gegen `wt`, dann gegen `main` auf (erstes Ziel, das existiert, sonst `main`-Pfad); liefert die Wurzel, gegen die geprüft wird. Defaults: `wt = _find_worktree_root()`, `main = find_project_root()` (zur Aufrufzeit gelesen, damit Test-Patches wirken).
- `is_foreign_worktree_path(resolved: Path, wt: Path | None, main: Path) -> bool`: Variante B oder A wie oben; erwartet bereits aufgelöste Pfade, löst `wt` und `main` selbst nochmals auf.
- `inside_own_roots(path: Path, wt: Path | None = None, main: Path | None = None) -> bool`: löst `path` auf (Symlinks) und wendet die Grenzregel an. Defaults wie oben.

`workflow._worktree_root_if_any` und `hook_utils._find_worktree_root` bleiben als Patch-Punkte erhalten; die neuen Helfer rufen sie zur Laufzeit über den Modulnamen auf. Meldungstexte aller Gates bleiben wortgleich.

### Verhalten pro Gate

- **workflow `_green_artifact_file`:** Ablauf aus #509/#471 bleibt (`os.lstat`, `S_ISREG`, `resolve(strict=True)`). Relativ: Wurzel über `resolve_worktree_first`; das aufgelöste Ziel muss innerhalb dieser einen Wurzel liegen und darf nicht in einem fremden Worktree liegen. Absolut: `inside_own_roots` gegen `[wt, main]`. Folge: `AUTO_GREEN=human` mit der bisherigen Meldung bei fremden Worktrees.
- **workflow Briefing / `set-briefing`:** `_worktree_first_root` ruft `resolve_worktree_first`; `_briefing_path_inside_project` und `set-briefing` prüfen mit `inside_own_roots`. Meldungen unverändert.
- **adversary_dialog:** `_resolve_artifact_path` über `resolve_worktree_first`; `_outside_roots` liefert den Pfad als „außerhalb“, wenn `inside_own_roots` falsch ergibt (volle Regel inklusive Positivgrenze, wie bisher `[wt, main]`).
- **tdd_enforcement:** `_resolve_artifact_path` über `resolve_worktree_first`. `_validate_artifact` lehnt nur Pfade ab, die in einem fremden Worktree bezogen auf den übergebenen `project_root` liegen (`is_foreign_worktree_path`), auch wenn ein relatives `..` dorthin führt. Es gibt keine Positivgrenze: `/tmp/x.log` und andere absolute Pfade außerhalb des Projekts werden weiter akzeptiert.

### Technische Festlegungen

- **Hauptsitzung und Subagent-Worktrees:** Eine Hauptrepo-Sitzung kann Belege aus Subagent-Worktrees nicht mehr registrieren. Das ist gewollt (Issue #516): dort ist jeder Worktree fremd.
- **`CLAUDE_PROJECT_DIR` vs. `cwd`:** Der Widerspruch (Wurzel aus Umgebungsvariable gegen Arbeitsordner) bleibt unverändert; die Helfer nutzen dieselben Wurzel-Funktionen wie heute.
- **Variante C (`git worktree list`)** verworfen: ein Subprozess je Prüfung, Fehlerfall entweder fail-open oder blockierend, nicht patchbar in Tests.

## Expected Behavior

- **Input:** ein registrierter Artefakt- oder Briefing-Pfad (relativ oder absolut) aus einer Hauptrepo- oder Worktree-Sitzung
- **Output:** Pfade im eigenen Worktree, im Hauptrepo (außerhalb fremder Worktrees) und in Worktrees außerhalb des Hauptrepos werden wie bisher akzeptiert; Pfade in fremden Worktrees werden abgelehnt (bei workflow und adversary_dialog mit der bisherigen Meldung „außerhalb des Projekts“, bei tdd_enforcement mit der bisherigen Ablehnung des Artefakts)
- **Side effects:** keine; bei Ablehnung bleibt der State byte-identisch

## Known Limitations

- Variante B erkennt Worktrees nur an einer vorhandenen `.git`-Datei; ein Worktree ohne diese Datei wird nur über Variante A (Pfad unter `.claude/worktrees/`) erfasst. Fremde Worktrees außerhalb von `<main>/.claude/worktrees/` und ohne `.git`-Datei sind nicht erkennbar (ohne `.git` auch kein Worktree).
- Pfade in fremden Worktrees, die außerhalb von `main` liegen, werden von der Fremd-Prüfung nicht erfasst; sie fallen bei workflow/adversary_dialog durch die Positivgrenze, bei tdd_enforcement weiter durch (siehe Out of Scope).
- `tdd_enforcement` bleibt für absolute Pfade ohne Positivgrenze (Folge-Issue).

## Definition of Done

Fertig ist diese Änderung, wenn:

- [ ] Jede Acceptance Criterion unten ist durch einen automatischen Test belegt
- [ ] Eine Worktree-Sitzung kann keinen Beleg (GREEN-Log, Dialog-Artefakt, Briefing, RED-Artefakt) aus dem Worktree einer anderen Sitzung mehr registrieren; der eigene Worktree funktioniert weiter wie vorher
- [ ] Die Worktree-zuerst-Auflösung steht an einer Stelle in `hook_utils`
- [ ] Keine bestehende Funktion ist dabei kaputtgegangen (Regressionslauf `pytest tests/` grün)

## Acceptance Criteria

Testaufbau: echtes `tmp_path`; Hauptrepo `main` mit `.git`-Ordner; Worktrees `main/.claude/worktrees/wt` (eigener) und `main/.claude/worktrees/other` (fremder), jeweils mit `.git`-Datei (`gitdir: <main>/.git/worktrees/<n>`); `_find_worktree_root` per `monkeypatch` bzw. `cwd` gesetzt.

- **AC-1:** Given ein eigener Worktree `wt` und eine Datei darin / When `inside_own_roots` für den relativ aufgelösten und den absoluten Pfad läuft / Then ist das Ergebnis jeweils wahr
  - Test: tests/test_worktree_boundary_516.py::test_own_worktree_allowed_relative_and_absolute

- **AC-2:** Given eine Datei im fremden Worktree `other` / When `inside_own_roots` bzw. `is_foreign_worktree_path` für (a) einen relativen Pfad mit `..` aus `wt`, (b) den absoluten Pfad läuft / Then ist die Datei jeweils fremd bzw. nicht erlaubt
  - Test: tests/test_worktree_boundary_516.py::test_foreign_worktree_rejected_relative_and_absolute

- **AC-3:** Given ein Symlink im eigenen Worktree oder im Hauptrepo, der auf eine Datei im fremden Worktree zeigt / When `inside_own_roots` läuft / Then ist das Ergebnis falsch (Auflösung vor Prüfung)
  - Test: tests/test_worktree_boundary_516.py::test_symlink_into_foreign_worktree_rejected

- **AC-4:** Given eine Hauptrepo-Sitzung (`wt is None`) und Dateien unter `main/.claude/worktrees/wt` und `…/other` / When `is_foreign_worktree_path` läuft / Then sind beide fremd
  - Test: tests/test_worktree_boundary_516.py::test_main_session_every_worktree_is_foreign

- **AC-5:** Given eine Datei im Hauptrepo außerhalb von `.claude/worktrees/` / When `inside_own_roots` in Worktree- und in Hauptrepo-Sitzung läuft / Then ist das Ergebnis jeweils wahr
  - Test: tests/test_worktree_boundary_516.py::test_main_repo_file_allowed

- **AC-6:** Given ein Worktree außerhalb des Hauptrepos (Geschwister-Ordner von `main`) als eigener Worktree und eine Datei darin / When `inside_own_roots` läuft / Then ist das Ergebnis wahr
  - Test: tests/test_worktree_boundary_516.py::test_worktree_outside_main_allowed

- **AC-7:** Given ein Ordner unter `main` mit `.git`-Datei, deren `gitdir:` nach `<main>/.git/modules/…` zeigt (Submodul), und eine Datei darin / When `is_foreign_worktree_path` läuft / Then ist das Ergebnis falsch und `inside_own_roots` wahr
  - Test: tests/test_worktree_boundary_516.py::test_submodule_is_not_a_worktree

- **AC-8:** Given ein nicht existierender Pfad `main/.claude/worktrees/other/docs/artifacts/x/green.log` (auch der Ordner `other` fehlt) / When `is_foreign_worktree_path` und `inside_own_roots` laufen / Then ist der Pfad fremd bzw. nicht erlaubt (Variante A)
  - Test: tests/test_worktree_boundary_516.py::test_nonexistent_path_under_foreign_worktree_rejected

- **AC-9:** Given eine Worktree-Sitzung in `wt` und das GREEN-Log nur im fremden Worktree, registriert (a) relativ per `..`, (b) absolut / When `workflow.py auto-green` läuft / Then `AUTO_GREEN=human` mit dem bisherigen Grund „GREEN-Artefakt fehlt, ist keine regulaere Datei oder liegt ausserhalb des Projekts“ und State byte-identisch
  - Test: tests/test_worktree_boundary_516.py::test_green_artifact_in_foreign_worktree_gives_human

- **AC-10:** Given ein Briefing-Pfad im fremden Worktree / When `set-briefing` bzw. `_briefing_path_inside_project` läuft / Then wird der Pfad mit der bisherigen Meldung abgelehnt; ein Briefing im eigenen Worktree und im Hauptrepo wird weiter akzeptiert
  - Test: tests/test_worktree_boundary_516.py::test_briefing_in_foreign_worktree_rejected

- **AC-11:** Given ein Dialog-Artefakt im fremden Worktree / When `adversary_dialog._outside_roots` bzw. `check_dialog_evidence` läuft / Then gilt der Pfad als außerhalb mit der bisherigen Meldung; ein Artefakt im eigenen Worktree und im Hauptrepo wird weiter akzeptiert
  - Test: tests/test_worktree_boundary_516.py::test_dialog_artifact_in_foreign_worktree_rejected

- **AC-12:** Given `tdd_enforcement._validate_artifact` mit `project_root = main` und (a) ein relativer Pfad mit `..` in den fremden Worktree, (b) der absolute Pfad dorthin / When die Prüfung läuft / Then wird das Artefakt abgelehnt
  - Test: tests/test_worktree_boundary_516.py::test_red_artifact_in_foreign_worktree_rejected

- **AC-13:** Given ein RED-Log `/tmp/…/x.log` (absolut, außerhalb von Worktree und Hauptrepo) / When `tdd_enforcement._validate_artifact` läuft / Then wird es wie bisher akzeptiert (keine Positivgrenze)
  - Test: tests/test_worktree_boundary_516.py::test_red_artifact_absolute_tmp_still_accepted

- **AC-14:** Given die Patch-Punkte `hook_utils._find_worktree_root` und `workflow._worktree_root_if_any` / When ein Test sie per `monkeypatch` ersetzt / Then wirkt die Ersetzung auf die neuen Helfer und auf alle drei Gates
  - Test: tests/test_worktree_boundary_516.py::test_patch_points_still_effective

- **AC-15:** Given die bestehenden Tests zu #509, #1478 und zum Adversary-Dialog / When sie laufen / Then bleiben sie ohne Änderung grün
  - Test: tests/test_auto_green_worktree_509.py, tests/test_tdd_enforcement_worktree_artifact_path_1478.py, tests/test_adversary_dialog_verdict.py, tests/test_adversary_dialog_parse.py, tests/test_adversary_dialog_hash_binding_131.py (unverändert, Regressionslauf)

- **AC-16:** Given `.claude-plugin/plugin.json` und `CHANGELOG.md` / When gelesen / Then steht die Version `4.31.1` in `plugin.json` und der oberste Versionsabschnitt des CHANGELOG nennt `#516`
  - Test: tests/test_worktree_boundary_516.py::test_version_and_changelog_mention_516

## Test Plan

Automatische Tests (jeweils an eine AC oben gebunden):

- `pytest tests/test_worktree_boundary_516.py` (rot vor der Umsetzung, grün danach)
- `pytest tests/test_auto_green_worktree_509.py tests/test_auto_green_471.py tests/test_tdd_enforcement_worktree_artifact_path_1478.py tests/test_adversary_dialog_verdict.py tests/test_adversary_dialog_parse.py tests/test_adversary_dialog_hash_binding_131.py`
- Regressionslauf: `pytest tests/`
- `python3 -m py_compile core/hooks/hook_utils.py core/hooks/workflow.py core/hooks/adversary_dialog.py core/hooks/tdd_enforcement.py`

Reihenfolge: RED-Tests (Helfer und je ein Fall pro Gate), Helfer, workflow, adversary_dialog, tdd_enforcement, volle Suite, Adversary (mindestens 2 Runden wegen Hochrisiko-Gates).

## Architektur-Entscheidung (ADR)

- **ADR-Nr.:** keine
- **Rationale:** Fehlerkorrektur einer Grenzprüfung plus Zusammenführung bestehender Auflösungslogik in `hook_utils`; keine neue Gate-Wirkung außer der Verschärfung gegen fremde Worktrees, kein neues State-Feld, reversibel durch Rückbau der Helfer. Verworfen: `git worktree list` (Subprozess je Prüfung, fail-open oder blockierend, nicht patchbar) und eine Positivgrenze in `tdd_enforcement` (bricht `/tmp`-Belege, eigenes Folge-Issue).

## Changelog

- 2026-12-02: Initial spec created
