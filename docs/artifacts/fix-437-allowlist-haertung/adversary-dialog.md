# Adversary Dialog — fix-437-allowlist-haertung
Spec: docs/specs/fix-437-allowlist-haertung.md
Datum: 2026-12-05 13:09

## Checkliste
- [x] **Input:** Dateipfad (absolut oder relativ) aus dem Tool-Aufruf.
- [x] **Output:** `is_hook_always_allowed` liefert für relative Pfade über einen Symlink dasselbe Ergebnis wie für den absoluten Pfad; `.gitignore` zählt nur als vollständiger Dateiname.
- [x] **Side effects:** Keine. Edits, die bisher fälschlich frei waren, laufen jetzt durch das TDD-Gate (gewollte Verschärfung).
- [x] **AC-1:** Given `docs/lnk -> ../src` / When `is_hook_always_allowed("docs/lnk/x.py")` (relativ) geprüft wird / Then ist das Ergebnis `False` und identisch mit dem des absoluten Pfads (relativ = absolut)
- [x] **AC-2:** Given `docs/lnk2` zeigt auf einen Ordner unter `docs` / When ein relativer Pfad darüber geprüft wird / Then bleibt er frei (`True`)
- [x] **AC-3:** Given `src/x.gitignore.py`, `src/.gitignore.py` und `x.gitignore` / When geprüft / Then ist das Ergebnis jeweils `False`
- [x] **AC-4:** Given `.gitignore` und `sub/.gitignore` / When geprüft / Then ist das Ergebnis jeweils `True`
- [x] **AC-5:** Given die lexikalischen Ausbruch- und NUL-Byte-Fälle aus #409/#411 / When `tests/test_always_allowed_worktree_409.py` läuft / Then bleiben alle Tests grün
- [x] **AC-6:** Given Workflow in phase6 ohne RED-Artefakt / When `tdd_enforcement.py` einen Edit an `docs/lnk/x.py` (relativ, Symlink auf Code) bekommt / Then blockt das Gate
- [x] **AC-7:** Given die Auslieferung / When CHANGELOG und Plugin-Version geprüft werden / Then enthält CHANGELOG einen Eintrag zu #437 und `.claude-plugin/plugin.json` steht auf 4.32.5

## Dialog

### Runde 1
**Adversary:** Belege je Punkt. Tests: tests/test_allowlist_haertung_437.py + tests/test_always_allowed_worktree_409.py = 26 passed. Gesamtsuite: 499+ passed, einzig test_arbeitszeit_628::test_fail_open_und_rueckfall (bekannte Umgebung, kein Befund).

Confirmation:
  AC: AC-1
  Code reference: core/hooks/hook_utils.py:2228
  Evidence: Probe: docs/lnk->../src, "docs/lnk/x.py" relativ False, absolut False (resolve gegen cwd, Zeile 2174-2187).
  Status: CONFIRMED

Confirmation:
  AC: AC-2
  Code reference: core/hooks/hook_utils.py:2174
  Evidence: Probe: docs/lnk2->sub relativ True.
  Status: CONFIRMED

Confirmation:
  AC: AC-3
  Code reference: core/hooks/hook_utils.py:2156
  Evidence: Regex `(^|/)\.gitignore$`; Probe src/.gitignore.py False; Tests x.gitignore.py/x.gitignore False.
  Status: CONFIRMED

Confirmation:
  AC: AC-4
  Code reference: core/hooks/hook_utils.py:2156
  Evidence: .gitignore und sub/.gitignore True (Test grün).
  Status: CONFIRMED

Confirmation:
  AC: AC-5
  Code reference: core/hooks/hook_utils.py:2217
  Evidence: NUL/Ausbruch-Rueckgaben "" bleiben vor dem neuen Aufloesen (Zeile 2225-2228); 409-Tests grün.
  Status: CONFIRMED

Confirmation:
  AC: AC-6
  Code reference: core/hooks/hook_utils.py:2237
  Evidence: tdd_enforcement.py:312 ruft is_hook_always_allowed; Subprozess-Test in test_allowlist_haertung_437 grün (Block).
  Status: CONFIRMED

Confirmation:
  AC: AC-7
  Code reference: core/hooks/hook_utils.py:2237
  Evidence: CHANGELOG.md Zeile 12 "Immer-erlaubt-Liste gehärtet (#437)"; plugin.json version 4.32.5.
  Status: CONFIRMED

**Implementierer:** n/a (Isolation).

### Runde 2
**Adversary:** Edge Cases per Probe-Skript (Scratchpad probe.py): Symlink-Schleife docs/loop, defekter Link docs/dead, Link nach außerhalb docs/ext: relativ == absolut (alle True, lexikalischer Rückfall bzw. "außerhalb = frei", wie absolut). Umgekehrter Link src/lnk->../docs: True, relativ == absolut. "." und "" -> False. Backslashes docs\lnk\x.py -> False. cwd=docs: "lnk/x.py" False; cwd=src "x.py" False; cwd=src "../docs/lnk/x.py" False. Worktree-Präfix .claude/worktrees/w1/docs/lnk/x.py (cwd Haupt oder Worktree) False. cwd außerhalb aller Wurzeln: lexikalisches Ergebnis (docs/lnk/x.py True, src/x.py False) – konsistent mit Spec (Fail-Rückfall), kein Befund.
Beobachtung (LOW, kein Befund): relative Pfade werden jetzt gegen cwd statt gegen die Wurzel beurteilt (cwd=docs, "x.py" -> True); das ist korrekter als zuvor.
**Implementierer:** n/a

## Herkunft der Vorbedingungen

kein Sprachprofil konfiguriert (`precondition_origins.default_lang`)

## Verdict

═══════════════════════════════════════
VERDICT: VERIFIED
═══════════════════════════════════════

## Geprüfte Dateien

- sha256:8020a1215efc40cb25fa4b73d53457f118755e2ddb9612a88b4a0eaf951f75b1  core/hooks/hook_utils.py

## Prüfbasis

- base: 87bd21082b4e1659d460f8faec09e0688d2ced92
- blob:02b9eba209ce6fafcab5d80ca274df1f66758864  core/hooks/hook_utils.py
- fp:ca658df627b532094db5c1f59418af37b86279d427025d1b5fbd28064eadeb70  core/hooks/hook_utils.py

## Geprüfte Dateien

- sha256:8020a1215efc40cb25fa4b73d53457f118755e2ddb9612a88b4a0eaf951f75b1  core/hooks/hook_utils.py

## Prüfbasis

- base: 87bd21082b4e1659d460f8faec09e0688d2ced92
- blob:02b9eba209ce6fafcab5d80ca274df1f66758864  core/hooks/hook_utils.py
- fp:ca658df627b532094db5c1f59418af37b86279d427025d1b5fbd28064eadeb70  core/hooks/hook_utils.py
