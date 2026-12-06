---
entity_id: feat-742-fast-track-standard
type: feature
created: 2026-12-06
updated: 2026-12-06
status: draft
version: "1.0"
workflow: feat-742-fast-track-standard
tags: [intake, validate, fast-track, token-haushalt, epic-734]
---

# Fast Track als Standard, schlanke Validierung (Issue #742, Epic #734 D)

## Approval

- [ ] Approved

## Purpose

Aufgaben laufen künftig standardmäßig im Fast Track; den vollen Prozess bekommen nur Änderungen mit echtem Risiko (Datenverlust, Sicherheit, Kundenwirkung), entschieden nach drei prüfbaren Ja/Nein-Fragen statt nach einer Punktsumme. Die Abschlussprüfung `/60-validate` startet statt vier Prüf-Agenten nur noch einen, der Testlauf läuft im Hauptkontext. Ziel ist weniger Token-Verbrauch je Issue (Epic #734), ohne bestehende Projekte zu brechen: Sie behalten den alten Umfang per Einstellung.

## Source

- **File:** `core/commands/00-intake.md`, `core/commands/60-validate.md`, `core/hooks/workflow.py`
- **Identifier:** Track-Entscheidung in `/00-intake`, Step 1 in `/60-validate`, `cmd_process_mode`, `intake_track_rule`, `validate_agents_mode`

## Dependencies

| Entity | Type | Purpose |
|--------|------|---------|
| `core/hooks/workflow.py::trusted_config` | function | Einzige Config-Quelle für `intake.track_rule` und `validate.agents` (wirft nie, liefert `{}` oder `None`) |
| `core/hooks/workflow.py::cmd_autonomy` | function | Vorbild für ein Auskunfts-Kommando: kein Gate, kein aktiver Workflow, Exit immer 0 |
| `core/hooks/qa_gate.py` | module | `--run` ist der Testlauf (Tests und Regression), bleibt unverändert |
| `scripts/sync_skills.py` | script | Erzeugt `skills/*/SKILL.md` aus `core/commands`; `--check` prüft den Gleichstand |
| `scripts/token_report.py` | script | Messung Neu-Tokens je Issue (#738), Grundlage der Vorher/Nachher-Zahlen |
| `docs/befehle/00-intake.md`, `docs/befehle/60-validate.md` | doc | Hintergrund-Doku; enthält künftig Einstellungen und die vier Agenten für `full` |
| `tests/test_commands_slim_740.py` (u. a. `_674/_677/_678`) | test | Byte-Budgets der Befehlstexte, müssen grün bleiben |
| `tests/test_intake_two_tracks_254.py`, `tests/test_intake_bugs_250a1.py`, `tests/test_skills_sync.py` | test | Struktur- und Sync-Tests der Befehlstexte, müssen grün bleiben |

## Scope

### Affected Files

| File | Change Type | Description |
|------|-------------|-------------|
| core/commands/00-intake.md | MODIFY | Drei Risikofragen mit Beispielen, „Fast Track ist Standard“, `process-mode`-Aufruf, Rückfallregel `score`, Ausgabezeile je Risikofrage |
| core/commands/60-validate.md | MODIFY | Step 1: Testlauf im Hauptkontext plus ein Prüf-Agent; Verweis auf Doku für `full` |
| core/hooks/workflow.py | MODIFY | `intake_track_rule()`, `validate_agents_mode()`, `cmd_process_mode`, Eintrag in `COMMANDS` |
| docs/befehle/00-intake.md | MODIFY | Schlüssel `intake.track_rule`, Begründung der Risikofragen |
| docs/befehle/60-validate.md | MODIFY | Abschnitt umbenannt in „Step 1: Voller Umfang (`VALIDATE_AGENTS=full`)“, Schlüssel `validate.agents` |
| docs/WORKFLOW_GUIDE.md | MODIFY | Z. 74–75: neue Einstufungsregel |
| docs/architektur.md | MODIFY | Z. 177: Validierung mit einem Prüf-Agent |
| templates/agent_orchestration.md | MODIFY | Z. 153: nicht mehr „4x Haiku“ |
| tests/test_autonomy_kette_472.py | MODIFY | Z. 94: neuer Ankersatz „Fast Track ist Standard“ |
| tests/test_foreground_checkers_83.py | MODIFY | Ein Prüf-Agent im Vordergrund statt vier |
| tests/test_fast_track_standard_742.py | CREATE | Tests zu den Acceptance Criteria |
| skills/00-intake/SKILL.md, skills/60-validate/SKILL.md | MODIFY | Generat via `python3 scripts/sync_skills.py` |
| CHANGELOG.md | MODIFY | Eintrag 4.39.0 mit Migrationshinweis |
| .claude-plugin/plugin.json, CLAUDE.md | MODIFY | Version 4.39.0 |

Die Root-`config.yaml` dieses Repos wird bewusst NICHT geändert (autarker Auftrag, wirksame Gate-Config, #622).

### Estimated Changes

- Files: 1 neu, ca. 15 geändert (davon 2 Generate)
- LoC: ca. +60 Code in `workflow.py`, ca. +150 Test, Rest Anweisungs- und Doku-Text

## Implementation Details

**1. Einstufung (`00-intake.md`).** Eine Tabelle mit drei Risikofragen: Datenverlust (Änderung löscht, überschreibt oder migriert dauerhafte Daten), Sicherheit (Anmeldung, Rechte, Secrets, Schutz-Gates/Guards, Netz-Freigaben), Kundenwirkung (Verhalten, das Kunden/Empfänger direkt sehen, oder Bruch einer veröffentlichten Schnittstelle). Je Frage ein Beispiel für „voller Prozess“ und eines für „Fast Track“. Alle Nein → Fast Track (`feature-fast`), unabhängig von der Größe; mindestens ein Ja → voller Prozess (`feature`); im Zweifel bei einer Risikofrage Ja. Der Ankersatz „Fast Track ist Standard“ steht wörtlich im Text; der Satz „Fast Track nur bei Summe 0“ entfällt im Standardpfad und steht nur noch in der `score`-Rückfallregel. Die Punkttabelle (0–6) bleibt und dient nur noch `--score` (Zeitschätzung, Modellwahl, Tiefe im vollen Prozess: Summe ≤3 Kontext und Analyse in einem Durchgang, 4–6 getrennt). Die STOPs der Bug-Vorprüfung und die Zeile „Immer menschlich bleiben …“ bleiben unverändert. Das Ausgabeformat der Intake-Bewertung bekommt je Risikofrage eine Zeile (Ja/Nein mit Begründung).

**2. Schlanke Validierung (`60-validate.md`, Step 1).** Der Hauptkontext führt `python3 .claude/hooks/qa_gate.py --run` selbst aus. Dazu genau ein Agent: `Agent(subagent_type="general-purpose", model="haiku", description="SPEC UND SCOPE CHECK", run_in_background=false, prompt=…)`. Er prüft jedes AC der Spec und den Umfang (Dateien außerhalb der Spec, mehr als 5 Dateien oder 250 LoC). Die vier alten Agent-Zeilen (TEST CHECK, SPEC COMPLIANCE, REGRESSION CHECK, SCOPE CHECK) stehen nicht mehr im Befehlstext, sondern nur noch in `docs/befehle/60-validate.md` im Abschnitt „Step 1: Voller Umfang (`VALIDATE_AGENTS=full`)“; der Befehlstext verweist für `full` dorthin. Adversary-Prerequisites, Step 2–4 und alles Weitere bleiben unverändert.

**3. `workflow.py process-mode`.** Auskunfts-Kommando nach Muster `cmd_autonomy`: kein Gate, kein aktiver Workflow nötig, Exit immer 0, wirft nie. Druckt genau zwei Zeilen `INTAKE_RULE=risk|score` und `VALIDATE_AGENTS=slim|full`. `intake_track_rule()` und `validate_agents_mode()` lesen über `trusted_config()` die Schlüssel `intake.track_rule` bzw. `validate.agents`. Nur der exakte String `score` bzw. `full` schaltet auf das alte Verhalten. Fehlender Schlüssel, anderer Wert, falscher Typ (Abschnitt kein dict), `trusted_config()` liefert `None` oder wirft → `risk` bzw. `slim`. Beide Befehlstexte rufen `python3 .claude/hooks/workflow.py process-mode` auf: bei `INTAKE_RULE=score` gilt die alte Regel (Fast Track nur bei Punktsumme 0, sonst voller Prozess), bei `VALIDATE_AGENTS=full` die vier Agenten aus der Hintergrund-Doku.

**4. Kein Breaking Change.** Konsumenten behalten den alten Umfang mit `intake: {track_rule: score}` und `validate: {agents: full}` in ihrer wirksamen Config. Die Schlüssel werden in `docs/befehle/00-intake.md`, `docs/befehle/60-validate.md` und im CHANGELOG (mit Migrationshinweis) beschrieben.

**5. Nachziehen.** Dateien laut Scope; Skills per `python3 scripts/sync_skills.py`; Version 4.39.0; die neuen Texte halten die Byte-Budgets aus #740 ein.

## Expected Behavior

- **Input:** Aufruf von `/00-intake` bzw. `/60-validate`; Aufruf `workflow.py process-mode`; Config mit oder ohne `intake.track_rule` / `validate.agents`.
- **Output:** `process-mode` druckt `INTAKE_RULE=…` und `VALIDATE_AGENTS=…`. Ohne Einstellung: `risk` und `slim`.
- **Side effects:** Keine. Das Kommando liest nur und verändert weder Workflow-State noch Config.

## Known Limitations

- Die Einstufung bleibt eine Anweisung an das Modell; kein Hook erzwingt sie. Die Absicherung ist „im Zweifel Ja“ bei den Risikofragen.
- Im Fast Track entfällt der Adversary; das ist gewollt (Epic-Leitlinie #734).
- Vorher/Nachher der Token-Messung ist erst mit dem Folge-Issue #741 belastbar; ein einzelner Nachher-Wert ist nur ein Hinweis.

## Definition of Done

Fertig ist diese Änderung, wenn:

- [ ] Jede Acceptance Criterion unten ist durch einen automatischen Test belegt
- [ ] Ein Auftrag ohne Datenverlust-, Sicherheits- oder Kundenrisiko wird von `/00-intake` als Fast Track eingestuft, auch wenn er groß ist; `/60-validate` startet dabei nur einen Prüf-Agent
- [ ] Ein Projekt mit `intake: {track_rule: score}` und `validate: {agents: full}` arbeitet weiter wie vor 4.39.0
- [ ] Die Version 4.39.0 ist veröffentlicht
- [ ] Messung dokumentiert: Vorher-Wert Median 968.610 Neu-Tokens je Issue (#700, #738, #739, #740; `scripts/token_report.py --since 2026-11-20 --baseline …`, Report vom 2026-12-06); der Nachher-Wert dieses Issues steht im Abschlusskommentar von #742 und wird bei #741 fortgeschrieben (Dokumentationsschritt, kein automatischer Test)
- [ ] Keine bestehende Funktion ist dabei kaputtgegangen (Regressionslauf grün)

## Acceptance Criteria

- **AC-1:** Given der Befehlstext `core/commands/00-intake.md` und der Skill `skills/00-intake/SKILL.md` / When der Text auf die Track-Entscheidung geprüft wird / Then nennen beide die drei Risikofragen (Datenverlust, Sicherheit, Kundenwirkung) mit je einem Beispiel „voller Prozess“ und „Fast Track“ sowie den Satz „Fast Track ist Standard“
  - Test: `tests/test_fast_track_standard_742.py::test_intake_nennt_risikofragen_und_standard`
- **AC-2:** Given der Befehlstext von `/00-intake` (Befehl und Skill) / When er geprüft wird / Then enthält er den Aufruf `workflow.py process-mode` und die Rückfallregel für `INTAKE_RULE=score` („Fast Track nur bei Summe 0“) sowie je Risikofrage eine Zeile im Ausgabeformat
  - Test: `tests/test_fast_track_standard_742.py::test_intake_process_mode_und_score_rueckfall`
- **AC-3:** Given der Befehlstext `core/commands/60-validate.md` (und Skill) / When Step 1 geprüft wird / Then steht dort genau ein Agent-Start (`SPEC UND SCOPE CHECK`, Haiku, `run_in_background=false`), der Testlauf `qa_gate.py --run` im Hauptkontext, und keine der Beschreibungen TEST CHECK, SPEC COMPLIANCE, REGRESSION CHECK, SCOPE CHECK
  - Test: `tests/test_fast_track_standard_742.py::test_validate_ein_agent_und_testlauf_im_hauptkontext`
- **AC-4:** Given `docs/befehle/60-validate.md` / When der Abschnitt „Step 1: Voller Umfang (`VALIDATE_AGENTS=full`)“ gelesen wird / Then enthält er die vier alten Agenten (TEST CHECK, SPEC COMPLIANCE, REGRESSION CHECK, SCOPE CHECK), und der Befehlstext verweist für `full` dorthin
  - Test: `tests/test_fast_track_standard_742.py::test_vier_agenten_nur_in_hintergrund_doku`
- **AC-5:** Given eine Config ohne `intake` und `validate` (oder ein Projekt ohne Config-Datei) / When `workflow.py process-mode` läuft / Then druckt es genau `INTAKE_RULE=risk` und `VALIDATE_AGENTS=slim` bei Exit 0
  - Test: `tests/test_fast_track_standard_742.py::test_process_mode_standard_ohne_config`
- **AC-6:** Given eine Config mit `intake.track_rule: score` und `validate.agents: full` / When `process-mode` läuft / Then druckt es `INTAKE_RULE=score` und `VALIDATE_AGENTS=full`; jeder Schlüssel wirkt einzeln
  - Test: `tests/test_fast_track_standard_742.py::test_process_mode_score_und_full`
- **AC-7:** Given kaputte Werte (`Score`, `" score"`, `true`, `1`, Liste), Abschnitte, die kein dict sind, eine unlesbare Config oder ein Fehler in `trusted_config()` / When `process-mode` läuft / Then gilt der Standard `risk`/`slim`, der Exit-Code ist 0 und es wird nichts geworfen
  - Test: `tests/test_fast_track_standard_742.py::test_process_mode_kaputte_werte_ergeben_standard`
- **AC-8:** Given die geänderten Befehlstexte / When `python3 scripts/sync_skills.py --check` läuft / Then sind alle Skills synchron zu `core/commands`
  - Test: `tests/test_fast_track_standard_742.py::test_skills_synchron`
- **AC-9:** Given die gekürzten und neuen Befehlstexte / When die bestehenden Struktur- und Budget-Tests laufen / Then bleiben sie grün (Regression: Byte-Budgets, zwei Start-Blöcke, Ankersatz „Fast Track ist Standard“, ein Prüf-Agent im Vordergrund)
  - Test: `tests/test_commands_slim_740.py` (gesamte Datei), `tests/test_autonomy_kette_472.py` (Z. 94, angepasst), `tests/test_foreground_checkers_83.py` (angepasst)
- **AC-10:** Given der Stand nach der Änderung / When die Root-`config.yaml` mit `origin/main` verglichen wird / Then ist sie unverändert
  - Test: `tests/test_fast_track_standard_742.py::test_root_config_unveraendert`

> Die Test-Zuordnung wird **bei der Spec-Erstellung** eingetragen, nicht nachträglich:
> Nach der Freigabe ist diese Datei eingefroren (#230) — jede Änderung verschiebt den
> PO-Briefing-Hash und blockt den Workflow-Abschluss. Stimmt der Testname später nicht
> mehr, gehört die Korrektur in die TDD-RED-Artefakte (`workflow.py add-artifact`),
> nicht in diese Datei.

## Test Plan

Automatische Tests (jeweils an eine AC oben gebunden):
- `pytest tests/test_fast_track_standard_742.py` (neu, AC-1 bis AC-8 und AC-10)
- `pytest tests/test_commands_slim_740.py tests/test_autonomy_kette_472.py tests/test_foreground_checkers_83.py tests/test_intake_two_tracks_254.py tests/test_skills_sync.py` (Regression, AC-9)

## Architektur-Entscheidung (ADR)

- **ADR-Nr.:** keine
- **Rationale:** Die Änderung folgt der Leitlinie des Epics #734 (Kontext-Fluss statt Abwehr-Härtung) und führt kein neues Architekturmuster ein: Das Auskunfts-Kommando folgt dem bestehenden Muster `cmd_autonomy`, die Einstellungen liegen in der vorhandenen Config.

## Changelog

- 2026-12-06: Initial spec created
