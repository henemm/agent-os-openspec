---
entity_id: fix-437-allowlist-haertung
type: bugfix
created: 2026-12-05
updated: 2026-12-05
status: draft
version: "1.0"
workflow: fix-437-allowlist-haertung
tags: [hooks, gate, allowlist, sicherheit]
---

# Immer-erlaubt-Liste: Symlinks in relativen Pfaden und verankertes .gitignore (#437)

## Approval

- [ ] Approved

## Purpose

Die „immer erlaubt“-Liste von `tdd_enforcement` und `post_implementation_gate` entscheidet, welche Dateien ohne Phasen- und TDD-Prüfung bearbeitet werden dürfen. Zwei Restbefunde aus der Adversary-Prüfung zu #411 (Bestand aus #409) lassen Code-Dateien unbemerkt durch: ein relativer Pfad über einen Symlink wird anders beurteilt als derselbe Pfad absolut, und das Muster `.gitignore` greift auch mitten in einem Dateinamen. Beide Lücken werden geschlossen, ohne harmlose Pfade zu verändern.

## Source

- **File:** `core/hooks/hook_utils.py`
- **Identifier:** `_HOOK_ALWAYS_ALLOWED` und `_relative_for_allowlist` (Aufrufer `is_hook_always_allowed`; genutzt von `tdd_enforcement.py:312` und `post_implementation_gate.py:165`)

## Dependencies

| Entity | Type | Purpose |
|--------|------|---------|
| `_hook_candidate_roots` | function | Wurzel-Ermittlung (unverändert); liefert die Wurzeln, gegen die das aufgelöste Ziel relativiert wird |
| `pathlib.Path` | stdlib | `Path.cwd()`, `resolve()`, `is_relative_to` für die Symlink-Auflösung |
| `posixpath` | stdlib | Normalisierung des relativen Pfads (bereits importiert) |
| `tdd_enforcement`, `post_implementation_gate` | hooks | Aufrufer des gemeinsamen Helfers, bleiben unverändert |
| `tests/test_always_allowed_worktree_409.py` | tests | Bestehende Tests #409/#411, müssen grün bleiben |

## Scope

### Affected Files

| File | Change Type | Description |
|------|-------------|-------------|
| core/hooks/hook_utils.py | MODIFY | Regex verankern; relativen Zweig um Symlink-Auflösung ergänzen |
| tests/test_allowlist_haertung_437.py | CREATE | Neue Tests (RED vor der Umsetzung) |
| CHANGELOG.md | MODIFY | Eintrag zu #437 |
| .claude-plugin/plugin.json | MODIFY | Patch-Version 4.32.4 auf 4.32.5 |

### Estimated Changes

- Files: 4
- LoC: +~15/-~1 Code, +~90 Tests

Nicht im Scope: `edit_gate.py` (eigene Listen), `bash_gate.py`, die Vorgänger-Specs #409 und #411 (CI-Spec-Gate, nicht anfassen).

## Implementation Details

**Befund 1, relative Symlinks.** Heute werden nur absolute Pfade per `resolve()` aufgelöst. Der relative Pfad `docs/lnk/x.py` mit `docs/lnk -> ../src` gilt lexikalisch als `docs/...` und damit als frei; absolut (`<proj>/docs/lnk/x.py`) würde er auf `src/x.py` zeigen und geprüft. Gleicher Zielpfad, zwei Urteile.

Neue Reihenfolge im relativen Zweig von `_relative_for_allowlist`:

1. NUL-Byte-Prüfung (unverändert, liefert `""`).
2. Lexikalische Normalisierung mit `posixpath.normpath` und Ausbruch-Prüfung (unverändert, liefert `""`).
3. Neu: `(Path.cwd() / raw).resolve()` bilden. Liegt das Ziel in einer Wurzel aus `_hook_candidate_roots` (`is_relative_to`, längste Wurzel zuerst), ersetzt dessen relativer Pfad (POSIX, normalisiert) das lexikalische Ergebnis. Liegt es außerhalb aller Wurzeln, ist keine Wurzel ermittelbar oder schlägt die Auflösung fehl (`OSError`, `RuntimeError`, `ValueError`), bleibt das lexikalische Ergebnis wie bisher.
4. Worktree-Präfix `.claude/worktrees/<n>/` wie bisher in Schleife abschneiden.

Warum `cwd` als Basis: Claude Code löst relative `file_path`-Werte gegen das Arbeitsverzeichnis auf, und die Hooks laufen im selben Arbeitsverzeichnis (#165). Ohne Symlinks ändert die Auflösung nichts (gleicher relativer Pfad). Die lexikalische Ausbruch- und NUL-Regel bleibt unverändert und kommt vor der Auflösung.

**Befund 2, `.gitignore`.** In `_HOOK_ALWAYS_ALLOWED` wird die Alternative `\.gitignore` zu `(^|/)\.gitignore$`. `.gitignore` und `sub/.gitignore` bleiben frei; `src/x.gitignore.py`, `src/.gitignore.py` und `x.gitignore` sind nicht mehr frei.

Die Docstrings von `_relative_for_allowlist` und `is_hook_always_allowed` werden entsprechend angepasst.

## Expected Behavior

- **Input:** Dateipfad (absolut oder relativ) aus dem Tool-Aufruf.
- **Output:** `is_hook_always_allowed` liefert für relative Pfade über einen Symlink dasselbe Ergebnis wie für den absoluten Pfad; `.gitignore` zählt nur als vollständiger Dateiname.
- **Side effects:** Keine. Edits, die bisher fälschlich frei waren, laufen jetzt durch das TDD-Gate (gewollte Verschärfung).

## Known Limitations

- Symlinks, die aus dem Projekt hinaus zeigen, gelten weiter als „außerhalb, frei“ (wie im absoluten Zweig und bei edit_gate #80).
- Liegt das Arbeitsverzeichnis außerhalb des Projekts, bleibt das lexikalische Ergebnis wie bisher.
- Die Liste bleibt bewusst nicht an `edit_gate` angeglichen.

## Test Plan

### Automated Tests (TDD RED)

Neue Datei `tests/test_allowlist_haertung_437.py`; die Tests patchen `_find_worktree_root` und `find_project_root` und wechseln per `chdir` ins Projekt (wie in den #409-Tests):

- [ ] Test 1: GIVEN `docs/lnk -> ../src` im Projekt und Arbeitsverzeichnis im Projekt WHEN `is_hook_always_allowed("docs/lnk/x.py")` THEN `False`, und gleich dem Ergebnis für den absoluten Pfad
- [ ] Test 2: GIVEN `docs/lnk2 -> ../docs/sub` (Ziel liegt unter docs) WHEN `is_hook_always_allowed("docs/lnk2/a.txt")` THEN `True`
- [ ] Test 3: GIVEN die Pfade `src/x.gitignore.py`, `src/.gitignore.py`, `x.gitignore` WHEN geprüft THEN jeweils `False`
- [ ] Test 4: GIVEN die Pfade `.gitignore` und `sub/.gitignore` WHEN geprüft THEN jeweils `True`
- [ ] Test 5: GIVEN ein Symlink, dessen Ziel außerhalb aller Wurzeln liegt WHEN der relative Pfad geprüft wird THEN bleibt das lexikalische Ergebnis (kein Absturz)
- [ ] Test 6: GIVEN die Gate-Ende-zu-Ende-Lage (Workflow in phase6 ohne RED-Artefakt, `docs/lnk -> ../src`) WHEN `tdd_enforcement.py` als Subprozess einen Edit an `docs/lnk/x.py` (relativ) bekommt THEN blockt es (Exit 2)
- [ ] Test 7: GIVEN die bestehenden Tests in `tests/test_always_allowed_worktree_409.py` WHEN sie laufen THEN bleiben alle grün (Ausbruch- und NUL-Regeln unverändert)

Regressionslauf: `pytest tests/` (Gate-Tests).

## Definition of Done

Fertig ist diese Änderung, wenn:

- [ ] AC-1 bis AC-7 durch die automatischen Tests in `tests/test_allowlist_haertung_437.py` belegt und grün sind
- [ ] Der Regressionslauf `pytest tests/` grün ist (insbesondere `tests/test_always_allowed_worktree_409.py`)
- [ ] Ein relativer Pfad über einen Symlink auf Code im TDD-Gate genauso geprüft wird wie der absolute Pfad
- [ ] Version 4.32.5 veröffentlicht ist

## Acceptance Criteria

- **AC-1:** Given `docs/lnk -> ../src` / When `is_hook_always_allowed("docs/lnk/x.py")` (relativ) geprüft wird / Then ist das Ergebnis `False` und identisch mit dem des absoluten Pfads (relativ = absolut)
  - Test: tests/test_allowlist_haertung_437.py::test_relativer_symlink_auf_code_ist_nicht_frei
- **AC-2:** Given `docs/lnk2` zeigt auf einen Ordner unter `docs` / When ein relativer Pfad darüber geprüft wird / Then bleibt er frei (`True`)
  - Test: tests/test_allowlist_haertung_437.py::test_relativer_symlink_auf_docs_bleibt_frei
- **AC-3:** Given `src/x.gitignore.py`, `src/.gitignore.py` und `x.gitignore` / When geprüft / Then ist das Ergebnis jeweils `False`
  - Test: tests/test_allowlist_haertung_437.py::test_gitignore_mitten_im_namen_ist_nicht_frei
- **AC-4:** Given `.gitignore` und `sub/.gitignore` / When geprüft / Then ist das Ergebnis jeweils `True`
  - Test: tests/test_allowlist_haertung_437.py::test_echte_gitignore_bleibt_frei
- **AC-5:** Given die lexikalischen Ausbruch- und NUL-Byte-Fälle aus #409/#411 / When `tests/test_always_allowed_worktree_409.py` läuft / Then bleiben alle Tests grün
  - Test: tests/test_allowlist_haertung_437.py::test_bestehende_409_tests_bleiben_gruen
- **AC-6:** Given Workflow in phase6 ohne RED-Artefakt / When `tdd_enforcement.py` einen Edit an `docs/lnk/x.py` (relativ, Symlink auf Code) bekommt / Then blockt das Gate
  - Test: tests/test_allowlist_haertung_437.py::test_tdd_enforcement_blockt_relativen_symlink_subprocess
- **AC-7:** Given die Auslieferung / When CHANGELOG und Plugin-Version geprüft werden / Then enthält CHANGELOG einen Eintrag zu #437 und `.claude-plugin/plugin.json` steht auf 4.32.5
  - Test: tests/test_allowlist_haertung_437.py::test_changelog_und_version_437

## Architektur-Entscheidung (ADR)

- **ADR-Nr.:** keine
- **Rationale:** Lokale Härtung einer Hilfsfunktion nach dem Muster des absoluten Zweigs; Schnittstelle und Aufrufer bleiben gleich, keine neue Struktur- oder Technikentscheidung.

## Changelog

- 2026-12-05: Initial spec created
