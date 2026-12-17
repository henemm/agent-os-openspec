# Erprobung #1157 – Protokoll #758

## Bauen
**Störende Sperren und Anweisungen**
- Commit nach GREEN mit vorangestelltem `cd <Worktree> && …` geblockt: „BLOCKED: Adversary verdict missing or not VERIFIED. Run adversary validation first.“ Ohne `cd` greift die Ausnahme für den Ticket-Zweig (#444). Die Meldung nennt diesen Grund nicht.
- Die Skills setzen `WF="python3 …/workflow.py"` und rufen `$WF`: unter zsh „no such file or directory: python3 …/workflow.py“.

**Beim Start fehlende Information**
- `uebergabe.md` fehlte (Klären-Sitzung vorzeitig geschlossen). Ersatz waren die automatische Übergabe, Spec und Kontext-Datei; inhaltlich fehlte für das Bauen nichts.
- Die automatische Übergabe sagte nichts zur Erprobung und zur Rolle Bauen (kam als Nachricht, nachdem die Tests schon begonnen waren) und nichts dazu, dass Spec, Briefing und Kontext uncommittet waren.
- Testumgebung (venv) nicht genannt, neu angelegt.

**Überflüssig wirkende Schritte**
- Step 2 von `/50-implement` (Kontext über Explore-Teilagenten laden) ausgelassen: Stellen waren für die RED-Tests schon gelesen.

## Prüfen
**Störende Sperren und Anweisungen**
- `qa_gate.py --run`: „ERROR: Kein Testbefehl konfiguriert: qa_gate.test_command in config.yaml setzen“. Ausweg: Suite direkt, Ausgabedatei an `qa_gate.py` (Datei-Modus, meldet sich als veraltet).
- Gesamtlauf auf macOS: 43 rot in `test_evidence_gate_447.py` (`FileNotFoundError: … 'git'`), ohne Bezug zum Ticket; zweiter Volllauf nötig (je 10 bis 12 min).
- Commit der Protokolle: „BLOCKED — Branch ist 1 Commit(s) hinter origin/main.“ Rebase mit Konflikt in CHANGELOG.md, dabei neu nummeriert auf 4.67.2.
- `/60-validate` verlangt `qa-stamp`; ohne `test_command` immer `QA_STAMP=none`, `--run` geht dann nicht.

**Beim Start fehlende Information**
- Testumgebung nicht genannt, erneut neu angelegt.
- Dass der Hauptstand während der Prüfung 4.67.1 vergeben hat, meldete nichts von selbst.

**Überflüssig wirkende Schritte**
- Step 3 von `/60-validate` (docs-updater): Doku war schon vollständig.
