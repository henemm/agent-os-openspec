# Mini-Spec: Werkzeug-Ausgaben im developer-agent knapper (#809)

## Befund (Ausgangswert, Server, 08.12.2026)

Auswertung aller developer-agent-Transcripts seit 01.12.2026 (181 Läufe, alle Projekte), Zeichen der
Werkzeug-Ausgaben, die in den Kontext gehen (`scripts/tool_output_report.py --since 2026-12-01`):

| Posten | Aufrufe | Zeichen | Ø |
|---|---|---|---|
| Bash `sed` (fast nur `sed -n` zum Lesen) | 1096 | 5,33 Mio. | 4,9k |
| Read ohne Zeilenbereich (ganze Datei) | 307 | 4,66 Mio. | 15,2k |
| Bash `grep` | 1459 | 3,25 Mio. | 2,2k |
| Bash `cat` | 397 | 3,18 Mio. | 8,0k |
| Read mit Zeilenbereich | 494 | 2,09 Mio. | 4,2k |
| Bash pytest | 1554 | 1,71 Mio. | 1,1k |
| Bash `workflow.py`/`qa_gate` | 499 | 1,07 Mio. | 2,1k |
| gesamt | | 24,6 Mio. | 136k je Lauf |

**Größter Posten: Dateien lesen** (sed, cat, Read) mit 15,3 Mio. Zeichen (62 %). Ursache im Text:
`core/agents/developer-agent.md` Schritt 1 verlangt „Lies vollstaendig: Spec, Tests, betroffene Dateien“.

## Was ändert sich

1. `core/agents/developer-agent.md` Schritt 1 „Verstehen“: Spec und Testdateien der Spec ganz lesen
   (klein, Pflicht); betroffene Quelldateien **gezielt**: erst `grep -n` nach den Namen aus Spec und
   Tests, dann Read mit `offset`/`limit` (bzw. `sed -n a,bp`) um die Fundstellen; nie `cat` einer
   ganzen Datei, keine Datei zweimal lesen.
2. Neuer Abschnitt „Ausgaben knapp halten“ (gilt für den ganzen Lauf):
   - `grep` mit `-n` und Begrenzung (`-m`, `| head -n 40`), `-l` wenn nur die Datei gefragt ist.
   - Lange Befehlsausgaben in eine Datei, in den Kontext nur `tail`/`grep` daraus.
   - `workflow.py` ruft der Agent nicht auf (Workflow-Zustand ist Sache des Orchestrators); ausgenommen
     Befehle, die der Auftrag ausdrücklich nennt.
   - Nach einem Edit die Datei nicht erneut ganz lesen; das Edit-Ergebnis reicht.
3. Neues Messwerkzeug `scripts/tool_output_report.py`: liest Subagent-Transcripts
   (`~/.claude/projects/*/*/subagents/*.meta.json` + `.jsonl`), filtert nach Agent-Typ
   (Standard `developer`) und `--since`, gruppiert Werkzeug-Ausgaben (Read ganz/Bereich, Bash nach
   Befehl, workflow.py/qa_gate, pytest) und gibt Zeichen, Aufrufe, Ø und Läufe aus.
4. Generierte Kopien (`skills/`, `.claude/agents/`) per Sync-Skripte; CHANGELOG, Version (Patch).

## Was darf sich nicht ändern

- Schritt 3 (gezielte Tests, `green-targeted.txt`, Verbot der vollen Suite, #804) unverändert;
  `tests/test_developer_agent_targeted_804.py` bleibt grün.
- Keine Gate-Logik, kein `workflow.py`, kein `50-implement.md` (parallel #794).

## Test

- Doku-Test: developer-agent.md verlangt nicht mehr „vollstaendig“ lesen für betroffene Dateien,
  nennt `offset`/`limit` bzw. Zeilenbereich, `grep -n`, verbietet `cat` ganzer Dateien und
  `workflow.py`-Aufrufe ohne Auftrag.
- Funktionstest `tool_output_report.py` mit künstlichem Transcript im tmp-Verzeichnis
  (Read ganz/Bereich, Bash sed/workflow.py/pytest; fremder Agent-Typ wird ignoriert; `--since`).
- Bestehende Tests grün (Sync-Checks, #804-Tests).

## Nachmessung und Zielwert

Nach drei Issues mit phase6 auf dem neuen Stand: `tool_output_report.py --since <Release-Datum>`,
Kommentar an #809. Ziel: Lese-Zeichen (sed+cat+Read) je developer-agent-Lauf sinken von heute
Ø 84k um mindestens 30 %; Gesamt-Ausgabe je Lauf (heute 136k) sinkt.
