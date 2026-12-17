# Context: issue-758-ac-ankreuzkaestchen

## Request Summary
Acceptance Criteria, die in der Spec mit Ankreuzkästchen geschrieben sind (`- [ ] **AC-1:** …`), erkennt das Framework nicht. Sie sollen wie Einträge ohne Kästchen zählen.

## Related Files
| File | Relevance |
|------|-----------|
| core/hooks/hook_utils.py:726-805 | `_AC_BULLET_RE`, `_AC_SPLIT_RE`, `extract_ac_entries`: einzige Stelle, die AC-Zeilen liest |
| core/hooks/adversary_dialog.py:121, :163, :170 | Checkliste für den Prüfer, nachgelagerte ACs |
| core/hooks/edit_gate.py:851 | AC-Prüfung vor Code-Edits |
| core/hooks/workflow.py:3545 | `check_spec_content` (Freigabe, `spec-check`, CI-Spec-Gate) |
| core/agents/spec-writer.md:114-117 | Vorlage zeigt selbst `- [ ] Criterion 1` ohne AC-Nummer |

## Existing Patterns
- Label-Varianten werden im gemeinsamen Muster ergänzt (zuletzt Scheiben-Label `AC-S6-1`), mit Test je Variante.
- `raw` bleibt für Bestandsformate byte-gleich (Fix F002).

## Dependencies
- Upstream: nur `re`
- Downstream: adversary_dialog, edit_gate, workflow, scripts/ci_spec_gate.py

## Existing Specs
- Keine eigene Spec zur AC-Erkennung; Herkunft im Kommentar bei `hook_utils.py:713`.

## Risks & Considerations
- Bliebe das Kästchen in `raw`, entstünde `- [ ] [ ] …` in der Checkliste und die Ausnahme für nachgelagerte ACs bräche.
- 13 Specs haben Kästchen mit AC-Verweis, alle außerhalb von `## Acceptance Criteria`; sie werden unverändert gelesen.

## Nachstellung (2026-12-17, Stand 12d84ebe)
- Spec mit `- [ ] **AC-1 (Lieferprobe):**` und `- [x] **AC-2:**`: `adversary_dialog.py parse` meldet „Keine Expected-Behavior-Punkte gefunden.“
- Dieselbe Spec plus `- **AC-3:**`: nur AC-3 wird geliefert, AC-1 und AC-2 fehlen ohne Meldung.

## Analysis

### Type
Bug

### Affected Files (with changes)
| File | Change Type | Description |
|------|-------------|-------------|
| core/hooks/hook_utils.py | MODIFY | Kästchen in beiden Mustern optional, aus `raw` entfernt |
| core/agents/spec-writer.md | MODIFY | Vorlage zeigt gültige `- **AC-1:** Given …`-Einträge |
| .claude/agents/spec-writer.md | Generat | `python3 scripts/sync_cloud_agents.py` |
| tests/test_ac_ankreuzkaestchen_758.py | CREATE | Tests je AC |

### Scope Assessment
- Files: 2 + Generat + 1 Testdatei
- Estimated LoC: rund +10/-6 App-Code, rund +130 Testcode
- Risk Level: LOW

### Technical Approach
Variante A: `(?:\[[ xX]\]\s+)?` nach `^-\s+` in beiden Mustern, `raw` ohne Kästchen. Alle Aufrufer bleiben unverändert.

Verworfen:
- B, Kästchen in `raw` behalten: doppeltes Kästchen in der Checkliste, Ausnahme für nachgelagerte ACs bricht.
- C, Kästchen im Spec-Gate ablehnen: zweiter Erkennungsweg, und die Schreibweise ist eindeutig lesbar. Keine ADR betroffen.

### Entscheidungen
- `[x]` in der Spec ist kein Beweis; jeder AC startet in der Checkliste offen.
- Eingerückte Kästchen-Zeilen und Listen mit `*` bleiben unerkannt wie bisher.
- Neu erkannte ACs unterliegen der Mindestlänge von 30 Zeichen. Im Repo gibt es keine betroffene Spec.

### Open Questions
- keine
