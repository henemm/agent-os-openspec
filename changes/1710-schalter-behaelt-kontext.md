bump: patch

### Fixed — Ablauf-Schalter behält Kontext-Leeren und Leitstand (#1710)

- `framework: enabled: false` (bzw. `OPENSPEC_FRAMEWORK=off`) schaltet nur noch den Ablauf ab (Phasen, Spec-Pflicht, TDD-, Freigabe- und Footer-Gate, Stop-Lock, Sitzungs-Banner).
- Kontext-Sicherung und Selbst-Leeren, die Wartet-auf-dich-Meldung, das Selbstschließen und die Leitstand-Hooks laufen in solchen Projekten jetzt wie überall sonst.
- Der Leitstand verlangt in Projekten ohne Ablauf keine Freigabewörter (`approved`, `go`, `auto-approve`) mehr.
