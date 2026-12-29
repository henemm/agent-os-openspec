bump: minor

### Removed — Commit-, Merge- und CI-Sperren des Phasen-Ablaufs (#1712, Teil 2)

- `bash_gate.py` sperrt Commits nicht mehr nach Adversary-Verdict, Dialog-Nachweis, QA-Stempel oder Rebase-Stand, kein Merge-Riegel, keine Sperre für Freigabe-Marker, Workflow-State oder Simulator-Beleg mehr. Die Schutzprüfungen (Secrets, Zugangsdaten, Hauptordner, Gate-Config, Abhängigkeits-Ordner, Sitzungsregeln, Stop-Lock, Pflicht-Dateien) bleiben.
- CI-Prüfungen `spec-gate` und `adversary-gate` entfallen samt `scripts/ci_spec_gate.py`, `scripts/ci_adversary_gate.py` und ihren Vorlagen; `setup.py` installiert nur noch `.claude/scripts/ship.py`.
- `ship.py` committet keinen Adversary-Dialog und keinen „Spec-Gate: skip“-Vermerk mehr und setzt immer `Closes #<N>`.
- Migration: In Projekten bleiben vorhandene `.github/workflows/spec-gate.yml` und `adversary-gate.yml` stehen; zum Abschalten die beiden Dateien löschen (und die Pflicht-Prüfung `spec-gate` im Branch-Schutz austragen).
