# Kontext: fix-437-allowlist-haertung

## Request Summary

Issue #437 (Epic #429): zwei LOW-Restbefunde aus der Adversary-Prüfung zu #411, beide Bestand aus #409.

1. **Relative Symlinks:** `_relative_for_allowlist` löst nur absolute Pfade per `resolve()` auf.
   Relativer Pfad `docs/lnk/x.py` mit `docs/lnk -> ../src` gilt als frei (lexikalisch `docs/`),
   absolut (`<proj>/docs/lnk/x.py` → `src/x.py`) wäre er geprüft. Gleicher Zielpfad, zwei Urteile.
2. **`\.gitignore` unverankert** in `_HOOK_ALWAYS_ALLOWED`: `src/x.gitignore.py` matcht per `search()`
   und gilt als frei. Soll: `(^|/)\.gitignore$`.

## Related Files

| Datei | Rolle |
|-------|-------|
| `core/hooks/hook_utils.py:2155` | `_HOOK_ALWAYS_ALLOWED` (Regex) |
| `core/hooks/hook_utils.py:2174` | `_relative_for_allowlist` (Pfad → relativ zur Wurzel) |
| `core/hooks/hook_utils.py:2217` | `is_hook_always_allowed` (öffentlicher Helfer) |
| `core/hooks/tdd_enforcement.py:312` | Aufrufer 1 (TDD-Gate) |
| `core/hooks/post_implementation_gate.py:165` | Aufrufer 2 (Post-Implementation-Gate) |
| `tests/test_always_allowed_worktree_409.py` | bestehende Tests #409/#411 (AC-1..AC-8, #411 AC-1..AC-5) |
| `docs/specs/fix-409-worktree-always-allowed.md`, `docs/specs/fix-411-allowlist-pfade.md` | Vorgänger-Specs (nicht anfassen, CI-Spec-Gate) |

## Existing Patterns

- Absolute Pfade: `Path.resolve()` (folgt Symlinks), dann gegen längste Wurzel (`_hook_candidate_roots`) relativieren;
  außerhalb aller Wurzeln → `None` (= frei, wie edit_gate #80).
- Relative Pfade: rein lexikalisch (`posixpath.normpath`), Ausbruch nach oben / NUL-Byte → `""` (= nicht frei).
- Danach werden `.claude/worktrees/<n>/`-Präfixe abgeschnitten (auch verschachtelt).
- Tests patchen `_find_worktree_root` / `find_project_root` und `chdir` ins Projekt.

## Analyse / Ansatz

**Befund 1:** Nach der lexikalischen Prüfung (Escape-/NUL-Prüfung bleibt unverändert und zuerst) den relativen Pfad
zusätzlich gegen das aktuelle Arbeitsverzeichnis auflösen (`(Path.cwd() / raw).resolve()`). Liegt das aufgelöste
Ziel in einer Wurzel, wird dessen relativer Pfad bewertet (wie im absoluten Zweig). Liegt es außerhalb aller Wurzeln
oder schlägt die Auflösung fehl, bleibt das lexikalische Ergebnis (verhält sich dann wie bisher; der absolute Zweig
würde dort ebenfalls frei geben). Keine Wurzel ermittelbar → lexikalisches Ergebnis wie bisher.
Damit gilt: Ein relativer Pfad, der über einen Symlink auf Code zeigt, wird geprüft.

Warum cwd als Basis: Claude Code löst relative `file_path`-Werte gegen das Arbeitsverzeichnis auf; die Hooks laufen
im selben Arbeitsverzeichnis (#165). Ohne Symlinks ändert die Auflösung nichts (gleicher relativer Pfad).

**Befund 2:** Regex-Alternative `\.gitignore` → `(^|/)\.gitignore$`. `.gitignore` und `sub/.gitignore` bleiben frei,
`src/x.gitignore.py`, `src/.gitignore.py`, `x.gitignore` nicht mehr.

## Dependencies / Dependents

- Nur `hook_utils.py` ändert sich; beide Gates nutzen den gemeinsamen Helfer (Test `test_beide_gates_nutzen_gemeinsamen_helfer`).
- edit_gate hat eigene Listen (`ALWAYS_ALLOWED_PATTERNS`), nicht Teil dieses Issues.

## Risks

- Verschärfung: Edits, die bisher fälschlich frei waren, laufen jetzt durchs TDD-Gate. Gewollt.
- Risiko-Stufe hoch (Hook-Code) → Adversary mit ≥2 Dialogrunden.
- cwd außerhalb des Projekts bei relativem Pfad: Auflösung landet außerhalb der Wurzeln → lexikalisches Ergebnis wie bisher.

## Analysis

**Type:** Bugfix (Härtung eines Gate-Helfers), beide Befunde reproduziert (2026-12-05):
`docs/lnk/x.py` relativ → frei, absolut → geprüft; `src/x.gitignore.py` → frei.

**Affected Files (Change Type):**
- `core/hooks/hook_utils.py` — MODIFY (`_HOOK_ALWAYS_ALLOWED` verankern, `_relative_for_allowlist` relativen Zweig um Symlink-Auflösung ergänzen), ~15 LoC
- `tests/test_allowlist_haertung_437.py` — CREATE (RED-Tests)
- `CHANGELOG.md`, `.claude-plugin/plugin.json` — Versions-Bump (Patch)

**Scope/Risk:** 1 Code-Datei, Verschärfung eines Gate-Helfers; Risiko-Stufe hoch (Hook-Code) → Adversary ≥2 Runden.

**Technical Approach:** siehe „Analyse / Ansatz“ oben. Reihenfolge im relativen Zweig:
NUL-Prüfung → lexikalische Normalisierung + Ausbruch-Prüfung (unverändert) → zusätzlich `(cwd/raw).resolve()`;
liegt das Ziel in einer Wurzel, dessen relativer Pfad (normalisiert) ersetzt den lexikalischen. Danach Worktree-Präfix abschneiden wie bisher.

**Dependencies:** tdd_enforcement, post_implementation_gate (gemeinsamer Helfer). Bestehende Tests #409/#411 müssen grün bleiben.

**Open Questions:** keine.
