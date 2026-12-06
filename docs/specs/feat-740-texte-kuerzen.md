---
entity_id: feat-740-texte-kuerzen
type: feature
created: 2026-12-06
updated: 2026-12-06
status: draft
version: "1.0"
workflow: feat-740-texte-kuerzen
tags: [token, befehle, hooks, epic-734]
---

# Befehlstexte und Hook-Einblendungen je Prompt kürzen (Issue #740)

## Approval

- [ ] Approved

## Purpose

Jeder Befehlsaufruf lädt den ganzen Befehlstext (heute 83 066 Bytes in 15 Befehlen), und jeder Prompt bekommt rund 795 Zeichen Statusregeln eingeblendet, auch wenn sie sich nicht geändert haben. #740 (Epic #734 Abschnitt B, „Flow vor Abwehr“) senkt beides: die Befehlstexte auf höchstens 50 000 Bytes (kein Text über 8 000), die Einblendung je Folge-Prompt auf höchstens 200 Zeichen. Dabei darf kein Ablaufschritt verloren gehen; das belegt eine Gegenprüfung alt/neu.

## Source

- **File:** `core/commands/*.md`, `core/hooks/workflow.py` (`status_note`, neues `chain`), `core/hooks/phase_listener.py`, `core/hooks/session_banner.py`, neues `scripts/hook_report.py`
- **Identifier:** Befehlstexte; `status_note`; Unterkommando `chain`

## Dependencies

| Entity | Type | Purpose |
|--------|------|---------|
| `scripts/sync_skills.py`, `setup.py . --refresh-aliases` | script | erzeugen `skills/*/SKILL.md` und Aliase in `.claude/commands/` neu |
| `docs/befehle/<name>.md`, `docs/befehle/fusszeile.md` | doc | Ziel für ausgelagerten Text (wörtlich), Hintergrund-Verweis bleibt je Befehl |
| `core/hooks/workflow.py` `autonomy`, `context`, `handoff --same --start` | hook | bisherige Logik, die `chain` bündelt; bleiben unverändert bestehen |
| `core/hooks/plugin_refresh.py:867` | hook | Vorbild für den Entprell-Marker (begrenzte Liste im State) |
| `tests/test_commands_slim_674.py`, `_677.py`, `_678.py`, `tests/test_marker_slim_679.py` | test | Größenwächter; Grenzen werden angepasst |
| Übergabe-Datei je Phase (#739), `core/hooks/session_banner.py` | hook | trägt ab 4.37.0 den Stand; ersetzt das Checkpoint-Gerüst |
| Epic #734, #738, #739, #742 | issue | Rahmen, Messbasis, Übergabe; #742 bleibt außerhalb |

## Scope

### Affected Files

| File | Change Type | Description |
|------|-------------|-------------|
| core/commands/*.md (15 Dateien) | MODIFY | gekürzt auf Budget unten |
| docs/befehle/<name>.md (ca. 10) | MODIFY/CREATE | ausgelagerter Text wörtlich, Befehl behält Hintergrund-Verweis |
| skills/*/SKILL.md, .claude/commands/{70,80,81,99}*.md | MODIFY | per `sync_skills.py` bzw. `--refresh-aliases` erzeugt |
| core/hooks/workflow.py | MODIFY | Unterkommando `chain`; `status_note` mit Entprellung und gestrafften Regelzeilen |
| core/hooks/phase_listener.py | MODIFY | übergibt `session_id` an `status_note`, setzt Marker |
| core/hooks/session_banner.py | MODIFY | nur Marker-Reset bei SessionStart (clear/compact/resume) |
| scripts/hook_report.py | CREATE | misst Einblendung je Hook, erster Prompt und Folge-Prompt je Phase (Tabelle/JSON) |
| tests/fixtures/ablauf_740.json | CREATE | Baseline der Ablaufschritte vom Stand 4.37.0 |
| tests/test_commands_slim_740.py, test_hook_budget_740.py, test_ablauf_paritaet_740.py, test_chain_740.py | CREATE | siehe Test Plan |
| tests/test_commands_slim_674/677/678.py, tests/test_marker_slim_679.py, ca. 30 Wortlaut-Tests | MODIFY | neue Grenzen; Wortlaut-Regel unten |
| CHANGELOG.md, .claude-plugin/plugin.json, CLAUDE.md (Versionszeile) | MODIFY | Version 4.38.0 |

### Estimated Changes

- Files: ca. 80 (15 Befehle, 15 Skills, 4 Aliase, ca. 10 Doku, 3 Hook-Dateien, 2 Skripte, ca. 30 Tests)
- LoC: Befehle ca. −1 100 Zeilen, Hook-Code ca. +180, Tests ca. +450
- Risk Level: MEDIUM (Anweisungstexte steuern den Ablauf aller Projekte; Gegenmaßnahme: Paritätstest)

## Implementation Details

**Aufhebung der früheren Linie.** Die Linie „Checkpoint-Gerüst bytegleich, festgeschriebene Wortlaute nicht umschreiben“ aus den Specs docs-674, docs-677 und docs-678 wird für #740 ausdrücklich aufgehoben. Begründung: Epic #734 „Flow vor Abwehr“ (PO-Vorgabe 2026-12-05); mit der alten Linie sind 50 KB nicht erreichbar. Die alten Spec-Dateien bleiben unverändert.

**Reihenfolge:** Mess-Skript und Baseline (auf dem Ist-Stand) → `chain` → Entprellung → Befehle kürzen (60, 50, dann Rest) → Skills/Aliase erzeugen → Wortlaut-Tests → Größenwächter.

1. **`workflow.py chain <nächster-skill>`:** fasst `autonomy`, `context` und `handoff --same --start` zusammen und druckt `CHAIN=call|stop|handoff|wait` samt den bisherigen Feldern. Die Phasenende-Absätze (je ca. 1,6 KB, fünfmal) werden im Befehl zu einer Zeile von rund 250 B. Die alten Unterkommandos bleiben (keine Breaking Change). Kein per `sync_skills.py` eingesetzter Prosa-Baustein.
2. **Entfallen ersatzlos** in 10/20/30/40/50: Checkpoint-Gerüst, Positiv-/Negativ-Block, „/clear ist jetzt gefahrlos“ (seit #662/#663 ohne Wirkung, Stand trägt die Übergabe-Datei aus #739). Die fachliche Zusammenfassung an den PO bleibt. Die CONTEXT_STOP-/CONTEXT_HANDOFF-Absätze werden eine Zeile plus Verweis.
3. **Auslagerung** wörtlich nach `docs/befehle/<name>.md`: 60 (Default-Branch, AUTO_SHIP=off, Bump-Regel, Endzustand-Details), 50 (Step 6, 8a-8c, Infra-Codeblock), 30/00/40 (Sonderfälle, Common Mistakes). Jeder Befehl behält den Satz „Hintergrund (Begründungen, Sonderfälle): `docs/befehle/<name>.md` im Plugin-Ordner — nur bei Bedarf lesen.“
4. **Entprellung `status_note`:** Regelzeilen nur beim ersten Prompt je Sitzung + Workflow + Phase + nächster Schritt; danach nur Kopfzeile (und Auftragssatz). Marker als begrenzte Liste im State. Ohne `session_id` immer voll (fail-open). SessionStart (clear/compact/resume) löscht den Marker. Die Kopfzeile steht immer. Die Regelzeilen werden zusätzlich gestrafft (erster Prompt ≤ 800, Folge-Prompt ≤ 200 Zeichen ohne Auftragssatz; Vorher-Wert rund 795 Zeichen je Prompt wird im CHANGELOG und im Hook-Report-Test dokumentiert).
5. **`scripts/hook_report.py`** (Funktion plus CLI): Zeichen je Hook für ersten und Folge-Prompt je Phase.
6. **Gegenprüfung:** `tests/fixtures/ablauf_740.json` hält je Befehl die Menge der `workflow.py`-Unterkommandos, `Agent(subagent_type=…)`-Aufrufe, Skill-Selbstaufrufe und weiteren Skript-Aufrufe vom Stand 4.37.0. Neu muss eine Obermenge sein; Ausnahmen stehen in einer expliziten Liste mit Begründung (z. B. `autonomy`/`context`/`handoff` → `chain`).

**Byte-Budget (Summe 49 500):** 60-validate 7 900 · 50-implement 7 700 · 30-write-spec 5 000 · 00-intake 5 200 · 20-analyse 3 000 · 40-tdd-red 2 900 · 10-context 2 500 · 80-workflow 3 800 · 70-deploy 3 200 · 90-retro 1 700 · 01-feature 1 500 · 81/82/83 je 1 300 · 99-reset 1 200.

**Wortlaut-Tests, Regel je Test:** (a) *bleibt*: verhaltenssteuernder Wortlaut (z. B. Gate-, Ship-, Auftragsregeln) steht weiter im Befehl, Test unverändert. (b) *Befehl + Doku-Helfer*: Wortlaut zieht in `docs/befehle/<name>.md`; der Test liest über einen gemeinsamen Helfer (`tests/_befehl_doku.py`) Befehl und Doku zusammen. (c) *entfällt*: Tests für das entfallene Gerüst (`clear_checkpoint_blocks`, `wakeup_blocks`, `auto_chain_flat_662`, `kette_auto_clear_489` in der Gerüst-Hinsicht) werden gelöscht oder prüfen stattdessen den `chain`-Aufruf. Kein `skip`/`xfail`.

**Nicht im Umfang:** Agent-Texte (`core/agents`), Sperr-Meldungen der Gates, Inhalt des SessionStart-Banners (nur der Marker-Reset), #742 (weniger Agenten).

**Invarianten:** kein Schritt, der eine menschliche Sperre (override) braucht; keine Änderung an der wirksamen Gate-Konfiguration; Hook-Code (`core/hooks/`) wird im Workflow ab phase6 geändert, nicht davor.

## Expected Behavior

- **Input:** Aufruf eines Befehls; jeder Prompt einer Sitzung
- **Output:** gleicher Ablauf aus kürzerem Text; Folge-Prompts mit höchstens 200 Zeichen Einblendung; Phasenende über `CHAIN=…`
- **Side effects:** Marker im Workflow-State; geringerer Kontextverbrauch je Phase und Prompt

## Known Limitations

- Wirkung tritt erst ab Aufruf mit neuer Plugin-Version ein (Konsumenten laden `skills/*/SKILL.md`).
- Nach Kontextverlust ohne SessionStart-Ereignis kommen die Regeln erst beim nächsten Phasen- oder Schrittwechsel wieder.
- Die Paritätsprüfung erfasst Aufrufe (Unterkommandos, Agenten, Skripte), keine Prosa-Nuancen.

## Definition of Done

Fertig ist diese Änderung, wenn:

- [ ] Jede Acceptance Criterion unten ist durch einen automatischen Test belegt
- [ ] Befehlstexte zusammen ≤ 50 000 Bytes, Folge-Prompt-Einblendung ≤ 200 Zeichen, Vorher-/Nachher-Messung im CHANGELOG
- [ ] Gesamtsuite grün (ohne `skip`/`xfail`), `sync_skills.py --check` ohne Abweichung, Version 4.38.0 veröffentlicht
- [ ] Messung (Bytes je Befehl, Zeichen je Prompt vorher/nachher) als Kommentar an #740 und Epic #734

## Acceptance Criteria

- **AC-1:** Given alle `core/commands/*.md` / When ihre Summe gemessen wird / Then beträgt sie höchstens 50 000 Bytes
  - Test: tests/test_commands_slim_740.py::test_total_within_50kb

- **AC-2:** Given jeder einzelne Befehlstext / When seine Größe gemessen wird / Then ist er höchstens 8 000 Bytes groß und hält sein Budget aus der Tabelle ein
  - Test: tests/test_commands_slim_740.py::test_each_command_within_budget

- **AC-3:** Given jeder Befehl mit ausgelagertem Text / When Befehl und `docs/befehle/<name>.md` geprüft werden / Then nennt der Befehl den Hintergrund-Verweis, die Doku existiert und enthält den ausgelagerten Text wörtlich
  - Test: tests/test_commands_slim_740.py::test_background_link_and_moved_text

- **AC-4:** Given 10/20/30/40/50 / When nach Checkpoint-Gerüst, Positiv-/Negativ-Block und „/clear ist jetzt gefahrlos“ gesucht wird / Then kommen sie nicht mehr vor, die fachliche Zusammenfassung an den PO bleibt
  - Test: tests/test_commands_slim_740.py::test_scaffold_removed_summary_kept

- **AC-5:** Given die gekürzten Befehle / When `sync_skills.py --check` und der Alias-Abgleich laufen / Then melden beide keine Abweichung
  - Test: tests/test_commands_slim_740.py::test_skills_and_aliases_in_sync

- **AC-6:** Given der Hook-Report auf dem Stand nach der Änderung / When erster Prompt und Folge-Prompt je Phase gemessen werden / Then sind es höchstens 800 bzw. 200 Zeichen (ohne Auftragssatz)
  - Test: tests/test_hook_budget_740.py::test_prompt_budgets

- **AC-7:** Given der Vorher-Wert von rund 795 Zeichen je Prompt / When CHANGELOG 4.38.0 und `hook_report.py` geprüft werden / Then ist der Vorher-Wert dokumentiert und das Werkzeug liefert Tabelle und JSON
  - Test: tests/test_hook_budget_740.py::test_before_value_documented_and_report_formats

- **AC-8:** Given ein zweiter Prompt mit gleicher Sitzung, Workflow, Phase und gleichem nächsten Schritt / When `status_note` gebildet wird / Then enthält er nur die Kopfzeile (plus Auftragssatz); bei neuer Phase oder neuem Schritt wieder volle Regeln
  - Test: tests/test_hook_budget_740.py::test_status_note_debounce

- **AC-9:** Given kein `session_id` bzw. ein SessionStart mit clear, compact oder resume / When `status_note` gebildet wird / Then sind die Regelzeilen vollständig vorhanden, und die Kopfzeile steht in allen Fällen
  - Test: tests/test_hook_budget_740.py::test_status_note_failopen_and_reset

- **AC-10:** Given die Sperr-Meldungen der Gates und der SessionStart-Banner / When ihr Inhalt verglichen wird / Then sind sie außer dem Marker-Reset unverändert
  - Test: tests/test_hook_budget_740.py::test_gate_messages_and_banner_unchanged

- **AC-11:** Given `workflow.py chain <skill>` in den Zuständen Auto, Handoff, Stopp und Warten / When es läuft / Then druckt es genau eine Zeile `CHAIN=call|stop|handoff|wait` samt bisherigen Feldern
  - Test: tests/test_chain_740.py::test_chain_outputs

- **AC-12:** Given die alten Unterkommandos `autonomy`, `context`, `handoff` / When sie aufgerufen werden / Then arbeiten sie unverändert (keine Breaking Change)
  - Test: tests/test_chain_740.py::test_legacy_subcommands_unchanged

- **AC-13:** Given die Baseline `tests/fixtures/ablauf_740.json` / When die Ablaufschritte der neuen Befehle extrahiert werden / Then sind sie je Befehl eine Obermenge, außer den Ausnahmen der begründeten Liste
  - Test: tests/test_ablauf_paritaet_740.py::test_new_is_superset_of_baseline

- **AC-14:** Given die Ausnahmeliste / When sie geprüft wird / Then hat jeder Eintrag eine Begründung und verweist auf einen vorhandenen Ersatz (z. B. `chain`)
  - Test: tests/test_ablauf_paritaet_740.py::test_exceptions_justified

- **AC-15:** Given die angepassten Größenwächter und Wortlaut-Tests / When die Gesamtsuite läuft / Then ist sie grün ohne `skip`/`xfail`, und die Helfer-Regel (bleibt / Befehl+Doku / entfällt) ist je Test umgesetzt
  - Test: tests/ (Gesamtsuite), tests/test_commands_slim_674.py::test_every_command_has_budget

- **AC-16:** Given `.claude-plugin/plugin.json`, CLAUDE.md und CHANGELOG / When die Version gelesen wird / Then lautet sie überall 4.38.0
  - Test: tests/test_commands_slim_740.py::test_version_4_38_0

## Test Plan

Automatische Tests (jeweils an eine AC oben gebunden), im venv mit `pytest` und `pyyaml`:

- [ ] Test 1: GIVEN die ungekürzten Befehle WHEN `pytest tests/test_commands_slim_740.py` läuft THEN scheitern Summen-, Budget- und Gerüst-Tests (RED)
- [ ] Test 2: GIVEN die alte `status_note` WHEN `pytest tests/test_hook_budget_740.py` läuft THEN scheitern Prompt-Budget und Entprellung (RED)
- [ ] Test 3: GIVEN kein `chain` WHEN `pytest tests/test_chain_740.py` läuft THEN scheitert jeder Ausgabetest (RED)
- [ ] Test 4: GIVEN die Baseline vom Stand 4.37.0 WHEN `pytest tests/test_ablauf_paritaet_740.py` auf dem Ist-Stand läuft THEN ist sie grün (Selbstkonsistenz), nach der Kürzung bleibt sie grün
- [ ] Test 5: GIVEN alle Änderungen WHEN `pytest tests/` läuft THEN alles grün ohne `skip`/`xfail`

Dateien: `tests/test_commands_slim_740.py`, `tests/test_hook_budget_740.py`, `tests/test_ablauf_paritaet_740.py`, `tests/test_chain_740.py`.

## Architektur-Entscheidung (ADR)

- **ADR-Nr.:** keine
- **Rationale:** Fortsetzung der Kürzung nach #580/#674/#677/#678 und der Strategie aus Epic #734; `chain` bündelt vorhandene Unterkommandos, ohne Gate-Architektur zu ändern.
- **Alternative A, Linie „bytegleich“ beibehalten:** verworfen, 50 KB nicht erreichbar.
- **Alternative B, `chain`-Logik als Prosa-Baustein in `sync_skills.py`:** verworfen, vergrößert den Kontext je Aufruf.

## Changelog

- 2026-12-06: Erstfassung
