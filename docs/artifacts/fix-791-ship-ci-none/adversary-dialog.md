# Adversary Dialog — fix-791-ship-ci-none
Spec: docs/specs/fast/fix-791-ship-ci-none.md
Datum: 2026-12-09 10:46

## Checkliste
- [x] **AC-1:** Leerer Rollup nach Ablauf der Wartezeit und ein vorhandener Workflow-Lauf für den Branch: `wait_ci` gibt nicht `none` zurück, sondern wartet weiter und endet mit `timeout`.
- [x] **AC-2:** Leerer Rollup nach Ablauf der Wartezeit und kein Workflow-Lauf für den Branch: `wait_ci` gibt `none` zurück (Repo ohne Pipeline, Verhalten unverändert).
- [x] **AC-3:** Schlägt die Lauf-Abfrage fehl oder liefert unlesbare Ausgabe, wird nicht als `none` akzeptiert (sicher statt ungeprüft), Ergebnis `timeout`.
- [x] **AC-4:** Registriert sich der Lauf während des Wartens (Rollup wird `green`/`red`), liefert `wait_ci` dieses Ergebnis; `main()` merged bei `timeout` weiterhin nicht (`MERGED=no`).

## Dialog

### Runde 1
**Adversary:** Testlauf `pytest tests/test_ship_*.py -q`: 45 passed, 2 xfailed, 0 failed. Edge-Cases durch Codelesen: JSON dict/null (kein list) -> `_branch_has_runs` True -> kein none; headRefName fehlt/leer oder erster pr_view fehlgeschlagen (view={}) -> True; nur `[]` liefert False. Bumps: 24 Dateien, ausserhalb ship.py/CHANGELOG nur Versionszeilen 4.48.27 -> 4.48.28.
**Implementierer:** keine Rueckfrage.

Confirmation:
  AC: AC-1
  Code reference: scripts/ship.py:384
  Evidence: none nur bei `not _branch_has_runs`; sonst Schleife bis timeout (Zeile 387); Test test_ac1 in tests/test_ship_ci_none_791.py:62
  Status: CONFIRMED

Confirmation:
  AC: AC-2
  Code reference: scripts/ship.py:372
  Evidence: leere Liste -> False -> none; tests/test_ship_ci_none_791.py:68
  Status: CONFIRMED

Confirmation:
  AC: AC-3
  Code reference: scripts/ship.py:365
  Evidence: returncode!=0, JSONDecodeError, Nicht-Liste, fehlender Branch -> True -> timeout; tests/test_ship_ci_none_791.py:76
  Status: CONFIRMED

Confirmation:
  AC: AC-4
  Code reference: scripts/ship.py:512
  Evidence: green/red wird vor none-Pruefung (Zeile 382) zurueckgegeben; main() setzt bei state nicht in {green,none} MERGED=no und return 1; Test tests/test_ship_ci_none_791.py:82 (main-Pfad selbst nicht direkt getestet, aber Code eindeutig)
  Status: CONFIRMED

Confirmation:
  AC: Nebenwirkungen (Version)
  Code reference: .claude-plugin/plugin.json:3
  Evidence: nur Versionsbump
  Status: CONFIRMED

### Runde 2
**Adversary:**
**Implementierer:**

## Herkunft der Vorbedingungen

kein Sprachprofil konfiguriert (`precondition_origins.default_lang`)

## Verdict

VERDICT: VERIFIED

## Geprüfte Dateien

- sha256:976f526561410dd1f2165f52a78aab0b7fcb4f696aa63dab537a4cb7e33a7175  .claude-plugin/plugin.json
- sha256:4064cd287e1cf2776988aebe3b845010a77e52b8477975d0f60a6f743e4ea879  scripts/ship.py

## Prüfbasis

- base: 3d79290d370f9e33dfb531c959ad316bb124779f
- blob:6ad73c5cedc31262df70073c8f7e3ce3ae2ec9f2  .claude-plugin/plugin.json
- blob:6f18b93e0782a78fc494954f376c34a438b48ec1  scripts/ship.py
- fp:e3d66a36901da6c9d5ddad2e528efe5e25b601cef8b87957929bd2ac29f78c75  .claude-plugin/plugin.json
- fp:0773a6a788aad585011b14f50b2bde3ea063cbb35c05310d96c33aaff06fe974  scripts/ship.py
