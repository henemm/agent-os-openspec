---
entity_id: ac-ankreuzkaestchen-758
type: module
created: 2026-12-17
updated: 2026-12-17
status: draft
version: "1.0"
workflow: issue-758-ac-ankreuzkaestchen
tags: [acceptance-criteria, hook_utils, bugfix]
---

# AC-Zeilen mit Ankreuzkästchen erkennen

## Approval

- [ ] Approved

## Purpose

Acceptance Criteria, die in der Spec mit Ankreuzkästchen stehen (`- [ ] **AC-1:** …`), werden bisher nicht erkannt. Prüfer, Edit-Gate und Spec-Prüfung sehen dann keine oder nur einen Teil der ACs. Diese Änderung behandelt solche Zeilen wie Einträge ohne Kästchen.

## Source

- **File:** `core/hooks/hook_utils.py`
- **Identifier:** `_AC_BULLET_RE`, `_AC_SPLIT_RE`, `extract_ac_entries`

## Dependencies

| Entity | Type | Purpose |
|--------|------|---------|
| core/hooks/adversary_dialog.py | module | Liest die ACs für die Prüf-Checkliste und die nachgelagerten ACs |
| core/hooks/edit_gate.py | module | Prüft vor Code-Edits, ob ACs vorhanden sind |
| core/hooks/workflow.py | module | `check_spec_content` für Freigabe, `spec-check` und CI-Spec-Gate |
| core/agents/spec-writer.md | agent | Vorlage für neue Specs, zeigt bisher Einträge ohne AC-Nummer |
| scripts/sync_cloud_agents.py | script | Erzeugt `.claude/agents/spec-writer.md` aus der Vorlage |

## Scope

- **Affected Files:** `core/hooks/hook_utils.py` (MODIFY), `core/agents/spec-writer.md` (MODIFY), `.claude/agents/spec-writer.md` (Generat), `tests/test_ac_ankreuzkaestchen_758.py` (CREATE)
- **Estimated Changes:** 2 Dateien plus Generat und eine Testdatei, rund +10/-6 Zeilen App-Code, rund +130 Zeilen Testcode

## Implementation Details

Variante A: In `_AC_BULLET_RE` und `_AC_SPLIT_RE` folgt auf `^-\s+` ein optionales Kästchen `(?:\[[ xX]\]\s+)?`. Das Kästchen gehört nicht zu `raw`, dort steht wie bisher nur Label und Text. Alle Aufrufer bleiben unverändert. Die Mindestlänge von 30 Zeichen gilt auch für neu erkannte Einträge. Die Vorlage in `core/agents/spec-writer.md` zeigt künftig `- **AC-1:** Given … / When … / Then …`, das Generat wird mit `python3 scripts/sync_cloud_agents.py` neu erzeugt.

Verworfen: B (Kästchen in `raw` behalten) ergäbe `- [ ] [ ] …` in der Checkliste und bräche die Ausnahme für nachgelagerte ACs. C (Kästchen im Spec-Gate ablehnen) schüfe einen zweiten Erkennungsweg, obwohl die Schreibweise eindeutig lesbar ist.

## Expected Behavior

- **Input:** Zeilen unter `## Acceptance Criteria`, mit oder ohne `[ ]`, `[x]`, `[X]`, mit oder ohne Fettschrift.
- **Output:** Je AC ein Eintrag mit Label und Text, in Reihenfolge der Spec, ohne Kästchen.
- **Side effects:** Jeder AC startet in der Prüf-Checkliste offen, auch bei `[x]` in der Spec, denn ein Haken in der Spec ist kein Beweis.

## Known Limitations

- Eingerückte Kästchen-Zeilen und Listen mit `*` bleiben unerkannt wie bisher.
- Bereits erzeugte Checklisten laufender Arbeiten wachsen nicht nach.
- Nach einem Plugin-Update können zu kurze Kästchen-ACs in Projekten neu gemeldet werden. Im Repo ist keine Spec betroffen.

## Definition of Done

Fertig ist diese Änderung, wenn:

- [ ] Jede Acceptance Criterion unten ist durch einen automatischen Test belegt
- [ ] `adversary_dialog.py parse` listet eine Spec mit Kästchen-ACs vollständig statt „Keine Expected-Behavior-Punkte gefunden“
- [ ] Keine bestehende Funktion ist dabei kaputtgegangen (Regressionslauf grün)

## Acceptance Criteria

- **AC-1:** Given eine Spec nur mit `- [ ] **AC-1 (Lieferprobe):** …` und `- [x] **AC-2:** …` / When `adversary_dialog.py parse` läuft / Then werden beide Punkte gelistet statt „Keine Expected-Behavior-Punkte gefunden“
  - Test: tests/test_ac_ankreuzkaestchen_758.py::test_parse_listet_kaestchen_acs
- **AC-2:** Given eine gemischte Spec mit und ohne Kästchen (`[ ]`, `[x]`, `[X]`, ohne Fettschrift, Scheiben-Label AC-S6-1) / When `extract_ac_entries` liest / Then kommen alle Einträge in Reihenfolge, Label und Text ohne Kästchen
  - Test: tests/test_ac_ankreuzkaestchen_758.py::test_gemischte_spec_alle_eintraege_in_reihenfolge
- **AC-3:** Given eine Prüf-Checkliste aus einer solchen Spec / When sie erzeugt wird / Then gibt es je AC genau ein Kästchen und alle sind offen, auch bei `[x]` in der Spec
  - Test: tests/test_ac_ankreuzkaestchen_758.py::test_checkliste_ein_offenes_kaestchen_je_ac
- **AC-4:** Given `- [ ] **AC-3 (nachgelagert):** …` / When die Spec gelesen und die Checkliste erzeugt wird / Then ist der AC als nachgelagert erkannt und in der Checkliste so gekennzeichnet
  - Test: tests/test_ac_ankreuzkaestchen_758.py::test_nachgelagerter_kaestchen_ac_gekennzeichnet
- **AC-5:** Given eine freigegebene Spec nur mit Kästchen-ACs / When Edit-Gate und `spec-check` prüfen / Then sperrt das Gate nicht wegen fehlender ACs und `spec-check` meldet keinen fehlenden AC-Eintrag, ein Kästchen-AC unter 30 Zeichen wird von beiden als zu kurz gemeldet
  - Test: tests/test_ac_ankreuzkaestchen_758.py::test_gate_und_spec_check_akzeptieren_kaestchen_acs
- **AC-6:** Given Einträge ohne Kästchen, eingerückte Unterpunkte und Kästchen außerhalb von `## Acceptance Criteria` / When `extract_ac_entries` liest / Then ist das Ergebnis unverändert gegenüber dem Stand vor der Änderung
  - Test: tests/test_ac_ankreuzkaestchen_758.py::test_bestandsformate_unveraendert
- **AC-7:** Given die Vorlage in `core/agents/spec-writer.md` / When ihr Acceptance-Criteria-Abschnitt gelesen wird / Then enthält er nummerierte Einträge, die `extract_ac_entries` erkennt, und das Generat `.claude/agents/spec-writer.md` stimmt überein
  - Test: tests/test_ac_ankreuzkaestchen_758.py::test_spec_writer_vorlage_enthaelt_erkennbare_acs

## Test Plan

Automatische Tests (jeweils an eine AC oben gebunden):
- `pytest tests/test_ac_ankreuzkaestchen_758.py`
- Regressionslauf der bestehenden Tests zu `hook_utils`, `adversary_dialog`, `edit_gate` und `workflow`

## Architektur-Entscheidung (ADR)

- **ADR-Nr.:** keine
- **Rationale:** Kleine Fehlerbehebung an einem gemeinsamen Muster, keine neue Architektur. Die verworfenen Varianten stehen oben in den Implementation Details.

## Changelog

- 2026-12-17: Initial spec created
