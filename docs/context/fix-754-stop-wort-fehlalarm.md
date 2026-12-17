# Context: fix-754-stop-wort-fehlalarm (Issue #754)

## Request Summary
Der Not-Aus (Stop-Lock) löst aus, sobald `stop`/`stopp`/`anhalten` irgendwo in einer Nachricht steht,
auch in eingefügtem Text oder in Folgezeilen. Er soll nur greifen, wenn die Nachricht selbst ein Halt ist.

## Related Files
| File | Relevance |
|------|-----------|
| `core/hooks/phase_listener.py` | `_matches()` ohne Satzbau-Regel für Stop/Continue; `main()` Stop-lock-Block und `_finish_unsafe()` |
| `core/hooks/phase_listener.py` | `_leading_approval_phrase()`, `_first_line_approval()`, `_follow_restriction()`: vorhandene Satzbau-Regel (#170/#311) |
| `core/hooks/bash_gate.py`, `core/hooks/edit_gate.py` | werten den Lock aus, zeigen `stop_lock_state()` |
| `config.yaml` (`stop_lock`) | eigene Kopie der Wortliste, gewinnt vor dem Code-Default; Vorlage für Konsumenten |
| `docs/architektur.md`, `docs/WORKFLOW_GUIDE.md` | nennen noch `halt` als Stop-Wort (seit #146 entfernt) |

## Existing Patterns
- Freigaben: Phrase führt Zeile 1, Füllwort erlaubt, Wortbudget, keine Negation/Frage. Verworfene Treffer werden gemeldet (`_discard_notice`, #90).
- Harness-Turns (`_is_notification_turn`) werden ganz übersprungen (#46, #141).
- `<pasted_content …>`-Blöcke behandelt heute kein Hook.

## Bestehende Tests, die das großzügige Verhalten festhalten
- `tests/test_stop_word_halt_146.py` (`…, dann stopp.`; Config = Code-Default)
- `tests/test_phase_listener_go_discussion_170.py` AC-7 (`bitte jetzt stopp sagen`)
- `tests/test_phase_listener_keyword_guard.py` (Stop mitten im Text)
- `tests/test_phase_listener_restrictions_277.py` (`override, bitte stopp`)

## Existing Specs
- `docs/specs/fix-141-stop-lock-false-positive.md`, `docs/specs/fast/fix-146-stop-word-halt.md`, `docs/specs/fix-311-freigabe-folgezeilen.md`

## Risks & Considerations
- Entscheidung „Not-Aus darf großzügig greifen“ wird damit geändert (bewusst, Leitlinie #734: Flow vor Abwehr).
- Gegenrisiko: ein echter Halt wird nicht erkannt. Ein kurzes „bitte stopp“, „Nein, stopp!“ muss weiter wirken. Negation („nicht stoppen“) darf nicht sperren.
- `weiter` zählt ebenfalls überall: `stop, der Dienst läuft so nicht weiter` sperrt nicht, beiläufiges `weiter` hebt die Sperre auf. In der Analyse mitentscheiden.
- Teilsperre ist je Worktree; Config-Kopien in Konsumenten-Projekten enthalten `anhalten` weiter, die Satzbau-Regel muss also auch damit wirken.
- Offener PR #1047 berührt `phase_listener.py` nicht (nur Versionsdateien, CHANGELOG können kollidieren).
- Intake: voller Prozess (Gate-Logik).

## Analysis

**Art:** Bugfix. **Root Cause:** `phase_listener.py` ruft `_matches(message, stop|cont)` ohne Satzbau-Regel auf
(Stop-lock-Block in `main()`, `_finish_unsafe()`); beim Intake als Subprozess nachgestellt. Deshalb kein eigener
bug-intake-Lauf; Bewertung durch Plan-Agent (Prototyp, selbst gewählte Beispielsätze, kein unabhängiger Test).

| Variante | verpasster Halt /15 | Fehlalarm /12 | verpasstes Weiter /9 | falsches Weiter /7 |
|---|---|---|---|---|
| heute | 1 | 10 | 0 | 7 |
| A: Phrase allein | 13 | 0 | 7 | 0 |
| B: wie Freigabe | 8 | 0 | 5 | 0 |
| C: kurz, Position egal | 3 | 3 | 0 | 4 |
| **D: Halt-Teilsatz** | 1 | 0 | 0 | 0 |

**Entscheidung: D** (Tech Lead):
1. Säubern: `<pasted_content>`-Blöcke, ```-Blöcke, `>`-Zeilen, Zitate, Klammern, Leerzeilen entfernen.
2. Nur erste und letzte verbleibende Zeile; Teilsätze an `[,.;:!?…]+(?=\s|$)` bzw. ` - ` trennen.
3. Führende/reine Füllwörter streichen (konfigurierte Phrasen nie als Füllwort).
4. Halt: Teilsatz beginnt mit Stop-Phrase, ohne Negation; erster Teilsatz von Zeile 1 höchstens 2 Zusatzwörter,
   sonst keine.
5. Aufhebung: nur Zeile 1, nur wenn kein Halt; Budget ebenfalls höchstens 2 (abweichend vom Plan-Vorschlag 3,
   damit „weiter oben steht es“ nicht aufhebt).
6. Halt gewinnt über Aufhebung.
7. Stop-Wort in Zeile 1 ohne Halt-Wertung: kurzer Hinweis (`_notify`, analog #90).

**Bekannte Grenzen:** „stop hook prüfen“ am Anfang sperrt; „kannst du anhalten“, „brich ab und stop“ und ein Halt
nur in einer mittleren Zeile sperren nicht; unmarkierte Logzeile „stop“ als erste/letzte Zeile sperrt.

**Scope:** `core/hooks/phase_listener.py`, Tests (`keyword_guard`, `go_discussion_170` umschreiben, neue #754-Tests),
`config.yaml` (`fortfahren` fehlt in `resume_keywords`), `docs/architektur.md`, `docs/WORKFLOW_GUIDE.md`, CHANGELOG, Version.
**Risiko:** Mittel (Sicherheitsbremse; Gegenrisiko verpasster Halt).
