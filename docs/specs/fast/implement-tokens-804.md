# Mini-Spec: Entwickler-Agent ohne volle Testsuite (#804)

## Befund (Messung Server, 08.12.2026, 80 developer-agent-Läufe)

- 15,8 Mio. Neu-Tokens; davon 13,7 Mio. (87 %) Cache-Neuschreiben, 2,1 Mio. Output.
- 51 Momente mit > 5 min Pause zwischen zwei Agent-Schritten und danach ≥ 10k Cache-Neuschreiben:
  zusammen **5,5 Mio. Tokens (35 %)**. Ursache: der Prompt-Cache des Subagenten läuft nach 5 min ab,
  der ganze Verlauf wird neu geschrieben. Fast alle Pausen sind Läufe der **vollen Testsuite**
  (`pytest tests/` bzw. `qa_gate.py --run`, 5–16 min auf dem Server) oder Warten auf deren Ausgabe.
- `core/agents/developer-agent.md` Step 3 verlangt diesen vollen Lauf („Finaler Lauf durch das QA-Gate“);
  `50-implement` Step 8d lässt der Orchestrator ihn danach ohnehin noch einmal laufen.

## Was ändert sich

- `core/agents/developer-agent.md` Step 3: Der Agent führt **nur gezielte Tests** aus (Tests der Spec,
  Testdateien zu den geänderten Modulen), schreibt den letzten grünen gezielten Lauf nach
  `docs/artifacts/<workflow>/green-targeted.txt` und startet **nie** die volle Suite
  (`pytest tests/`, `qa_gate.py --run`) und wartet nie auf Hintergrundläufe. Begründung im Text:
  > 5 min Warten lässt den Cache ablaufen. Report nennt Datei und Zahl der gezielten Tests.
- `core/commands/50-implement.md` Step 3 (Prompt) und Step 4: GREEN-Artefakt ist
  `green-targeted.txt`; die volle Suite läuft genau einmal durch den Orchestrator in Step 8d
  (`qa_gate.py --run`, unverändert). Byte-Budget der Datei (`test_commands_slim_674`) bleibt eingehalten.
- Generierte Kopien (`skills/`, `.claude/agents/`) per Sync-Skripte; CHANGELOG, Version.

## Was darf sich nicht ändern

- `qa_gate.py --run` bleibt Pflicht vor Commit/Phase 8 (Stempel `qa_run_stamp`), Step 8d unverändert.
- Auto-GREEN (`workflow.py auto-green`) funktioniert mit dem gezielten Artefakt (≤ 30 min alt, grün,
  pytest-Ausgabe); keine Gate-Logik ändert sich.
- Step 8 / Adversary-Text (#794) unberührt.

## Test

- Doku-Test: developer-agent.md verbietet volle Suite und nennt `green-targeted.txt`; 50-implement
  Step 4 registriert `green-targeted.txt`; Step 8d enthält weiter `qa_gate.py --run`.
- Funktionstest: eine gezielte pytest-Ausgabe (`N passed in Xs`) besteht `auto-green`
  (validate_test_output, trusted=False).
- Bestehende Tests grün (`test_qa_run_require_404`, `test_commands_slim_674`, Sync-Checks).

## Übrige Ursachen (als Issues angelegt, nicht Teil dieser Änderung)

- #808: Folgeläufe des developer-agent je Issue (29 Läufe, 7,3 Mio., teils überlappend mit dieser Ursache und #794).
- #809: Werkzeug-Ausgaben im developer-agent (workflow.py, Read, Bash; rund 2 Mio. Tokens Kontext).
- Rest: erster Schritt je Lauf (Systemprompt + Auftrag, 1,9 Mio.) und Output (2,1 Mio.) — kein eigener Hebel.

## Nachmessung und Zielwert

Nach drei Issues mit phase6 auf dem neuen Stand: `token_report.py` + Pausen-Auswertung, Kommentar an #804.
Erfolg: Cache-Neuschreiben nach > 5 min Pause im developer-agent sinkt von heute 35 % auf unter 10 %
seiner Neu-Tokens; Neu-Tokens je developer-agent-Lauf (heute Ø 0,2 Mio.) sinken um mindestens 25 %.
