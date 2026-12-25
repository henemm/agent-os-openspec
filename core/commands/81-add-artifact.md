# Add Test Artifact

Register a **REAL** test artifact (screenshot, log, API response, test output) for TDD workflow validation.

Hintergrund (Begründungen, Sonderfälle): `docs/befehle/81-add-artifact.md` im Plugin-Ordner — nur bei Bedarf lesen.

## Wiedereinstieg (`/81-add-artifact #<N>`, nach `/clear`)

Zuerst `python3 .claude/hooks/workflow.py resume 42` — das Artefakt landet im State des AKTIVEN Workflows; Stand in 2 Sätzen (die Phase bestimmt die Artefakt-Phase).

## Usage

1. **Save the artifact** to `docs/artifacts/[workflow-name]/`
2. **Register it** (Typen: `screenshot`, `email`, `api_response`, `log`, `test_output`, `ui_test_output`, `video`):
```bash
python3 .claude/hooks/workflow.py add-artifact screenshot \
    "docs/artifacts/[workflow]/screenshot.png" "Screenshot showing test failure: expected X but got Y" phase5_tdd_red
```

Artifacts MUST be real, non-empty, less than 24 h old and described. `phase5_tdd_red`: description shows failure (fail, error, assertion); `phase7_validate`: success (pass, success, verified).

## Shorthand: Mark RED Done

`python3 .claude/hooks/workflow.py mark-red "3 tests failed as expected"` bzw. `python3 .claude/hooks/workflow.py mark-ui-red "UI test assertion error"`
