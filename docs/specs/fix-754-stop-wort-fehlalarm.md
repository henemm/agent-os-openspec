---
entity_id: fix-754-stop-wort-fehlalarm
type: bugfix
created: 2026-12-16
updated: 2026-12-16
status: draft
version: "1.0"
tags: [stop-lock, phase_listener, hooks]
workflow: fix-754-stop-wort-fehlalarm
---

# Stop-Lock greift nur, wenn die Nachricht selbst ein Halt ist (#754)

## Approval

- [ ] Approved

## Purpose

Der Not-Aus (Stop-Lock) sperrt heute, sobald `stop`, `stopp` oder `anhalten` irgendwo in einer Nachricht steht, auch in eingefügtem Text, Zitaten oder Folgezeilen. Er soll nur noch greifen, wenn ein Teilsatz der Nachricht selbst ein Halt ist; für die Aufhebung (`weiter`) gilt eine entsprechende Regel.

## Source

- **File:** `core/hooks/phase_listener.py`
- **Identifier:** `main()` (Stop-lock-Block), `_finish_unsafe()`, `_matches()`, neue Satzbau-Funktionen für Halt und Aufhebung

## Dependencies

| Entity | Type | Purpose |
|--------|------|---------|
| `_phrase_at_start()`, `_notify()`, `_set_stop_lock()` in `phase_listener.py` | Funktionen | längste Phrase am Teilsatzanfang, Hinweis-Kanal, Schreiben des Locks |
| `config.yaml` (`stop_lock.stop_keywords`, `stop_lock.resume_keywords`) | Config | konfigurierte Phrasen, gewinnen vor dem Code-Default |
| `core/hooks/bash_gate.py`, `core/hooks/edit_gate.py` | Gates | werten den Lock aus, bleiben unverändert |

## Scope

- **Affected Files:** siehe Tabelle
- **Estimated Changes:** 7 Dateien plus Versionsdateien, ca. +350/-30 LoC (davon Produktivcode ca. +110/-15)

| File | Change Type | Description |
|------|-------------|-------------|
| `core/hooks/phase_listener.py` | MODIFY | Halt-Teilsatz-Regel an beiden Aufrufstellen, Hinweis, Docstring |
| `tests/test_stop_lock_clause_754.py` | CREATE | neue Tests zu den ACs |
| `tests/test_phase_listener_keyword_guard.py` | MODIFY | zwei Tests und Modul-Docstring auf die neue Regel umschreiben |
| `tests/test_phase_listener_go_discussion_170.py` | MODIFY | AC-7-Test zum Stop-Wort mitten im Satz umschreiben |
| `config.yaml` | MODIFY | `fortfahren` in `resume_keywords` ergänzen |
| `docs/architektur.md`, `docs/WORKFLOW_GUIDE.md` | MODIFY | `halt` als Stop-Wort entfernen, Satzbau-Regel beschreiben |
| `CHANGELOG.md`, `.claude-plugin/plugin.json` und die vom Versionsabgleich verlangten Dateien | MODIFY | Eintrag und Patch-Version |

`tests/test_stop_word_halt_146.py` und `tests/test_phase_listener_restrictions_277.py` bleiben unverändert und müssen grün bleiben.

## Implementation Details

Die Regeln gelten für die wirksamen (auch von Konsumenten-Projekten konfigurierten) Phrasen. Wortgrenzen wie bisher (`_BOUNDARY_BEFORE`/`_BOUNDARY_AFTER`), Groß-/Kleinschreibung egal.

1. **Säubern:** `<pasted_content>`-Blöcke, Codeblöcke (drei Backticks), `>`-Zeilen, Zitate (paarige Anführungszeichen und Backticks; ein Apostroph im Wort ist keines), runde Klammern und Leerzeilen entfernen. Ein nicht geschlossener Block reicht bis zum Ende der Nachricht, eine nicht geschlossene Klammer wie in `_leading_line()` bis zum Zeilenende.
2. **Zeilen und Teilsätze:** Nur die erste und die letzte verbleibende Zeile zählen. Trennen an `[,.;:!?…]+(?=\s|$)` und an ` - `.
3. **Füllwörter:** Führende Füllwörter und reine Füllwort-Teilsätze streichen, ebenso führende Sonderzeichen. Halt und Aufhebung: `ja, ok, okay, yes, klar, danke, super, top, bitte, nein, no, und, aber, dann, also, doch, jetzt, nun, sofort, mal, hey, claude`. Nur für die Aufhebung zusätzlich `mach`. Eine konfigurierte Stop- oder Resume-Phrase wird nie als Füllwort gestrichen.
4. **Halt:** Ein Teilsatz beginnt mit einer Stop-Phrase und enthält keine Verneinung (`nicht, kein, keine, keinen, not, no, nie, niemals, nichts`). Der erste Teilsatz von Zeile 1 (nach Regel 3) darf höchstens 2 Zusatzwörter nach der Phrase haben, jeder andere Teilsatz keine. Füllwörter aus Regel 3 zählen nicht als Zusatzwörter, auch nicht nachgestellt.
5. **Aufhebung:** Nur Zeile 1, nur wenn kein Halt vorliegt. Ein Teilsatz beginnt mit einer Resume-Phrase, ohne Verneinung; Budget wie in Regel 4 (erster Teilsatz höchstens 2, sonst keine).
6. **Vorrang:** Halt gewinnt über Aufhebung.
7. **Hinweis:** Steht ein Stop-Wort in der (gesäuberten) Zeile 1, ohne dass die Nachricht als Halt gewertet wird, meldet `_notify()` einen kurzen Hinweis (analog #90) mit dem erkannten Wort und der ersten konfigurierten Stop-Phrase als Beispiel. Wird der Lock gesetzt, meldet `_notify()` das ebenfalls sichtbar (heute nur stderr): welches Wort ihn ausgelöst hat und mit welcher ersten konfigurierten Resume-Phrase er aufgehoben wird (Vorschlag aus Issue #754).

`main()` und `_finish_unsafe()` verwenden dieselben zwei Prüffunktionen. Die Satzbau-Regeln für approval, GREEN und override sowie der Notification-Guard bleiben unverändert.

## Expected Behavior

- **Input:** Nutzernachricht im UserPromptSubmit-Hook
- **Output:** Lock gesetzt, Lock aufgehoben oder Lock unverändert; beim Sperren und bei verworfenem Stop-Wort ein `systemMessage`-Hinweis
- **Side effects:** Schreiben von `.claude/stop_lock.json` (Worktree-lokal wie bisher)

## Known Limitations

- `stop hook prüfen` am Nachrichtenanfang sperrt (2 Zusatzwörter).
- `kannst du anhalten`, `brich ab und stop` und ein Halt nur in einer mittleren Zeile sperren nicht.
- Eine unmarkierte Logzeile `stop` als erste oder letzte Zeile sperrt.
- Ein vollständig zitiertes `"stopp"` sperrt nicht.
- Fragen werden nicht gesondert behandelt: `stopp?` sperrt, `weiter?` hebt auf.
- `du kannst weitermachen` hebt nicht auf; `weiter` genügt.

## Definition of Done

Fertig ist diese Änderung, wenn:

- [ ] Jede Acceptance Criterion unten ist durch einen automatischen Test belegt
- [ ] Eine Nachricht, die das Stop-Wort nur erwähnt oder mitbringt (Frage zum Dienst, eingefügter Text, Zitat), sperrt nicht mehr, während ein kurzes `stopp` weiter sofort sperrt
- [ ] Beim Sperren ist sofort sichtbar, welches Wort gesperrt hat und wie man freigibt
- [ ] Keine bestehende Funktion ist dabei kaputtgegangen (Regressionslauf grün)

## Acceptance Criteria

- **AC-1:** Given keine Sperre / When der Nutzer `stop`, `Stopp!`, `anhalten`, `bitte stopp`, `Nein, stopp!`, `stopp den Lauf`, `stopp jetzt bitte sofort` oder `Mach bitte erst den Bericht fertig, dann stopp.` sendet / Then ist der Lock gesetzt.
  - Test: `tests/test_stop_lock_clause_754.py::test_ac1_halt_message_sets_lock`
- **AC-2:** Given keine Sperre / When der Nutzer `Bitte prüfe, ob der Dienst nach dem stop wieder läuft` sendet (Vorfall aus dem Issue-Kommentar vom 2026-12-16) / Then ist der Lock nicht gesetzt.
  - Test: `tests/test_stop_lock_clause_754.py::test_ac2_incident_sentence_does_not_lock`
- **AC-3:** Given keine Sperre / When der Nutzer `stop der Dienst läuft` (3 Zusatzwörter), `Der Test ist rot, stop hook prüfen` (späterer Teilsatz mit Zusatzwörtern) oder `Mach bitte erst den Bericht fertig und danach stop.` sendet / Then ist der Lock nicht gesetzt.
  - Test: `tests/test_stop_lock_clause_754.py::test_ac3_word_budget_and_mid_sentence_mention_do_not_lock`
- **AC-4:** Given keine Sperre / When der Nutzer `nicht stoppen`, `stopp nicht` oder `Bitte nicht anhalten` sendet / Then ist der Lock nicht gesetzt.
  - Test: `tests/test_stop_lock_clause_754.py::test_ac4_negated_stop_does_not_lock`
- **AC-5:** Given keine Sperre / When `stop` nur in mitgebrachtem Text steht: `Schau dir das an\n<pasted_content id="1">\nstop\n</pasted_content>`, eine Zeile `Der Log:` mit folgendem Codeblock um die Zeile `stop`, `Er schrieb\n> stop`, `Der Knopf heißt: "Stop"` oder `Schau dir den Knopf an. (Stop)` / Then ist der Lock nicht gesetzt.
  - Test: `tests/test_stop_lock_clause_754.py::test_ac5_stop_in_carried_text_does_not_lock`
- **AC-6:** Given keine Sperre / When der Nutzer `Hallo\nstop\nDanke für die Hilfe` sendet (Stop nur in einer mittleren Zeile) / Then ist der Lock nicht gesetzt; bei `Der Lauf geht schief.\nHier mehr dazu.\nstopp\n\n` (letzte Zeile, Leerzeilen danach) ist er gesetzt.
  - Test: `tests/test_stop_lock_clause_754.py::test_ac6_only_first_and_last_line_count`
- **AC-7:** Given ein gesetzter Lock / When der Nutzer `weiter`, `ja, weiter`, `bitte mach weiter` oder, mit der `config.yaml` dieses Repos, `fortfahren` sendet / Then ist der Lock aufgehoben.
  - Test: `tests/test_stop_lock_clause_754.py::test_ac7_resume_message_lifts_lock`
- **AC-8:** Given ein gesetzter Lock / When der Nutzer `weiter oben steht es`, `Der Dienst läuft so nicht weiter`, `nicht weiter` oder `Hier der Bericht\nweiter` sendet / Then bleibt der Lock gesetzt.
  - Test: `tests/test_stop_lock_clause_754.py::test_ac8_incidental_resume_word_keeps_lock`
- **AC-9:** Given keine oder eine gesetzte Sperre / When der Nutzer `weiter\nstopp`, `weiter, stopp!` oder `stop, der Dienst läuft so nicht weiter` sendet / Then ist der Lock gesetzt, der Halt gewinnt über die Aufhebung.
  - Test: `tests/test_stop_lock_clause_754.py::test_ac9_halt_wins_over_resume`
- **AC-10:** Given keine Sperre / When der Nutzer `Bitte prüfe den stop hook` sendet / Then ist der Lock nicht gesetzt und die Hook-Ausgabe enthält eine `systemMessage`, die `stop` als erkannt, aber nicht als Halt gewertet nennt; bei `Bitte prüfe den Hook` und beim wirksamen `stop` erscheint dieser Hinweis nicht.
  - Test: `tests/test_stop_lock_clause_754.py::test_ac10_discarded_stop_word_is_reported`
- **AC-11:** Given eine Projekt-Config mit `stop_keywords: [stop, anhalten, halt, bitte]` / When `Der Zug musste kurz anhalten` oder `das ist halt so` gesendet wird / Then ist der Lock nicht gesetzt; bei `anhalten!` und bei `bitte` (konfigurierte Phrase, kein Füllwort) ist er gesetzt.
  - Test: `tests/test_stop_lock_clause_754.py::test_ac11_configured_phrases_follow_same_rule`
- **AC-12:** Given ein unsicherer Workflow-State (State-Datei ist ein Verweis, Pfad `_finish_unsafe()`) / When `Bitte prüfe, ob der Dienst nach dem stop wieder läuft`, danach `stop`, danach `weiter` gesendet wird / Then ist der Lock nacheinander nicht gesetzt, gesetzt und aufgehoben.
  - Test: `tests/test_stop_lock_clause_754.py::test_ac12_unsafe_state_uses_same_rule`
- **AC-13:** Given die Bestandstests, die das großzügige Verhalten festhielten / When sie auf die neue Regel umgeschrieben sind / Then gilt ein Stop-Wort mitten im Satz (`Bitte lies erst den Bericht, danach kannst du stop sagen.`, `lass uns reden, wann man stopp sagt`) als kein Halt und `lass uns jetzt weitermachen` als keine Aufhebung.
  - Test: `tests/test_phase_listener_keyword_guard.py::test_stop_mention_deep_in_text_is_no_halt`, `tests/test_phase_listener_keyword_guard.py::test_integration_stop_lock_ignores_mention_deep_in_text`, `tests/test_phase_listener_go_discussion_170.py::test_ac7_stop_phrase_mid_sentence_is_no_halt`
- **AC-14:** Given die ausgelieferte `config.yaml` und die Doku / When man die Wortlisten vergleicht / Then enthält `resume_keywords` alle Wörter von `CONTINUE_PHRASES` einschließlich `fortfahren`, und weder `docs/architektur.md` noch `docs/WORKFLOW_GUIDE.md` nennen `halt` als Stop-Wort.
  - Test: `tests/test_stop_lock_clause_754.py::test_ac14_config_and_docs_match_code`
- **AC-15:** Given keine Sperre / When der Nutzer `stopp` sendet / Then ist der Lock gesetzt und die Hook-Ausgabe enthält eine `systemMessage`, die `stopp` als Auslöser und `weiter` bzw. die erste konfigurierte Resume-Phrase zur Aufhebung nennt.
  - Test: `tests/test_stop_lock_clause_754.py::test_ac15_set_lock_is_visible`

## Test Plan

Automatische Tests (jeweils an eine AC oben gebunden), Verhalten über den Hook als Subprozess mit Prüfung von `.claude/stop_lock.json`:

- `pytest -n 4 tests/test_stop_lock_clause_754.py`
- `pytest -n 4 tests/test_phase_listener_keyword_guard.py tests/test_phase_listener_go_discussion_170.py tests/test_stop_word_halt_146.py tests/test_phase_listener_restrictions_277.py tests/test_phase_listener_followlines_311.py tests/test_phase_listener_agent_handback_141.py`
- Vor Auslieferung der volle Testlauf im venv mit `-n 4`

## Architektur-Entscheidung (ADR)

- **ADR-Nr.:** keine
- **Rationale:** Verhaltenskorrektur innerhalb eines bestehenden Hooks nach dem Vorbild der Satzbau-Regel aus #170/#311; keine neue Komponente und keine neue Schnittstelle. Die frühere Haltung "Not-Aus darf großzügig greifen" wird bewusst geändert (Leitlinie "Flow vor Abwehr", #734); das ist hier und im CHANGELOG festgehalten.

## Changelog

- 2026-12-16: Initial spec created
