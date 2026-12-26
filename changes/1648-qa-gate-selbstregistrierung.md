bump: patch

### Fixed — qa_gate registriert das Prüfprotokoll selbst (#1648)

- `qa_gate.py --checklist` trägt ein gültiges Prüfprotokoll nach bestandener Prüfung selbst als Artefakt `adversary_dialog` ein (idempotent; ein Fehler dabei gibt nur eine Warnung aus).
- Schritt 8c in `/50-implement`: Die Hauptsitzung führt nur noch `required-files` aus und registriert oder stempelt das Protokoll nicht mehr selbst; das Stempeln bleibt Aufgabe des Prüfers. Damit sperrt der Auto-Modus die Hauptsitzung an dieser Stelle nicht mehr.
