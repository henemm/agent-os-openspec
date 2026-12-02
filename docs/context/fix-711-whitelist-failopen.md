# Context: fix-711-whitelist-failopen

## Request Summary

Issue #711 (Restlücke aus gregor_zwanzig#1489): Die Ausnahmeliste des Bash-Wächters ist ein
Freigabepfad (überspringt State-Integrity 3b und Credential-Prüfung 4b). Für Kommandos, die der
Lexer nicht zerlegen kann, fällt sie auf „irgendein Treffer genügt“ bzw. reinen Teilstring-Vergleich
zurück, also fail-open in der gefährlichen Richtung.

## Reproduktion (2026-12-02, Stand 4.29.0, `_is_whitelisted` direkt)

| Kommando | unzerlegbar | whitelisted |
|---|---|---|
| `python3 workflow.py status && echo $'a\'b' > <STATE>` (bash-gültig, ANSI-C-Quoting) | ja | **ja** |
| `python3 workflow.py status && python3 -c 'print(1)' > <STATE> '` | ja | **ja** |
| `python3 workflow.py status && echo ghp_<36> '` | ja | **ja** |
| `git commit -F - <<'EOF'` + `Don't` im Heredoc | ja | nein (git-Einträge laufen über `git_head_subcommands`, schon heute strikt) |
| `git commit -m "$(cat <<'EOF' … it's … EOF)"` | nein | ja |
| `git status`, `python3 …/workflow.py status` | nein | ja |

## Related Files

| Datei | Rolle |
|---|---|
| `core/hooks/bash_gate.py:199` `_whitelist_matches` | `except ValueError: return entry in command` (Teilstring, fail-open) |
| `core/hooks/bash_gate.py:237` `_is_whitelisted` | `segments is None` → `any(...)` (fail-open) |
| `core/hooks/bash_gate.py:260` `_protected_outside_whitelist` | ruft im unzerlegbaren Fall `_is_whitelisted` → folgt automatisch |
| `core/hooks/bash_gate.py:2184, 2228` | einzige Verbraucher: State-Integrity 3b, Credentials 4b |
| `core/hooks/hook_utils.py:625` `_git_segments` | liefert `None` bei unzerlegbar |
| `tests/test_bash_gate_erkennung_299*.py`, `tests/test_git_invocation_detection.py:341-353` | bestehende Whitelist-Tests (#299, #1431) |

## Existing Patterns

- #299: jedes Segment muss gedeckt sein; git-Einträge bewusst strikt (`git_head_subcommands`, unzerlegbar → keine Treffer).
- Test-Helfer `_gate()` in `tests/test_bash_gate_erkennung_299.py` ruft den Hook als Subprozess mit `CLAUDE_TOOL_INPUT`.

## Analyse / Ansatz

Minimaler Fix in zwei Funktionen: unzerlegbar ⇒ nicht whitelisted (`False`). Kein Blockieren an sich:
die übrigen Prüfungen laufen wie bei jedem anderen nicht-whitelisted Kommando. Docstrings anpassen.
Fehlalarm-Risiko gering: Alltagsbefehle sind zerlegbar; der einzige unzerlegbare Alltagsfall (Heredoc mit
Apostroph) war für git-Einträge schon bisher nicht whitelisted.

## Dependencies / Dependents

Nur `bash_gate.py` intern; keine anderen Module rufen die Funktionen (nur Tests).

## Risks

- Unzerlegbarer `workflow.py`-Aufruf, der einen geschützten Pfad nennt und einen Schreibindikator enthält,
  wird künftig blockiert (gewollt).
- Hochrisiko-Datei (Gate-Code) → Adversary mit 2 Dialogrunden.
