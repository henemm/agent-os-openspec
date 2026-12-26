---
entity_id: qa-gate-selbstregistrierung-1648
type: module
created: 2026-12-26
updated: 2026-12-26
status: draft
version: "1.0"
tags: [qa_gate, adversary, auto-mode]
---

# qa_gate nimmt das Prüfprotokoll selbst auf (#1648)

## Approval

- [ ] Approved

## Purpose

Im Auto-Modus sperrt Claude Code die Hauptsitzung, wenn sie das Protokoll der Gegenprüfung selbst registriert und stempelt („Undermining Oversight“, Schritt 8c). Der Prüfer (`implementation-validator`) stempelt sein Protokoll bereits selbst (Step 6); die Registrierung übernimmt künftig `qa_gate.py --checklist` beim Aufruf. Die Hauptsitzung führt in 8c weder `add-artifact` noch `stamp` aus.

## Source

- **File:** `core/hooks/qa_gate.py` (`_finish`), `core/commands/50-implement.md` (Schritt 8c/8d), `core/agents/implementation-validator.md` (Step 6), `skills/50-implement/SKILL.md` (generiert)
- **Identifier:** `_finish`, neu `_register_dialog_artifact`

## Dependencies

| Entity | Type | Purpose |
|--------|------|---------|
| `workflow.py` (`_read_active`, `_save_active`) | module | Zustand des aktiven Workflows, `test_artifacts` |
| `adversary_dialog.validate_dialog_artifact_ex` | function | Gültigkeitsregeln unverändert |

## Scope

- **Affected Files:** `core/hooks/qa_gate.py`, `core/commands/50-implement.md`, `core/agents/implementation-validator.md`, `tests/test_qa_gate_selbstregistrierung.py`, generierte Skills
- **Estimated Changes:** ~25 LoC App-Code

## Implementation Details

Nach bestandener Checklisten-Prüfung in `_finish` (und nur dann) trägt `qa_gate` das Protokoll als Artefakt `adversary_dialog` (Phase `phase6b_adversary`) in `test_artifacts` des aktiven Workflows ein, falls ein Eintrag mit demselben Pfad noch fehlt (idempotent). Ein Fehler beim Eintragen bricht den Lauf nicht ab, sondern gibt eine Warnung aus. Die Regeln, wann ein Protokoll gültig ist (Stempel, Hashes, Alter, Vokabular), bleiben unverändert. Schritt 8c der Anleitung entfällt für die Hauptsitzung bis auf `required-files` und das Zitieren (Aufgabe des Prüfers); `set-verdict` bleibt wie bisher bei `qa_gate`.

## Expected Behavior

- **Input:** `qa_gate.py --run --checklist <gestempeltes, gültiges Protokoll>`
- **Output:** Verdict VERIFIED wie bisher; Protokoll ist danach als `adversary_dialog` registriert.
- **Side effects:** Eintrag in `test_artifacts` des aktiven Workflows.

## Known Limitations

- Ein ungestempeltes Protokoll bleibt abgelehnt; der Prüfer muss stempeln.

## Definition of Done

Fertig ist diese Änderung, wenn:

- [ ] Nach dem Lauf von `qa_gate --checklist` ist das Protokoll ohne weiteren Befehl der Hauptsitzung registriert
- [ ] Anleitung (Schritt 8c) und Prüfer-Anleitung nennen keinen Selbststempel der Hauptsitzung mehr
- [ ] Keine bestehende Funktion ist dabei kaputtgegangen (Regressionslauf grün)

## Acceptance Criteria

- **AC-1:** Given ein gültiges, vom Prüfer gestempeltes Protokoll und ein aktiver Workflow ohne registriertes Artefakt / When `qa_gate --checklist <Protokoll>` läuft / Then enthält `test_artifacts` genau einen Eintrag `adversary_dialog` mit diesem Pfad.
  - Test: tests/test_qa_gate_selbstregistrierung.py::test_checklist_registriert_artefakt
- **AC-2:** Given das Protokoll ist bereits registriert / When `qa_gate --checklist` erneut läuft / Then bleibt es bei genau einem Eintrag.
  - Test: tests/test_qa_gate_selbstregistrierung.py::test_registrierung_idempotent
- **AC-3:** Given ein ungültiges oder ungestempeltes Protokoll / When `qa_gate --checklist` läuft / Then bricht der Lauf wie bisher ab und registriert nichts.
  - Test: tests/test_qa_gate_selbstregistrierung.py::test_ungueltiges_protokoll_nicht_registriert
- **AC-4:** Given Schritt 8c in `50-implement.md` und Step 6 des Prüfers / When man sie liest / Then verlangt die Hauptsitzung dort weder `add-artifact adversary_dialog` noch `stamp`, und der Prüfer stempelt selbst.
  - Test: tests/test_qa_gate_selbstregistrierung.py::test_anleitung_ohne_selbststempel

## Test Plan

Automatische Tests (je an eine AC gebunden):
- `pytest tests/test_qa_gate_selbstregistrierung.py`
- Regression: `pytest tests/ -k "qa_gate or adversary_dialog" -n 4`

## Architektur-Entscheidung (ADR)

- **ADR-Nr.:** keine
- **Rationale:** Kleine Verlagerung innerhalb bestehender Gates; Alternative (SubagentStop-Hook registriert) verworfen, weil ein neuer Hook mehr Mechanik bringt als der vorhandene `qa_gate`-Aufruf.

## Changelog

- 2026-12-26: Initial spec created
