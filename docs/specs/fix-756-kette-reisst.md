---
entity_id: fix-756-kette-reisst
type: bugfix
created: 2026-12-06
updated: 2026-12-06
status: draft
version: "1.0"
workflow: fix-756-kette-reisst
tags: [workflow, herdr, handoff, auftrag, gate, bugfix, epic-734]
---

# Auftragskette reißt nicht mehr ab: Übergabe nur aus der Hauptsitzung (Issue #756)

## Approval

- [ ] Approved

## Purpose

Eine autarke Auftragskette (`739,740,742,741`) blieb am 2026-12-06 rund 80 Minuten stehen. Ursache laut Protokollen: Ein Prüf-Teilagent von `/60-validate` rief `workflow.py chain` bzw. `handoff --start` auf, erzeugte so eine Doppelsitzung, und der abgekoppelte Läufer `handoff-cleanup` schloss anschließend das Pane der echten Hauptsitzung. Neu: (1) Teilagenten dürfen keine Übergabe und keine Kette starten, (2) der Läufer schließt nur, wenn die Nachfolgerin noch existiert, (3) das Abhaken eines Issues im Auftrag gilt in allen Kopien des Auftrags.

## Source

- **File:** `core/hooks/bash_gate.py`, `core/hooks/herdr_bridge.py`, `core/hooks/hook_utils.py`
- **Identifier:** `main()` (Schutzprüfungen neben 1b/1c) in `bash_gate.py`, dazu `_git_segments` (definiert in `hook_utils.py`, in `bash_gate.py` importiert); `run_handoff_cleanup` (mit `_hc_settled`, `_hc_handed_over`, `_hc_pane_info`, `_hc_close`) in `herdr_bridge.py`; `auftrag_mark_done` (mit `auftrag_path`, `read_auftrag`, `write_auftrag`) in `hook_utils.py`

## Dependencies

| Entity | Type | Purpose |
|--------|------|---------|
| `bash_gate.main` | function | Kern-Gate (PreToolUse Bash); neue Schutzprüfung kommt dort neben 1b/1c, kein neuer Hook |
| `hook_utils.get_tool_input` / `_STDIN_PAYLOAD` | function / state | Hält die ganze Hook-Eingabe; `agent_id` wird daraus gelesen, kein neuer Lesepfad |
| `hook_utils._git_segments` | function | Zerlegt das Kommando in Segmente für die Token-Prüfung |
| `hook_utils.block` | function | Exit 2 mit Klartext |
| `herdr_bridge._hc_pane_info` | function | `pane get <id>`; liefert `{}` bei Fehler oder fehlender Pane (Existenzprüfung) |
| `herdr_bridge._hc_close` | function | Schließt die Vorgängerin; bleibt unverändert |
| `hook_utils.auftrag_mark_done`, `auftrag_path`, `atomic_write_text`, `read_state_text` | function | Abhaken, Pfad der eigenen Kopie, atomares Schreiben und Lesen der Auftragsdateien |
| `workflow.py chain` (#740, 4.38.0) | function | Verlässt sich auf die Sperre aus dieser Spec; die Sperre wird unabhängig davon gebaut, der Befehl muss dafür nicht existieren |
| docs/specs/fix-700-handoff-same-reset.md, docs/specs/feat-694-handoff-tab.md | spec | Vorarbeit (Übergabe am Phasenwechsel, Läufer `handoff-cleanup`) |
| Issue #756, #734 (Leitlinie Flow vor Abwehr), #694, #696, #613, #740 | issue | Auftrag, Leitlinie, Vorarbeiten, Parallelarbeit |

## Scope

### Affected Files

| File | Change Type | Description |
|------|-------------|-------------|
| core/hooks/bash_gate.py | MODIFY | Neue Schutzprüfung früh in `main()`: `agent_id` gesetzt UND ein Segment ruft `workflow.py` mit `handoff` + `--start` oder mit `chain` auf, dann `block()` |
| core/hooks/herdr_bridge.py | MODIFY | `run_handoff_cleanup`: unmittelbar vor `_hc_close` Existenzprüfung der Nachfolgerin (`me`) |
| core/hooks/hook_utils.py | MODIFY | `auftrag_mark_done`: zusätzlich alle weiteren Kopien abhaken |
| tests/test_fix_756_kette.py | CREATE | Tests zu allen ACs, inkl. Kettentest mit Fake-herdr |
| CHANGELOG.md | MODIFY | Patch-Eintrag mit Verweis auf #756 |
| .claude-plugin/plugin.json | MODIFY | Patch-Version (4.37.1; 4.38.1, falls #740 vorher ausgeliefert ist) |
| CLAUDE.md | MODIFY | Versionszeile auf dieselbe Version |

Nicht angefasst (Out of Scope, parallel läuft #740): `core/commands/*`, `core/agents/*`, `skills/*`. Ebenfalls unverändert: `workflow.py` (`cmd_handoff`, `_handoff_same_start`), `hooks/hooks.json`.

### Estimated Changes

- Files: 3 Hook-Dateien, 1 Testdatei, 3 Versions-/Doku-Dateien
- LoC: ca. +380/-5 (Code ca. 80 bis 120, Tests ca. 250 bis 300)
- Risk Level: mittel bis hoch (Kern-Gate und Hook-Code in allen Konsumenten); Gegenprüfung nach dem Adversary-Limit des Repos (nach dem ersten VERIFIED ist Schluss, bei BROKEN genau eine weitere Runde)

## Implementation Details

**Belegter Ablauf (UTC, 2026-12-06).** 09:03 führt ein Prüf-Teilagent `workflow.py chain 60-validate` aus (`STARTED=yes`) und erzeugt die Doppelsitzung w38:p7. Der Teilagent erbt die Umgebung der Hauptsitzung (`HERDR_PANE_ID=w38:p5`), der Vermerk `handoff_same.pane` nennt also die echte Sitzung. 09:05 schließt die echte Sitzung die Doppelsitzung. 09:06 schließt der von der Doppelsitzung gestartete Läufer `handoff-cleanup w38:p5` den Tab der echten Sitzung, die mit ⏳ idle auf Hintergrundarbeit wartet. Am selben Tag Wiederholung in w3C (`chain 50-implement` aus einem Teilagenten). Nebenbefund: Der Auftrag liegt je Arbeitsbereich als eigene Kopie, eine zweite Kopie zeigte weiter `NEXT=739`.

**Erkennung eines Teilagenten (empirisch belegt).** Probelauf mit eigenem PreToolUse-Hook: Die Hook-Eingabe der Hauptsitzung enthält weder `agent_id` noch `agent_type`; die eines `general-purpose`-Teilagenten enthält beide. Die Doku nennt `agent_id` als „Unique identifier for the subagent or in-process teammate the hook fires in“; `agent_type` ist auch in einer Hauptsitzung mit `claude --agent <name>` gesetzt. Entscheidung: Erkennungsmerkmal ist allein ein nicht leeres `agent_id`, `agent_type` wird bewusst nicht verwendet (Fehlalarm bei `--agent`-Hauptsitzungen). Mit dem Env-Weg `CLAUDE_TOOL_INPUT` (Tests) gibt es kein `agent_id`, dort bleibt alles erlaubt.

1. **Sperre in `bash_gate.py`.** Neue Schutzprüfung neben 1b/1c in `main()`: gilt ohne aktiven Workflow und bei `framework_disabled()`. Ein Segment aus `_git_segments` zählt als Treffer, wenn ein Token auf `workflow.py` endet und danach `handoff` mit `--start` (auch `--same --start`) oder `chain` folgt. Bei `agent_id` aus `_STDIN_PAYLOAD` und Treffer: `block("BLOCKED: Übergabe nur aus der Hauptsitzung; Teilagenten starten keine Sitzungen.")`. Kein Override-Ausweg, weil ein Teilagent nie einen legitimen Grund hat. Schlichte Token-Prüfung, keine Anti-Umgehungs-Mechanik: Es ist eine Leitplanke gegen Versehen im Sinn der Leitlinie „Flow vor Abwehr“ (Epic #734). Die Sperre kann nicht in `workflow.py` selbst sitzen, weil Teilagenten die Umgebung der Hauptsitzung erben und nur die Hook-Eingabe `agent_id` trägt.
2. **Läufer in `herdr_bridge.py`.** In `run_handoff_cleanup` wird nach `_hc_settled` und `_hc_handed_over`, unmittelbar vor `_hc_close`, `_hc_pane_info(binary, me)` aufgerufen. Ist das Ergebnis leer, schreibt der Läufer `handoff-cleanup: Nachfolgerin <me> existiert nicht mehr, nichts geschlossen` ins Log (`_pp_log`) und schließt nichts. Sonst unverändert (`_hc_close`). Der Läufer bleibt fail-open und stumm, Rückgabe immer 0.
3. **Auftrag in `hook_utils.py`.** `auftrag_mark_done` hakt wie bisher die eigene Kopie ab und geht danach alle weiteren Kopien durch (`.claude/auftrag/*.json` und `.claude/auftrag.json` im Haupt-Repo). In jeder wird nur das Statusfeld des Eintrags mit der Nummer auf `done` gesetzt; Besitzer-Vermerk, Zeitstempel, Reihenfolge und alle anderen Felder bleiben unverändert; Schreiben atomar (`atomic_write_text`). Symlinks, nicht lesbare, kaputte und fremdformatige Dateien werden übersprungen; die Funktion wirft nie. Rückgabe True, wenn in mindestens einer Kopie abgehakt wurde (so funktioniert `queue done` auch aus einer Sitzung ohne eigene Kopie), sonst False.
4. **Version.** Patch auf dem dann aktuellen Hauptstand: vor der Implementierung `origin/main` prüfen; 4.37.1 bei 4.37.0, 4.38.1 falls #740 (4.38.0) vorher ausgeliefert ist. CHANGELOG-Eintrag mit Verweis auf #756.

## Expected Behavior

- **Input:** Bash-Aufruf aus einem Teilagenten mit `workflow.py handoff … --start` oder `workflow.py chain …`; Läuferstart mit nicht mehr vorhandener Nachfolgerin; `queue done <n>` (bzw. `auftrag_mark_done`) in einer von mehreren Auftragskopien
- **Output:** Teilagent-Aufruf endet mit Exit 2 und Klartext; Läufer schließt nichts und loggt; die Nummer steht in allen Kopien auf `done`
- **Side effects:** Keine weiteren; Hauptsitzung, `handoff` ohne `--start`, `status`, `context` sowie ein Läufer mit vorhandener Nachfolgerin verhalten sich wie bisher

## Known Limitations

Bewusst akzeptiert:

- **Kurzzeitiger herdr-Fehler.** `_hc_pane_info` liefert `{}` auch bei einem kurzzeitigen herdr-Fehler. Dann schließt der Läufer die Vorgängerin nicht (fail-safe: lieber ein Pane zu viel offen als eines zu wenig). Rückfall: `herdr_bridge.py handoff-cleanup <pane>` ist vorhanden und schließt sie nachträglich.
- **Reichweite von `agent_id`.** Empirisch belegt ist `agent_id` nur für `general-purpose`-Teilagenten. Für Hintergrund-Teilagenten und Forks nennt es die Doku ebenfalls; ein Beleg liegt nicht vor. Die Sperre ist eine Leitplanke gegen Versehen, keine Abwehr gegen absichtliche Umgehung.
- **Fall „Doppelsitzung lebt noch, Vorgängerin arbeitet weiter“.** Die Existenzprüfung allein deckt ihn nicht ab (Beleg 10:27 in w3C); dafür ist die Sperre an der Quelle da. Beide Maßnahmen gehören zusammen.
- Der Echtlauf mit herdr ist hier nicht ausführbar; belegt ist er gegen ein Fake-Binary.

**Kein Breaking Change, kein Migrationsbedarf:** Hauptsitzungen, bestehende Befehle, Zustandsdateien und Auftragsformat bleiben unverändert; neue Sperre und Prüfungen greifen nur bei gesetztem `agent_id` bzw. fehlender Nachfolgerin, das erweiterte Abhaken schreibt nur ein bereits vorhandenes Feld.

## Definition of Done

Fertig ist diese Änderung, wenn:

- [ ] Jede Acceptance Criterion unten ist durch einen automatischen Test belegt
- [ ] Eine Auftragskette mit mehreren Phasen-Übergaben startet das nächste Issue, auch wenn ein Teilagent versucht, selbst eine Sitzung zu starten (Beleg: Kettentest AC-12)
- [ ] Eine Hauptsitzung wird nie vom Läufer geschlossen, wenn die Nachfolgerin fehlt (Beleg: AC-5)
- [ ] Regressionslauf `pytest tests/` grün, kein `pytest.skip` zur Entschärfung, `python3 -m py_compile` auf allen drei Hook-Dateien, Version veröffentlicht

## Acceptance Criteria

- **AC-1 (Sperre: Übergabe-Start):** Given eine Hook-Eingabe mit nicht leerem `agent_id` / When `bash_gate.py` einen Bash-Aufruf `workflow.py handoff --start` oder `workflow.py handoff --same --start` prüft / Then Exit-Code 2 und Klartext „Übergabe nur aus der Hauptsitzung; Teilagenten starten keine Sitzungen“
  - Test: tests/test_fix_756_kette.py::test_subagent_handoff_start_is_blocked

- **AC-2 (Sperre: Kette):** Given eine Hook-Eingabe mit nicht leerem `agent_id` / When `bash_gate.py` einen Bash-Aufruf `workflow.py chain 60-validate` prüft / Then Exit-Code 2 mit demselben Klartext
  - Test: tests/test_fix_756_kette.py::test_subagent_chain_is_blocked

- **AC-3 (Sperre ohne Workflow, ohne Ausweg):** Given ein Teilagent ohne aktiven Workflow (bzw. bei `framework_disabled()`) und mit gültigem Override-Token / When er `workflow.py chain x` oder `handoff --start` aufruft / Then Exit-Code 2 (Sperre gilt ohne Workflow, der Override öffnet sie nicht)
  - Test: tests/test_fix_756_kette.py::test_block_applies_without_workflow_and_ignores_override

- **AC-4 (Negativfälle Sperre):** Given eine Hook-Eingabe ohne `agent_id` (Hauptsitzung, auch über `CLAUDE_TOOL_INPUT`) / When dieselben Befehle `handoff --start`, `handoff --same --start`, `chain x` laufen / Then Exit-Code 0 (unverändert erlaubt); und Given ein Teilagent / When er `handoff` ohne `--start`, `status` oder `context` aufruft / Then Exit-Code 0; und Given ein leeres `agent_id` / When `handoff --start` läuft / Then Exit-Code 0
  - Test: tests/test_fix_756_kette.py::test_main_session_and_harmless_subagent_commands_allowed

- **AC-5 (Läufer: Nachfolgerin fehlt):** Given Fake-herdr, bei dem `pane get <me>` fehlschlägt bzw. `{}` liefert, die Vorgängerin ist ruhig und übergeben / When `herdr_bridge.py handoff-cleanup <prev>` läuft (Ablauf vom 2026-12-06 nachgestellt) / Then gibt es keinen `pane close`-Aufruf, das Log enthält `handoff-cleanup: Nachfolgerin <me> existiert nicht mehr, nichts geschlossen`, der Exit-Code ist 0
  - Test: tests/test_fix_756_kette.py::test_cleanup_skips_close_when_successor_missing

- **AC-6 (Läufer: Nachfolgerin vorhanden):** Given dieselbe Lage, aber `pane get <me>` liefert eine Pane / When der Läufer läuft / Then genau ein `pane close <prev>` wie bisher und keine Log-Zeile „existiert nicht mehr“
  - Test: tests/test_fix_756_kette.py::test_cleanup_closes_predecessor_when_successor_exists

- **AC-7 (Abhaken in allen Kopien):** Given zwei Auftragskopien A (Ursprung) und B mit derselben Nummer offen / When `auftrag_mark_done(root, n)` aus Sitzung B läuft / Then steht die Nummer in B und in A auf `done` und der Rückgabewert ist True
  - Test: tests/test_fix_756_kette.py::test_mark_done_updates_all_copies

- **AC-8 (Nur das Statusfeld, Besitzer-Vermerk bleibt):** Given Kopie A mit eigenem Besitzer-Vermerk, Zeitstempeln und weiteren offenen Issues / When die Nummer aus B abgehakt wird / Then unterscheidet sich A byte-genau nur im Status dieser einen Nummer (Besitzer-Vermerk, Zeitstempel, andere Einträge unverändert)
  - Test: tests/test_fix_756_kette.py::test_mark_done_keeps_foreign_copy_otherwise_unchanged

- **AC-9 (Robustheit des Abhakens):** Given im Auftragsordner ein Symlink, eine kaputte JSON-Datei und eine fremdformatige Datei / When `auftrag_mark_done` läuft / Then werden diese Dateien nicht verändert, die Funktion wirft nicht und hakt die gültigen Kopien ab; ohne Treffer in irgendeiner Kopie ist der Rückgabewert False; Given nur die Altdatei `.claude/auftrag.json` / Then wird sie ebenfalls abgehakt
  - Test: tests/test_fix_756_kette.py::test_mark_done_skips_symlink_broken_and_foreign_files

- **AC-10 (Sitzung ohne eigene Kopie):** Given eine Sitzung ohne eigene Auftragskopie, aber mit einer fremden Kopie, die die Nummer enthält / When `auftrag_mark_done` läuft / Then Rückgabewert True und die fremde Kopie ist abgehakt
  - Test: tests/test_fix_756_kette.py::test_mark_done_from_session_without_own_copy

- **AC-11 (Hauptsitzung unverändert, Teilagent-Fall Kette):** Given Hauptsitzung und Teilagent im Gate-Test mit realer Hook-Eingabe-JSON auf stdin / When beide `workflow.py handoff --same --start` senden / Then lässt das Gate die Hauptsitzung durch und sperrt den Teilagenten (belegt die Erkennung über `agent_id` im stdin-Weg, nicht nur über Env)
  - Test: tests/test_fix_756_kette.py::test_agent_id_detected_via_stdin_payload

- **AC-12 (Kette Ende zu Ende):** Given Fake-herdr und Fake-`claude`, ein Auftrag mit Issue A und Issue B, A durchläuft zwei Phasen-Übergaben (je Übergabe eine Nachfolgerin, Läufer schließt die Vorgängerin) / When A abgeschlossen wird / Then startet Issue B in einer frischen Sitzung, A steht in der Ursprungskopie des Auftrags auf `done`, und kein Pane der aktuellen Sitzung wurde geschlossen
  - Test: tests/test_fix_756_kette.py::test_chain_two_handoffs_then_next_issue_starts

- **AC-13 (Version und Doku):** Given `CHANGELOG.md`, `.claude-plugin/plugin.json` und `CLAUDE.md` / When sie gelesen werden / Then führt der CHANGELOG die neue Patch-Version mit Verweis auf #756, und plugin.json sowie die CLAUDE.md-Versionszeile nennen dieselbe Version
  - Test: tests/test_fix_756_kette.py::test_changelog_and_version_consistent

## Test Plan

Automatische Tests in tests/test_fix_756_kette.py, jeweils an eine AC gebunden, ohne Netzwerk, mit tmp-Projekt, Subprozess-Aufruf der Hooks und einem Fake-herdr über `HERDR_BIN_PATH` (Helfer analog zu den bestehenden Tests zu #694/#696; für Subprozess-Tests `cwd=tmp_path`).

Gruppen:

- (a) Gate: GIVEN Hook-Eingabe mit `agent_id` WHEN `handoff --start`, `handoff --same --start`, `chain x` THEN Exit 2; GIVEN keine `agent_id` THEN Exit 0; GIVEN Teilagent WHEN `handoff` ohne `--start`, `status`, `context` THEN Exit 0 (AC-1 bis AC-4, AC-11)
- (b) Läufer: GIVEN Fake-herdr ohne Pane `me` WHEN `handoff-cleanup <prev>` THEN kein `pane close`, Log-Zeile; GIVEN Pane vorhanden THEN `pane close` wie bisher (AC-5, AC-6)
- (c) Auftrag: GIVEN mehrere Kopien WHEN Abhaken aus B THEN A und B `done`, A sonst unverändert; Symlink, kaputte und fremdformatige Datei übersprungen; Sitzung ohne eigene Kopie (AC-7 bis AC-10)
- (d) Kette: GIVEN Issue A mit zwei Phasen-Übergaben WHEN A abgeschlossen THEN Issue B startet und A ist in der Ursprungskopie abgehakt (AC-12)
- (e) Version: GIVEN CHANGELOG, plugin.json, CLAUDE.md THEN gleiche neue Patch-Version, Verweis auf #756 (AC-13)

Läufe:

- `pytest tests/test_fix_756_kette.py` (RED zuerst, dann GREEN)
- Regressionslauf: `pytest tests/`
- `python3 -m py_compile core/hooks/bash_gate.py core/hooks/herdr_bridge.py core/hooks/hook_utils.py`

## Architektur-Entscheidung (ADR)

- **ADR-Nr.:** keine
- **Rationale:** Fehlerbehebung innerhalb bestehender Bausteine: neue Schutzprüfung im vorhandenen Kern-Gate (kein neuer Hook, keine Config), Vorsichtsprüfung im vorhandenen Läufer, erweitertes Abhaken in der vorhandenen Auftragsfunktion. Verworfen: Sperre in `workflow.py` (kein Unterscheidungsmerkmal im Prozess, Umgebung wird vererbt), Erkennung über `agent_type` (Fehlalarm bei `--agent`-Hauptsitzungen) und zusätzliche Anti-Umgehungs-Mechanik (widerspricht der Leitlinie „Flow vor Abwehr“, Epic #734). Reversibel: Entfernen der drei Ergänzungen stellt das alte Verhalten wieder her.

## Changelog

- 2026-12-06: Initial spec created
