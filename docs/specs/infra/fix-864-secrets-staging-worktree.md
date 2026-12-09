---
entity_id: fix-864-secrets-staging-worktree
type: bugfix
created: 2026-12-09
updated: 2026-12-09
status: draft
version: "1.0"
workflow: fix-864-secrets-staging-worktree
tags: [secrets-guard, bash-gate, worktree, staging]
---

# Secrets-Schutz: Staging-Schalter wirkt im Worktree (Issue #864)

## Approval

- [ ] Approved

## Purpose

In einer Worktree-Sitzung lässt sich der Schutz für `.env`-Dateien heute nicht öffnen: beide Gates (`secrets_guard.py`, `bash_gate.py`) suchen den Marker `.claude/staging` nur im Haupt-Ordner, den die Sitzung nicht beschreiben darf, und `export OPENSPEC_ENV=staging` im Bash-Tool erreicht die Hooks nie. Danach wirkt `touch .claude/staging` im Arbeitsordner der Sitzung (auch im Worktree) in beiden Gates, und die Sperrmeldungen nennen nur Wege, die wirklich wirken.

## Source

- **File:** `core/hooks/hook_utils.py`
- **Identifier:** `secrets_staging_active()` (neu), genutzt von `secrets_guard._is_staging()` und `bash_gate` Abschnitt 4

## Dependencies

| Entity | Type | Purpose |
|--------|------|---------|
| `hook_utils.find_project_root()` | function | Haupt-Ordner (Worktree aufgelöst); Marker dort wirkt weiter |
| `hook_utils.find_worktree_root()` | function | Arbeitsbaum der Sitzung aus dem CWD (#96/#155); neue Fundstelle des Markers |
| `hook_utils.find_main_repo_from_worktree()` | function | erkennt, ob `CLAUDE_PROJECT_DIR` ein Worktree ist |
| `core/hooks/secrets_guard.py` | hook | PreToolUse Bash+Read, nutzt die neue Funktion |
| `core/hooks/bash_gate.py` | hook | PreToolUse Bash, Abschnitt 4 Secrets, nutzt die neue Funktion |
| `tests/test_secrets_guard_worktree_292.py` | test | Vorlage (echter `git worktree add`, Hooks als Subprozess), bleibt grün |

## Scope

### Affected Files

| File | Change Type | Description |
|------|-------------|-------------|
| core/hooks/hook_utils.py | MODIFY | neue Funktion `secrets_staging_active()` und Meldungskonstante |
| core/hooks/secrets_guard.py | MODIFY | `_is_staging()` delegiert; Meldungen ohne `export`, Docstring |
| core/hooks/bash_gate.py | MODIFY | Abschnitt 4 nutzt `secrets_staging_active()`, Meldung angeglichen |
| setup.py, .gitignore | MODIFY | `.claude/staging` in `GITIGNORE_RUNTIME_ENTRIES` und in die eigene `.gitignore` (Marker nie versioniert) |
| tests/test_secrets_staging_worktree_864.py | CREATE | Verhaltens-Tests mit echtem Worktree |
| CHANGELOG.md, .claude-plugin/plugin.json, CLAUDE.md, README.md, skills, commands | MODIFY | Version 4.48.x (Patch) |

### Estimated Changes

- Files: 4 Quelldateien (+ .gitignore), 1 neuer Test, Versionsdateien
- LoC: Quelltext ca. +35/−10, Test ca. +120
- Risk Level: MEDIUM (Lockerung eines Schutzes, eng begrenzt; `always_blocked` unberührt)

## Implementation Details

- `secrets_staging_active() -> bool` in `hook_utils.py`, wirft nie (Fehler → False):
  1. `find_project_root()/.claude/staging` existiert → True (Verhalten wie bisher).
  2. `find_worktree_root()` nicht None und `<root>/.claude/staging` existiert → True.
  3. `CLAUDE_PROJECT_DIR` gesetzt und selbst ein Worktree (`find_main_repo_from_worktree` nicht None): Worktree-Wurzel (Ordner mit `.git`-Datei, aufwärts gesucht) mit `.claude/staging` → True.
  4. `OPENSPEC_ENV` (klein) in `staging`, `development`, `dev` → True.
  5. sonst False.
- Gesucht wird nur in diesen Wurzeln, nicht in beliebigen Unterordnern und nicht in fremden Worktrees.
- `secrets_guard._is_staging()` ruft `secrets_staging_active()`; `bash_gate` ersetzt `(_root / ".claude" / "staging").exists()` durch denselben Aufruf. Damit wirkt `OPENSPEC_ENV` jetzt auch im `bash_gate` (bisher Widerspruch zwischen den Gates).
- Meldungen (beide Gates, Bash und Read) nennen statt `export OPENSPEC_ENV=staging`:
  `Staging nur nach Freigabe des PO: touch .claude/staging im Arbeitsordner der Sitzung (im Worktree im Worktree-Ordner). OPENSPEC_ENV=staging wirkt nur, wenn es vor dem Start der Sitzung gesetzt war.`
- `secrets_guard._read_payload()` ruft beim Lesen von stdin `adopt_payload_cwd(data)` auf (wie `hook_utils.get_tool_input` für `bash_gate`, #384): in Worktree-Sitzungen der Desktop-App liegt der Prozess-CWD des Hooks nicht im Worktree, nur das Payload-Feld `cwd` folgt ihm. Ohne diesen Schritt fände `find_worktree_root()` den Marker dort nicht.
- `.claude/staging` kommt in `setup.py` `GITIGNORE_RUNTIME_ENTRIES` und in die `.gitignore` dieses Repos, damit ein Marker im Worktree nie versehentlich in den Zweig und von dort in den Haupt-Ordner wandert.
- `always_blocked` (Keys, credentials.json, .pem/.key) bleibt in jedem Fall gesperrt; Floor-Logik (#292) unverändert.

## Test Plan

### Automated Tests (TDD RED)

- [ ] Test 1: GIVEN Worktree mit `.claude/staging`, Haupt-Ordner ohne Marker WHEN `secrets_guard` prüft `cat .env` mit CWD im Worktree THEN Exit 0
- [ ] Test 2: GIVEN dasselbe WHEN `bash_gate` prüft `cat .env` THEN Exit 0
- [ ] Test 3: GIVEN Worktree mit Marker WHEN `secrets_guard` prüft Read auf `<wt>/.env` THEN Exit 0
- [ ] Test 4: GIVEN Worktree ohne Marker (Marker nur in einem anderen Worktree) WHEN beide Gates prüfen `cat .env` THEN Exit 2
- [ ] Test 5: GIVEN Worktree mit Marker WHEN beide Gates prüfen `cat id_rsa.pem` bzw. `credentials.json` THEN Exit 2 (always_blocked)
- [ ] Test 6: GIVEN Marker im Haupt-Ordner, Sitzung im Haupt-Ordner WHEN beide Gates prüfen `cat .env` THEN Exit 0 (Bestand)
- [ ] Test 7: GIVEN `OPENSPEC_ENV=staging` in der Hook-Umgebung, kein Marker WHEN `bash_gate` prüft `cat .env` THEN Exit 0
- [ ] Test 8: GIVEN kein Staging WHEN beide Gates blocken THEN Meldung enthält `touch .claude/staging` und `Arbeitsordner der Sitzung`, aber nicht `export OPENSPEC_ENV`
- [ ] Test 9: GIVEN `CLAUDE_PROJECT_DIR` = Worktree mit Marker, CWD = Unterordner des Worktrees WHEN `secrets_guard` prüft `cat .env` THEN Exit 0

- [ ] Test 10: GIVEN Prozess-CWD außerhalb des Worktrees, Payload-Feld `cwd` = Worktree mit Marker WHEN beide Gates prüfen `cat .env` THEN Exit 0
- [ ] Test 11: GIVEN `ensure_gitignore_entries` auf ein leeres Projekt WHEN ausgeführt THEN enthält `.gitignore` die Zeile `.claude/staging`

### Manual Tests

- [ ] Keine; Nachweis in echter Worktree-Sitzung nach Auslieferung automatisiert per Hook-Aufruf aus dem Plugin-Cache.

## Acceptance Criteria

- **AC-1:** Given eine Worktree-Sitzung mit `.claude/staging` im Worktree-Ordner / When ein Bash- oder Read-Zugriff auf `.env` geprüft wird / Then lassen beide Gates ihn durch.
- **AC-2:** Given kein Marker im eigenen Arbeitsordner oder Haupt-Ordner und kein `OPENSPEC_ENV` (auch wenn ein fremder Worktree einen Marker hat) / When `.env` gelesen werden soll / Then bleibt der Zugriff gesperrt.
- **AC-3:** Given Marker im Worktree / When Schlüssel oder Zugangsdateien aus `always_blocked` gelesen werden sollen / Then bleiben sie gesperrt.
- **AC-4:** Given kein Staging / When ein Gate sperrt / Then nennt die Meldung nur wirksame Wege (Marker im Arbeitsordner der Sitzung; Variable nur vor Sitzungsstart) und nie `export OPENSPEC_ENV=staging`.
- **AC-5:** Given Marker im Haupt-Ordner bzw. `OPENSPEC_ENV` in der Hook-Umgebung / When `.env` gelesen wird / Then lassen beide Gates es wie bisher durch; bestehende Secrets-Tests bleiben grün.

## Definition of Done

- [ ] Tests 1–11 zuerst rot, dann grün; gesamte Testsuite grün
- [ ] Adversary VERIFIED
- [ ] Nach Auslieferung: Nachweis mit den Hooks der veröffentlichten Version in einem echten Worktree
- [ ] CHANGELOG und Version erhöht, Issue #864 geschlossen

## Known Limitations

- Bestehende Projekte bekommen den `.gitignore`-Eintrag erst beim nächsten `setup.py`-Lauf.
- `OPENSPEC_ENV` lässt sich aus einer laufenden Sitzung nicht setzen; das ist Eigenschaft von Claude Code, nicht des Frameworks.

## Changelog

- 2026-12-09: Initial spec (Issue #864)
