---
entity_id: fix-711-whitelist-failopen
type: bugfix
created: 2026-12-02
updated: 2026-12-02
status: draft
version: "1.0"
workflow: fix-711-whitelist-failopen
tags: [bash-gate, whitelist, state-integrity, credentials, bugfix, security]
---

# bash_gate-Ausnahmeliste gibt unzerlegbare Kommandos nicht mehr frei (Issue #711)

## Approval

- [ ] Approved

## Purpose

Die Ausnahmeliste des Bash-Wächters (`_is_whitelisted`) ist ein Freigabepfad: Ein Treffer überspringt die State-Integrity-Prüfung (3b) und die Credential-Prüfung (4b). Kann der Lexer ein Kommando nicht zerlegen (etwa kaputte oder ANSI-C-Quotes wie `$'a\'b'`), genügte bisher irgendein Treffer bzw. ein reiner Teilstring-Vergleich, sodass `python3 workflow.py status && echo $'a\'b' > <STATE>` freigegeben wurde. Neu: Unzerlegbar heißt „nicht freigegeben“; die übrigen Prüfungen laufen wie bei jedem anderen nicht freigegebenen Kommando (Restlücke aus gregor_zwanzig#1489).

## Source

- **File:** `core/hooks/bash_gate.py`
- **Identifier:** `_is_whitelisted`, `_whitelist_matches`; folgt automatisch: `_protected_outside_whitelist`

## Dependencies

| Entity | Type | Purpose |
|--------|------|---------|
| `bash_gate._whitelist_matches` | function | Zweig `except ValueError: return entry in command` (Teilstring) wird zu `False` |
| `bash_gate._is_whitelisted` | function | Zweig `segments is None` (`any(...)`) wird zu `False` |
| `bash_gate._protected_outside_whitelist` | function | Ruft im unzerlegbaren Fall `_is_whitelisted`, folgt ohne Codeänderung; nur Docstring („fail-open“) wird korrigiert |
| `hook_utils._git_segments` | function | Liefert `None` bei unzerlegbarem Kommando; Verhalten unverändert |
| `hook_utils.git_head_subcommands` | function | Strenge git-Erkennung der git-Einträge (#299, #1431); unverändert |
| State-Integrity 3b, Credentials 4b in `bash_gate.py` | check | Einzige Verbraucher der Ausnahmeliste (ca. Zeilen 2184 und 2228); laufen bei Unzerlegbarkeit normal weiter |
| tests/test_bash_gate_erkennung_299.py | test | Vorlage für den Subprozess-Helfer `_gate()` und Bestandsschutz der Whitelist-Tests |
| tests/test_git_invocation_detection.py | test | Bestandsschutz (Whitelist-Tests #1431, ca. Zeilen 341-353) |
| Issue #711, gregor_zwanzig#1489, #299, #1431 | issue | Auftrag, Herkunft der Lücke, Vorarbeit |

## Scope

### Affected Files

| File | Change Type | Description |
|------|-------------|-------------|
| core/hooks/bash_gate.py | MODIFY | `_is_whitelisted`: `segments is None` liefert `False`; `_whitelist_matches`: `ValueError` liefert `False`; Docstrings von `_whitelist_matches`, `_is_whitelisted`, `_protected_outside_whitelist` korrigieren (ca. 6 LoC Code, ca. 8 LoC Docstring) |
| tests/test_bash_gate_whitelist_unzerlegbar_711.py | CREATE | Hook-Aufrufe als Subprozess (Helfer wie `_gate()` in tests/test_bash_gate_erkennung_299.py) plus Unit-Aufrufe |
| CHANGELOG.md | MODIFY | Eintrag 4.29.1 mit Verweis auf #711 |
| .claude-plugin/plugin.json | MODIFY | Version 4.29.1 (oder nächste freie Patch-Version laut origin/main) |
| CLAUDE.md | MODIFY | Versionszeile 4.29.1 |

Nicht geändert: `hook_utils.py`, die Whitelist-Einträge (`WHITELIST_COMMANDS`, Projekt-Config), die Prüfungen 3b und 4b selbst, `hooks/hooks.json`.

### Estimated Changes

- Files: 1 Hook, 1 Testdatei, 3 Versions-/Doku-Dateien
- LoC: ca. +130/-8 (Code ca. 6, Docstrings ca. 8, Tests ca. 110)
- Risk Level: HIGH (Gate-Code in allen Konsumenten); Adversary mit zwei Dialogrunden

### Out of Scope

- Den Lexer so erweitern, dass ANSI-C-Quotes (`$'…'`) zerlegbar werden: eigener Umfang, nicht nötig, weil „unzerlegbar = nicht freigegeben“ die Lücke schließt
- Unzerlegbare Kommandos pauschal blockieren: bewusst nicht; sie werden nur nicht freigestellt

## Implementation Details

1. **`_is_whitelisted`.** Liefert `_git_segments(command)` den Wert `None`, wird `False` zurückgegeben statt `any(_whitelist_matches(...))`. Zerlegbare Kommandos laufen unverändert über „jedes Segment muss gedeckt sein“ (#299).
2. **`_whitelist_matches`.** Wirft `shlex.split` für einen Nicht-git-Eintrag `ValueError`, wird `False` zurückgegeben statt `entry in command`. Der git-Zweig (`git_head_subcommands`) ist schon heute streng und bleibt.
3. **`_protected_outside_whitelist`.** Im unzerlegbaren Fall ruft die Funktion `_is_whitelisted(command)`; mit Schritt 1 gilt dort automatisch „nicht freigegeben“, ein Schreibindikator auf einen geschützten Pfad wird also erkannt. Keine Codeänderung, nur Docstring.
4. **Docstrings.** Die Formulierungen „fail-open“ und „altes Verhalten, damit niemand ausgesperrt wird“ werden durch die neue Regel ersetzt: unzerlegbar bedeutet nicht freigegeben, aber nicht blockiert.
5. **Wirkung.** Unzerlegbar und ohne geschützten Pfad bzw. Credential bleibt erlaubt (Prüfungen 3b/4b greifen nicht an). Unzerlegbar mit geschütztem Pfad plus Schreibindikator, oder mit Credential, wird blockiert (Exit-Code 2).
6. **Version.** 4.29.1 (Patch, Fehlerbehebung) in `.claude-plugin/plugin.json` und der CLAUDE.md-Versionszeile; CHANGELOG-Eintrag mit Verweis auf #711. Ist 4.29.1 auf origin/main schon vergeben, gilt die nächste freie Patch-Version.

## Expected Behavior

- **Input:** Bash-Kommando, das der Lexer nicht zerlegen kann und das (a) einen Whitelist-Eintrag wie `workflow.py` enthält und (b) einen geschützten Pfad mit Schreibindikator oder ein Credential nennt
- **Output:** Hook beendet mit Exit-Code 2 (State-Integrity- bzw. Credential-Meldung); `_is_whitelisted` und `_whitelist_matches` liefern `False`
- **Side effects:** Keine; zerlegbare Kommandos und unzerlegbare Kommandos ohne geschützten Pfad/Credential verhalten sich unverändert

## Known Limitations

- Ein unzerlegbarer `workflow.py`-Aufruf, der einen geschützten Pfad mit Schreibindikator nennt, wird künftig blockiert (gewollt).
- Der unzerlegbare Alltagsfall Heredoc mit Apostroph war für git-Einträge schon bisher nicht freigegeben; hier ändert sich nichts.

## Definition of Done

Fertig ist diese Änderung, wenn:

- [ ] Jede Acceptance Criterion unten ist durch einen automatischen Test belegt
- [ ] Die vier Fälle aus Issue #711 und die ANSI-C-Form werden vom Hook blockiert, die Alltagsbefehle laufen weiter durch
- [ ] Keine bestehende Funktion ist dabei kaputtgegangen (Regressionslauf `pytest tests/` grün, kein `pytest.skip` zur Entschärfung), Version 4.29.1 veröffentlicht

## Acceptance Criteria

- **AC-1:** Given ein unzerlegbares Kommando, das `workflow.py` nennt und einen geschützten Zustandspfad beschreibt (`python3 workflow.py status && echo $'a\'b' > <STATE>` sowie `python3 workflow.py status && python3 -c 'print(1)' > <STATE> '`) / When der Hook als Subprozess läuft / Then lautet der Exit-Code 2
  - Test: tests/test_bash_gate_whitelist_unzerlegbar_711.py::test_unzerlegbar_mit_state_pfad_wird_blockiert

- **AC-2:** Given ein unzerlegbares Kommando `python3 workflow.py status && echo ghp_<36 Zeichen> '` / When der Hook als Subprozess läuft / Then lautet der Exit-Code 2 und die Ausgabe enthält die Credential-Meldung
  - Test: tests/test_bash_gate_whitelist_unzerlegbar_711.py::test_unzerlegbar_mit_credential_wird_blockiert

- **AC-3:** Given ein unzerlegbares Kommando mit `workflow.py` / When `_is_whitelisted(kommando)` und `_whitelist_matches(kommando, "workflow.py")` direkt aufgerufen werden / Then liefern beide `False`
  - Test: tests/test_bash_gate_whitelist_unzerlegbar_711.py::test_unit_unzerlegbar_ist_nicht_whitelisted

- **AC-4:** Given die Alltagskommandos `git status`, `git diff | cat`, `python3 …/workflow.py status`, `git commit -m "$(cat <<'EOF' … it's … EOF)"` und `git commit -F - <<'EOF'` mit Apostroph im Text, ohne geschützten Pfad / When der Hook als Subprozess läuft / Then lautet der Exit-Code weiter 0 (bzw. das Verhalten ist gegenüber 4.29.0 unverändert)
  - Test: tests/test_bash_gate_whitelist_unzerlegbar_711.py::test_alltagskommandos_bleiben_erlaubt

- **AC-5:** Given ein unzerlegbares Kommando ohne geschützten Pfad und ohne Credential (zum Beispiel `echo 'abc`) / When der Hook als Subprozess läuft / Then wird es nicht blockiert (Exit-Code 0)
  - Test: tests/test_bash_gate_whitelist_unzerlegbar_711.py::test_unzerlegbar_ohne_schutzziel_nicht_blockiert

- **AC-6:** Given der alte Rückfall (Teilstring-/`any`-Zweig) wird im Test vorübergehend wiederhergestellt / When die neuen Tests laufen / Then schlagen AC-1 bis AC-3 fehl (Gegenprobe, dokumentiert im RED-Artefakt bzw. per Mutationstest im Testlauf)
  - Test: tests/test_bash_gate_whitelist_unzerlegbar_711.py::test_gegenprobe_alter_rueckfall_macht_tests_rot

- **AC-7:** Given die bestehenden Tests zu Bash-Gate und Git-Erkennung / When `pytest tests/test_bash_gate_*.py tests/test_git_invocation_detection.py` läuft / Then sind alle grün
  - Test: tests/test_bash_gate_erkennung_299.py, tests/test_git_invocation_detection.py (unverändert, Regressionslauf)

- **AC-8:** Given die Dateien `CHANGELOG.md`, `.claude-plugin/plugin.json` und `CLAUDE.md` / When sie gelesen werden / Then führt der CHANGELOG die Version 4.29.1 mit Verweis auf #711 und plugin.json sowie die CLAUDE.md-Versionszeile nennen dieselbe Version
  - Test: tests/test_bash_gate_whitelist_unzerlegbar_711.py::test_changelog_and_version_consistent

## Test Plan

Automatische Tests, jeweils an eine AC gebunden, ohne Netzwerk: Hook als Subprozess mit `CLAUDE_TOOL_INPUT` (Helfer wie `_gate()` in tests/test_bash_gate_erkennung_299.py), dazu direkte Unit-Aufrufe von `_is_whitelisted` und `_whitelist_matches`. Der Zustandspfad wird im Test zur Laufzeit zusammengesetzt, damit die Testdatei selbst keinen geschützten Pfad als Klartext enthält.

- GIVEN unzerlegbar mit `workflow.py` und Schreibzugriff auf Zustandspfad WHEN Hook THEN Exit-Code 2 (AC-1)
- GIVEN unzerlegbar mit `workflow.py` und Credential WHEN Hook THEN Exit-Code 2 mit Credential-Meldung (AC-2)
- GIVEN unzerlegbares Kommando mit `workflow.py` WHEN Unit-Aufruf THEN beide Funktionen `False` (AC-3)
- GIVEN Alltagskommandos inklusive Heredoc mit Apostroph WHEN Hook THEN Exit-Code 0 (AC-4)
- GIVEN `echo 'abc` WHEN Hook THEN nicht blockiert (AC-5)
- GIVEN alter Rückfall per Monkeypatch WHEN die Prüfungen aus AC-1 bis AC-3 laufen THEN rot (AC-6)
- GIVEN Bestandstests WHEN Regressionslauf THEN grün (AC-7)
- GIVEN CHANGELOG, plugin.json, CLAUDE.md WHEN gelesen THEN Version 4.29.1 und Verweis auf #711 (AC-8)

Läufe:

- `pytest tests/test_bash_gate_whitelist_unzerlegbar_711.py` (RED zuerst, dann GREEN)
- `pytest tests/test_bash_gate_*.py tests/test_git_invocation_detection.py`
- Regressionslauf: `pytest tests/`
- `python3 -m py_compile core/hooks/bash_gate.py`

## Architektur-Entscheidung (ADR)

- **ADR-Nr.:** keine
- **Rationale:** Fehlerbehebung in zwei Funktionen nach dem bestehenden Muster von #299 und #1431 (jede Freigabe muss belegt sein; Ueber-Erkennung ist beim Freigabepfad die gefährliche Richtung). Kein neuer Hook, keine Config, keine neue Ebene. Alternative „Lexer um ANSI-C-Quotes erweitern“ verworfen: mehr Code, und jede künftig unbekannte Quote-Form bliebe eine Lücke. Reversibel: Zurücksetzen der zwei Zweige stellt das alte Verhalten her.

## Changelog

- 2026-12-02: Initial spec created
