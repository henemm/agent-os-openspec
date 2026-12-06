# Tests ausfuehren

Starte den `test-runner` Agenten — eigener Agent-Typ, Start **ohne `model`** (#577):

```
Agent(subagent_type="test-runner", description="Tests ausfuehren", prompt="
  Fuehre die Tests aus, fasse zusammen (passed/failed/uebersprungen, Fehlermeldungen, Dateien).
  Kontext (falls Wiedereinstieg): affected_files und test_files aus dem Workflow-State.")
```

**Fallback, wenn der Typ fehlt:** test-runner → `agent-os-openspec:test-runner`, sonst `Agent(subagent_type="general-purpose", model="haiku", prompt="Lies zuerst .claude/agents/test-runner.md und folge ihr. …")`.

## Wiedereinstieg (`/82-test #<N>`, nach `/clear`)

Zuerst `python3 .claude/hooks/workflow.py resume 42`, Stand in 2 Sätzen; `affected_files` und `test_files` gehören in den Auftrag.

## Output Format

Ein Lauf mit 0 bestanden und ≥ 1 übersprungen ist nicht grün.

Erfolg: `Tests: X passed, Y failed, Z übersprungen` + `Status: Alles gruen`.
Failures:
```
Tests: X passed, Y failed, Z übersprungen
Fehlgeschlagen:
- TestClass.testMethod: [Fehlermeldung]
```

Vor Commit muessen ALLE Tests gruen sein.
