# Kontext: feat-514-reconcile-phase-skip (Issue #514)

## Anfrage

Folge zu #513 (Teil 1 und 2 dort umgesetzt, 4.x). Offen sind die Teile 3–5 plus zwei
LOW-Restbefunde der #513-Gegenprüfung:

3. **Vorprüfung in `/40-tdd-red` + `workflow.py phase-skip phase5_tdd_red "<Grund>"`**:
   Sind die Tests der Spec schon grün, kein vorgetäuschtes RED, sondern ein benannter
   Sprung. Grund und Beleg landen im State; ohne Grund Ablehnung.
4. **`workflow.py reconcile`**: State gegen Wirklichkeit (Spec im Hauptzweig? Tests grün?
   PR gemergt?) → Vorschlag einer Phase. `status_note()` weist darauf hin, wenn der
   Hauptzweig der Phase vorausläuft.
5. **`step_override` im State** (nur durch `reconcile`/`phase-skip` gesetzt) ersetzt den
   erwarteten Footer-Befehl im Footer-Gate.
- **F001:** `issue_number` `"0"`/`"007"` gilt als gültig, int `0` nicht → nur Werte > 0
  (in `hook_utils.workflow_issue_number` und `cmd_start`).
- **F002:** `start w1 --issue` ohne Wert still ignoriert; doppeltes `--issue` nimmt still
  den letzten → beides Exit 1.

Abnahme laut #513: `phase-skip` ohne Grund abgelehnt; Footer-Gate-Test mit `step_override`.

## Relevante Dateien (Stand origin/main 6d76bcf, 4.30.0)

| Datei | Stelle | Rolle |
|---|---|---|
| `core/hooks/workflow.py` | `NEXT_STEP` (165), `next_step()` (289), `expected_footer_command()` (331) | einzige Quelle für den erwarteten Schritt; Footer-Gate und `status_note` lesen beide hier |
| `core/hooks/workflow.py` | `status_note()` / `_status_note_base()` (1495) | UserPromptSubmit-Vermerk „Nächster Pflicht-Schritt“ |
| `core/hooks/workflow.py` | `_validate_transition()` (3120) | Vorwärts-Gates; phase6 verlangt RED-Artefakt **oder** `red_test_done`/`ui_test_red_done` |
| `core/hooks/workflow.py` | `cmd_start()` (3509) | `--issue`-Parsing (F001/F002) |
| `core/hooks/workflow.py` | `cmd_phase()` (4005), `record_transition`, `_SET_FIELD_PROTECTED` (≈4060) | Phasenwechsel; geschützte State-Felder (neue Felder `phase_skips`, `step_override` gehören dort hinein) |
| `core/hooks/workflow.py` | `cmd_mark_red()` (4361) | setzt nur `red_test_done` + Ergebnis, ohne Beleg |
| `core/hooks/workflow.py` | `_write_execution_log()` (≈4390) | `phases_skipped` aus `phase_log` — ein benannter Skip sollte dort mit Grund erscheinen |
| `core/hooks/workflow.py` | `COMMANDS` (6606) | Registrierung neuer Unterbefehle |
| `core/hooks/hook_utils.py` | `workflow_issue_number()` (2282), `issue_number_from_name()` (2254) | F001 |
| `core/hooks/footer_gate.py` | `_expected_command()` (155), `main()` (190) | Stop-Hook; nutzt `expected_footer_command(data)` |
| `core/hooks/edit_gate.py` (1177), `tdd_enforcement.py` (328) | RED-Prüfung vor Code-Edits in phase6 | ein Skip ohne RED darf diese Gates nicht still öffnen |
| `core/commands/40-tdd-red.md` | 129 Zeilen, `mark-red` in Z. 54 | Vorprüfung „Tests schon grün“ ergänzen; danach `sync_skills.py` |
| `core/commands/` + `skills/` | Generat | nie direkt `skills/` editieren |

Tests: `tests/test_footer_gate_234.py`, `tests/test_issue_number_513.py`,
`tests/test_status_note_325.py` (Muster für Subprozess-/State-Tests).
Specs: `docs/specs/fix-234-footer-gate.md`, `docs/specs/fix-513-issue-nummer.md`.

## Bestehende Muster

- **Geprüfte Befehle statt `set-field`** für gate-relevante Felder (#379):
  `override-ambiguous <grund>`, `no-build --reason`, `mark-red`. `phase-skip` folgt diesem
  Muster (Pflicht-Grund, Eintrag in eine Liste mit Zeitstempel).
- **Eine Quelle für den Schritt (#234):** `expected_footer_command` ist bewusst eine dünne
  Hülle um `next_step`. `step_override` sollte deshalb in `next_step()` (bzw. dort, wo
  beide lesen) wirken, damit Footer-Gate und `status_note` nicht auseinanderlaufen.
- **Fail-open bei Hilfsabfragen:** git/gh-Aufrufe in Hooks werfen nie (z. B. `_herdr`,
  `_spawn_claim_sync`). `reconcile` ist ein CLI-Befehl, `status_note` läuft dagegen in
  jedem Prompt → dort keine Netz-Abfrage (gh), höchstens billige lokale git-Abfrage oder
  nur gespeicherte Ergebnisse.
- `no_build_reason` ist ein Vorbild für „State-Feld ändert `next_step`“.

## Abhängigkeiten / Abhängige

- `next_step()` → `status_note`, `expected_footer_command` → `footer_gate.py`,
  `render_plan`, `endstate`, `herdr_bridge` (Seitenleiste).
- Phase-6-Gates (`_validate_transition`, `edit_gate`, `tdd_enforcement`) lesen
  `red_test_done` und RED-Artefakte.
- Execution-Log/Retro lesen `phase_log`.

## Risiken

1. **Gate-Umgehung:** `phase-skip` ist ein neuer Weg an der RED-Pflicht vorbei. Er muss
   (a) einen Grund verlangen, (b) einen prüfbaren Beleg (grüne Testausgabe) verlangen
   oder zumindest protokollieren, (c) auf `phase5_tdd_red` beschränkt sein (Spec-Freigabe,
   Adversary, Evidence nie überspringbar), (d) nach phase6 Code-Edits nicht ohne RED
   freigeben — bei bereits grünen Tests gibt es nichts zu implementieren.
2. **`step_override` als Freibrief:** darf nur von `reconcile`/`phase-skip` gesetzt werden
   (in `_SET_FIELD_PROTECTED`), muss beim nächsten echten Phasenwechsel verfallen und darf
   nur Befehle der Workflow-Kette erlauben.
3. **Zwei Wahrheiten:** Footer-Gate und `status_note` müssen denselben Schritt nennen.
4. **Laufzeit von `status_note`:** jeder Prompt; keine gh-/Netzabfrage.
5. `core/hooks/` ist Infrastruktur → Adversary-Risiko hoch (2 Dialog-Runden).

## Analysis

**Type:** Feature (Gate-Logik) plus zwei kleine Fixes (F001/F002).

### Affected Files (Change Type)

| Datei | Change | Inhalt |
|---|---|---|
| `core/hooks/workflow.py` | MODIFY | `next_step` (step_override), `_status_note_base` (Hinweis), `record_transition` (Verfall), `_validate_transition` (Skip als RED-Ersatz), `cmd_start` (F001/F002), `_SET_FIELD_PROTECTED`, neue `cmd_phase_skip`, `cmd_reconcile`, `COMMANDS`, `_write_execution_log` (phase_skips-Block) |
| `core/hooks/hook_utils.py` | MODIFY | `workflow_issue_number`: String-Pfad nur `int(digits) > 0`, Ergebnis normalisiert (`"007"` → `"7"`) |
| `core/commands/40-tdd-red.md` (+ `skills/40-tdd-red/SKILL.md` per `sync_skills.py`) | MODIFY | Vorprüfung „Tests schon grün?“ → `phase-skip` statt vorgetäuschtem RED |
| `tests/test_phase_skip_514.py`, `tests/test_reconcile_514.py`, `tests/test_step_override_514.py`, `tests/test_issue_input_514.py` | CREATE | RED-Tests |
| `CHANGELOG.md`, `.claude-plugin/plugin.json`, Doku (`docs/architektur.md` Befehlsliste) | MODIFY | Version 4.31.0 |

Footer-Gate selbst bleibt unverändert: es liest `expected_footer_command` → `next_step`.
edit_gate/tdd_enforcement bleiben unverändert (Code-Edits nach Skip weiter nur mit echtem RED).

### Scope / Risk

~260 LoC Code + ~300 LoC Tests, 3 Code-Dateien. Risiko **hoch** (core/hooks, neuer Weg an der
RED-Pflicht vorbei) → Adversary 2 Runden.

### Technical Approach (Variante B, Tech-Lead-Entscheidung)

Varianten: A minimal (Freitext-Beleg, ~180 LoC), **B** (geprüfte Beleg-Datei, reconcile mit
`--apply`, ~260 LoC), C voll (Tests selbst ausführen, neues Spec-Feld, ~450 LoC, Timeouts).
Gewählt **B**: A ist als Gate zu schwach, C bläht die Spec-Struktur auf.

1. **`workflow.py phase-skip phase5_tdd_red "<Grund>" --evidence <pfad>`**
   - nur Phase `phase5_tdd_red`, nur aus `phase4_approved`/`phase5_tdd_red`, nur `workflow_type == feature`;
   - Grund Pflicht (nicht leer nach Trim, Mindestlänge 10 Zeichen); Beleg Pflicht: Datei im Projekt
     (kein Pfad/Symlink nach außen), enthält `\b\d+ passed\b` oder `^OK`, enthält kein
     `failed`/`error`/`FAILED`; sha256 wird gespeichert;
   - schreibt `phase_skips: [{phase, reason, evidence, evidence_sha256, at}]`, setzt NICHT
     `red_test_done`, wechselt über `record_transition(trigger="phase-skip")` nach `phase6_implement`;
   - `_validate_transition` akzeptiert für phase6+ als dritte Alternative einen `phase_skips`-Eintrag
     für phase5 mit noch vorhandener, unveränderter Beleg-Datei (sha256).
   - Ehrlich dokumentiert: heuristische Hürde, kein Beweis; jeder Skip steht im Execution-Log.
2. **`workflow.py reconcile [--apply]`** — fail-open (Fehler → „unbekannt“):
   - Spec in `origin/main` (`git cat-file -e origin/main:<spec_file>`, Timeout 5 s);
   - PR gemergt (`gh pr list --search "<N>" --state merged`, Timeout 10 s, nur mit Issue-Nummer);
   - Tests grün nur aus vorhandenen Belegen (phase_skips/Artefakte), führt selbst keine Tests aus;
   - Ausgabe `KEY=VALUE` + Vorschlag (Phase und Befehl); `--apply` setzt nur `step_override`
     (`{step, phase}`) und `reconcile_result` — nie die Phase selbst; Vorwärts-Gates bleiben.
3. **`step_override`** wirkt am Anfang von `next_step()` (damit Footer-Gate, status_note, Plan,
   endstate, herdr konsistent sind), nur wenn `override.phase == current_phase` und der Schritt
   in der erlaubten Menge der Workflow-Befehle liegt (sonst ignoriert → Normalschritt). Verfällt in
   `record_transition`. Geschützt in `_SET_FIELD_PROTECTED` (auch `phase_skips`, `reconcile_result`).
4. **status_note-Hinweis** nur aus gespeichertem `reconcile_result` (kein git/gh pro Prompt):
   „Hauptzweig läuft der Phase voraus — `workflow.py reconcile` prüfen.“
5. **F001/F002** in `cmd_start` und `workflow_issue_number`.

### Dependencies

`next_step` → status_note, expected_footer_command → footer_gate, herdr_bridge, endstate, render_plan.
`record_transition` wird von allen Wechselwegen genutzt (Verfall greift überall).

### Open Questions

Keine Produktfrage: alles Tooling/Gate-Design, entscheidet der Tech Lead.
