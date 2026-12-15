---
entity_id: no_build_ausgang_926
type: module
created: 2026-12-15
updated: 2026-12-15
status: draft
version: "1.0"
tags: [workflow, no-build, abandon, "#926"]
---

# Ausgang „nichts bauen" in allen Phasen vor dem Abschluss (#926)

## Approval

- [ ] Approved

## Purpose

Entscheidet der PO nach Beginn der Umsetzung (phase6, 6b, 7) „keine Auslieferung", gibt es heute keinen Ausgang: `no-build` ist gesperrt, die Fußzeile zeigt keinen Weg, `finish` scheitert zwangsläufig. Diese Änderung öffnet den vorhandenen Ausgang (`no-build` → `/99-reset` → `abandon`) für alle Phasen vor `phase8_complete` und gleicht die widersprüchliche Doku von `abandon` an.

## Source

- **File:** `core/hooks/workflow.py`
- **Identifier:** `_NO_BUILD_PHASES`, `cmd_no_build`, `next_step`, `cmd_abandon` (Docstring)

## Dependencies

| Entity | Type | Purpose |
|--------|------|---------|
| `footer_gate` / `endstate` | Hook | Fußzeile nennt `/99-reset #N`, sobald `next_step` es liefert |
| `skill_gate.py` | Hook | sperrt nur `70-deploy`; `99-reset` bleibt für Claude aufrufbar |
| `core/commands/99-reset.md` | Command | wählt bei `no_build_reason` `abandon` statt `finish` |

## Scope

- **Affected Files:** `core/hooks/workflow.py`, `core/commands/80-workflow.md`, `core/commands/99-reset.md`, `tests/test_no_build_exit_424.py`; Doku `docs/befehle/{10-context,20-analyse,30-write-spec,80-workflow,fusszeile}.md`, `README.md`, `CHANGELOG.md`, Versions-Bump, generierte Skills (`sync_skills.py`)
- **Estimated Changes:** ~10 Zeilen App-Code, Rest Doku und Tests

## Implementation Details

```
1. _NO_BUILD_PHASES um phase6_implement, phase6b_adversary, phase7_validate erweitern
   (Kommentar auf #926 angepasst). next_step() liefert dort bei gesetztem no_build_reason
   "/99-reset" (Prüfung steht bereits vor Escalation und Direkt-Schritt).
2. cmd_no_build: BLOCKED-Text nennt nur noch phase8_complete/idle als gesperrt
   ("Ab phase8_complete ist der Workflow abgeschlossen").
3. cmd_abandon: Verhalten unverändert (Begründung Pflicht, jede Phase vor 8);
   Docstring und 80-workflow.md (core + docs/befehle) sagen "jede Phase vor phase8_complete".
4. 99-reset.md: Hinweis, dass ab phase6 vorhandener Code (Worktree/PR) nicht automatisch
   verworfen wird.
5. Doku: no-build in 10-context, 20-analyse, 30-write-spec, fusszeile (docs/befehle), README:217.
```

## Expected Behavior

- **Input:** `workflow.py no-build --reason "<Grund>"` in phase1..phase7 (inkl. 6b)
- **Output:** Marker gesetzt; `next_step` = `/99-reset`; Fußzeile (⏳ im Auto-Modus, sonst ❗ Du) nennt `/99-reset #N`; `/99-reset` ruft `abandon` auf und archiviert mit Status `abandoned` und sichtbarem Grund, ohne Verdict.
- **Side effects:** keine; kein Abschluss über `no-build` möglich, in `phase8_complete`/`phase0_idle` bleibt es gesperrt (Exit 1, Feld ungesetzt).

## Known Limitations

- Code, der vor dem Ausgang schon im Worktree oder PR liegt, wird nicht automatisch verworfen.

## Definition of Done

Fertig ist diese Änderung, wenn:

- [ ] Jede Acceptance Criterion unten ist durch einen automatischen Test belegt
- [ ] Ein Workflow in phase6, 6b und 7 lässt sich per `no-build` und `/99-reset` archivieren, die Fußzeile nennt jeweils den Weg
- [ ] Keine bestehende Funktion ist dabei kaputtgegangen (Regressionslauf grün)

## Acceptance Criteria

- **AC-1:** Given ein Workflow in phase6_implement, phase6b_adversary oder phase7_validate / When `no-build --reason` ausgeführt wird / Then Exit 0, `no_build_reason` gesetzt und `next_step` liefert `/99-reset`.
  - Test: tests/test_no_build_exit_424.py::test_no_build_ab_phase6_ausgang
- **AC-2:** Given ein Workflow in phase8_complete oder phase0_idle / When `no-build --reason` ausgeführt wird / Then Exit 1 und `no_build_reason` bleibt ungesetzt.
  - Test: tests/test_no_build_exit_424.py::test_no_build_ab_phase8_gesperrt
- **AC-3:** Given `no_build_reason` gesetzt in jeder Phase phase1..phase7 (inkl. 6b) / When die Fußzeile erzeugt wird / Then nennt sie `/99-reset #N` als Ausgang.
  - Test: tests/test_no_build_exit_424.py::test_fusszeile_nennt_99_reset_alle_phasen
- **AC-4:** Given `no_build_reason` gesetzt in jeder Phase phase1..phase7 / When `abandon --reason` läuft / Then wird der Workflow mit Status `abandoned` archiviert und der Grund bleibt lesbar.
  - Test: tests/test_no_build_exit_424.py::test_abandon_archiviert_alle_phasen
- **AC-5:** Given der skill_gate-Hook / When Claude `99-reset` aufruft (auch im Auto-Modus) / Then wird der Aufruf nicht gesperrt.
  - Test: tests/test_no_build_exit_424.py::test_skill_gate_laesst_99_reset_durch
- **AC-6:** Given die Doku in core/commands und docs/befehle / When nach `abandon` und `no-build` gesucht wird / Then sagt keine Stelle mehr „nur bis phase5", und 10-context, 20-analyse, 30-write-spec und fusszeile nennen `no-build`.
  - Test: tests/test_no_build_exit_424.py::test_doku_widerspruchsfrei

## Test Plan

Automatische Tests (jeweils an eine AC oben gebunden):
- `pytest tests/test_no_build_exit_424.py tests/test_skills_sync.py tests/test_endstate_abgleich_927.py`
- der bisherige Test `test_no_build_ab_phase6_schlaegt_fehl` wird durch AC-1/AC-2 ersetzt

## Architektur-Entscheidung (ADR)

- **ADR-Nr.:** keine
- **Rationale:** Erweiterung einer Konstante im bestehenden Ausgang (Variante A der Analyse); Alternativen (nur `abandon` dokumentieren, neuer Befehl `abort`) bringen Zweitweg oder neuen Begriff.
