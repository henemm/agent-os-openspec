# Kontext #926 — Ausgang „nichts bauen" ab Phase 6

## Stand (4.48.59, f1b1dc7f)
- `no-build` ist in phase1..phase5_tdd_red erlaubt (`_NO_BUILD_PHASES`, workflow.py:191); `next_step()` (≈:325) nennt dann `/99-reset`; `cmd_no_build` (≈:5631) setzt nur `no_build_reason`, archiviert nicht.
- `abandon` (`cmd_abandon` ≈:5549) archiviert mit Pflicht-Begründung, **ohne** Phasenprüfung. Docstring und `core/commands/80-workflow.md:29-38` sagen „nur bis phase5" — Verhalten und Doku widersprechen sich.
- `/99-reset` (core/commands/99-reset.md:15): bei `no_build_reason` oder ohne spec_file → `abandon`, nicht `finish`. `finish` scheitert ohne Execution Log (cmd_complete ≈:5486) — erwartet.
- `endstate`/Fußzeile: ⏳ „Claude führt /99-reset selbst aus" im Auto-Modus, sonst ❗ Du (≈:620-631). Skill 99-reset hat `disable-model-invocation: false` (behoben).
- Doku nennt no-build in 10-context, 20-analyse, 30-write-spec, README:217, 80-workflow; **nicht** in docs/befehle/{10-context,20-analyse,30-write-spec,fusszeile}.md.

## Lücke (Abnahmekommentar #926, 2026-12-15)
1. Ab phase6_implement (6, 6b, 7) kein dokumentierter Ausgang für PO-Entscheidung „keine Auslieferung"; no-build → BLOCKED, Fußzeile ohne Ausgang.
2. Doku/Verhalten von `abandon` widersprüchlich.
3. Test deckt nicht alle Phasen bis zum Archiv (Fußzeile+Archivierung nur Phase 2/3).
4. Auto-Modus: Aufruf von /99-reset durch Claude real nicht belegt.

## Tests vorhanden
tests/test_no_build_exit_424.py (Matrix phase1..5, Fußzeile 99-reset, abandon-Archiv, Sperre ab phase6), test_hilfe_ohne_wirkung_928.py, test_skills_sync.py, test_endstate_abgleich_927.py.

## Risiko
Gate-/Workflow-Logik in core/hooks → voller Prozess (Sicherheit: Ja im Zweifel).

## Analysis

**Art:** Feature/Lückenschluss (Folge zu #424, #926-Teil 1 ist ausgeliefert).

### Befund (Codestellen)
- `cmd_no_build` lehnt phase6_implement/6b/7 ab (workflow.py:5647 über `_NO_BUILD_PHASES`, :191); `next_step` (:325) kennt den Marker nur dort → Fußzeile ohne Ausgang.
- `cmd_abandon` (:5549) hat keine Phasenprüfung; Docstring + 80-workflow.md:38 sagen „nur bis phase5" → Widerspruch.
- `skill_gate.py` sperrt nur `70-deploy`; `/99-reset` ist für Claude im Auto-Modus ausführbar (fehlender Beleg → Test ergänzen).
- docs/befehle/{10-context,20-analyse,30-write-spec,fusszeile}.md nennen no-build nicht.
- Bestehender Test `test_no_build_ab_phase6_schlaegt_fehl` (tests/test_no_build_exit_424.py:121) fixiert die Sperre und muss umgekehrt werden.

### Varianten
| | A: no-build in allen Phasen vor phase8 (empfohlen) | B: ab phase6 nur `abandon` dokumentieren | C: neuer Befehl `abort` |
|---|---|---|---|
| Zeilen App-Code | ~10 (Konstante, Meldung) | ~5 + Fußzeilenlogik für phase6 | ~60 |
| Ein Ausgang für alle Phasen | ja | nein (zwei Wege) | ja, aber neuer Begriff |
| Fußzeile | bestehender Weg `/99-reset` | neue Sonderlogik | neue Sonderlogik |
| Risiko | gering: archiviert nur, kein Abschluss-Nachweis | gering | Mehrfachpfade, mehr Doku |

**Empfehlung A.** Alternative B würde ein früherer Entscheid kippen („ab phase6 gilt der normale Abschluss", #424/#926-Spec); der gilt aber nur für Arbeit mit Prüfgegenstand — bei PO-Entscheid „keine Auslieferung" gibt es keinen, `finish` scheitert zwangsläufig. 

### Umfang A
1. `_NO_BUILD_PHASES` um phase6_implement, phase6b_adversary, phase7_validate erweitern; BLOCKED-Text (nur noch phase8_complete/idle) anpassen.
2. `next_step`: `/99-reset` greift in diesen Phasen vor Escalation/Direkt-Schritt (steht bereits davor).
3. `abandon`: Verhalten bleibt (Begründung Pflicht, jede Phase vor 8); Docstring + 80-workflow (core + docs/befehle) angleichen. 99-reset.md: Hinweis, dass ab phase6 ungemergter Code im Worktree/PR verworfen wird (nicht automatisch).
4. Doku: docs/befehle/{10-context,20-analyse,30-write-spec,fusszeile}.md, README:217, CHANGELOG; Skills per sync_skills.py.
5. Tests: Phasenmatrix phase1..7 inkl. 6b: no-build → Fußzeile `/99-reset #N` (footer_gate) → abandon archiviert; phase8 gesperrt; skill_gate lässt `99-reset` durch; alter Sperr-Test auf phase8 umstellen.

### Risiko
Mittel-niedrig: berührt Workflow-Gate-Logik (core/hooks), aber nur Erweiterung einer Konstante; Gefahr „Gaming" (#82) begrenzt, weil abandon archiviert ohne Verdict und Grund sichtbar bleibt; kein Abschluss über no-build möglich. Dateien ≈ 4 App + Doku/Tests.
