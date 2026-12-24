bump: patch
### Fixed — Prüfstempel im Datei-Modus trägt absoluten Pfad (#1513)

- `qa_gate.py` speichert im Datei-Modus den Pfad der Ausgabedatei absolut. Vorher meldete Phase 7 `QA_STAMP=stale` („liegt außerhalb des Projekts“) und erzwang einen unnötigen zweiten Komplettlauf.
