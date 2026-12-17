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
