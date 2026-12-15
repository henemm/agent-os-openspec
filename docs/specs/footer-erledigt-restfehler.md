---
entity_id: footer-erledigt-restfehler
type: module
created: 2026-12-15
updated: 2026-12-15
status: draft
version: "1.0"
tags: [footer_gate, endstate, "#948"]
---

# Fußzeilen-Prüfung nennt dieselbe Zeile wie `endstate` (#948, Restfehler)

## Approval

- [ ] Approved

## Purpose

Steht „✅ Erledigt“ vor `phase8_complete`, beanstandet `footer_gate` die Zeile bereits. Die genannte Korrekturzeile weicht aber im Auto-Modus von `workflow.py endstate` ab (❗ statt ⏳). Beide sollen dieselbe Zeile liefern, damit die Übergabe an eine frische Sitzung nie den PO zu einem Befehl auffordert.

## Source

- **File:** `core/hooks/footer_gate.py`, `core/hooks/workflow.py`
- **Identifier:** `_done_line_hint`, `cmd_endstate`

## Dependencies

| Entity | Type | Purpose |
|--------|------|---------|
| `end_state`, `queue_end_args`, `deploy_mode`, `deploy_autonomous` | functions | Eingaben der Zeile |

## Scope

- **Affected Files:** `core/hooks/workflow.py`, `core/hooks/footer_gate.py`, `tests/test_footer_gate_948.py`
- **Estimated Changes:** ~25 LoC App-Code, Tests

## Implementation Details

```
workflow.py: neuer Helfer end_state_kwargs(data) -> dict
  = {"deploy": deploy_mode(), "autonomous": deploy_autonomous(), **queue_end_args(data)}
  (ohne Netzzugriff, wirft nie nach außen; bei Fehler leeres dict)
cmd_endstate: nutzt den Helfer für kw/queue (Verhalten unverändert)
footer_gate._done_line_hint: end_state(data, **end_state_kwargs(data))["line"]
Fehler/unklar -> None (Nachsicht wie bisher), Schleifenschutz unverändert.
```

## Expected Behavior

- **Input:** letzte Nachricht mit „✅ Erledigt“, aktiver Workflow in Phase 1–7
- **Output:** Exit 2, Meldung nennt exakt die `FOOTER=`-Zeile von `workflow.py endstate`
- **Side effects:** keine

## Known Limitations

Die Zeile wird ohne Netzabruf berechnet; Vorschlags-Zusätze betreffen nur Phase 8 und stehen dort nie im Hook.

## Definition of Done

- [ ] Jede AC ist durch einen automatischen Test belegt
- [ ] Im Auto-Modus nennt die Beanstandung in Phase 3, 6, 7 die ⏳-Zeile aus `endstate`
- [ ] Regressionslauf grün

## Acceptance Criteria

- **AC-1:** Given Auto-Modus und aktiver Workflow in Phase 3, 6 oder 7 / When die Nachricht „✅ Erledigt“ enthält / Then Exit 2 und die Meldung enthält wörtlich die `FOOTER=`-Zeile der Ausgabe von `workflow.py endstate` (Subprozess).
  - Test: tests/test_footer_gate_948.py::test_done_line_before_phase8_blocks_with_endstate_line
- **AC-2:** Given Phase 8, archivierter Workflow oder kein Workflow / When „✅ Erledigt“ steht / Then Exit 0.
  - Test: tests/test_footer_gate_948.py::test_done_line_in_phase8_exits_zero
- **AC-3:** Given dieselbe Runde / When die Beanstandung erneut greifen würde / Then Exit 0 (Schleifenschutz).
  - Test: tests/test_footer_gate_948.py::test_second_run_same_turn_exits_zero
- **AC-4:** Given `cmd_endstate` / When der Helfer eingeführt ist / Then ist die `endstate`-Ausgabe unverändert (bestehende Tests grün).
  - Test: tests/test_footer_gate_234.py

## Test Plan

- `pytest tests/test_footer_gate_948.py tests/test_footer_gate_234.py -n 4`

## Architektur-Entscheidung (ADR)

- **ADR-Nr.:** keine
- **Rationale:** Gemeinsamer Helfer statt Nachbau der Parameter im Hook, damit beide Stellen nicht wieder auseinanderlaufen.

## Changelog

- 2026-12-15: Initial spec created
