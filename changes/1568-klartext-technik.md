bump: minor
### Added — Klartext-Gate erkennt Technikwörter außer Git (#1568)
- Das Gate hält Antworten an, die PR-/Commit-Nummern, Testzahlen, Dateinamen, Pfade, Code-Bezeichner oder Workflow-Wörter (Gegenprüfung, Adversary, Briefing, Arbeitsordner, Spec, „Phase N“) enthalten; Issue-Nummern, Code in Backticks und die ⚙-Versionszeile bleiben frei.
- Ausgabevorlagen von `/30-write-spec`, `/40-tdd-red`, `/50-implement` ohne diese Wörter.
