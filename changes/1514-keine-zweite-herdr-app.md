bump: patch

### Fixed — Keine zweite Herdr-App auf den Macs des PO (#1514)

- `bash_gate` blockt auf macOS jeden Start einer weiteren Herdr-App („Testfenster“): `HERDR_APP_HOME=… herdr-app up|open|run`, `open -a Herdr` (auch `-na`, `-n -a`) und `…/Herdr.app/Contents/MacOS/Herdr` als Kommandowort, auch hinter `env` und `&&`. Die Meldung nennt den erlaubten Weg (`herdr-app check`, `herdr-app shot` vom laufenden Fenster); Override hebt die Regel nicht auf. Erwähnungen in Argumenten (`echo`, `grep`, Commit-Messages) und Linux bleiben frei.
- Leitstand-Rolle und `docs/bedienung.md` verbieten das Testfenster und nennen den Ersatzweg: falsche Ansicht → Beleg „ausstehend“, der Leitstand nennt es dem PO.
