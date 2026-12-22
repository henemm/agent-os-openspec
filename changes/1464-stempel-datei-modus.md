bump: patch

### Fixed — Datei-Stempel gilt in /60-validate, kein zweiter Gesamtlauf (#1464)

- Der Datei-Modus von `qa_gate.py` schreibt `valid` und `code_sha256` in den Stempel.
- `workflow.py qa-stamp` akzeptiert einen Datei-Stempel, wenn `qa_gate.require_run` nicht `true` ist, die Ausgabe gültig war, die Ausgabedatei unverändert ist und der Code-Stand passt; mit `require_run: true` bleibt er abgewiesen.
