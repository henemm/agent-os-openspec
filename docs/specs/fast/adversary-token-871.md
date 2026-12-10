# Mini-Spec: adversary-token-871 (Issue #871)

Die Gegenprüfung (phase6b, Agent `implementation-validator`) war in der Schlussmessung
von Epic #734 der größte Token-Posten: 2,27 Mio. Neu-Tokens seit 08.12.2026, 1,25 Mio.
allein beim Prüfer. Ziel: aufschlüsseln, wofür er sie braucht, dann gezielt kürzen,
ohne die Prüftiefe zu senken.

## Messung (Stand 09.12.2026, 25 Prüfer-Läufe seit 08.12., lokale Protokolle)

| Posten | Menge | Anteil an Neu-Tokens (3,02 Mio.) |
|---|---|---|
| Ausgabe (Befund- und Dialogtext, Dialog-Datei mehrfach umgeschrieben) | 0,54 Mio. | 18 % |
| Neuaufbau des Zwischenspeichers nach Pause > 5 min (8 Nachrichten in 6 Läufen, je ≈ 68 Tsd.) | 0,55 Mio. | 18 % |
| Werkzeug-Ergebnisse gelesen (Dateien/Diffs 1,26 Mio. Zeichen = 62 % des Volumens; Tests nur 6 %) | ≈ 0,5 Mio. | ≈ 17 % |
| Start und übrige Nachrichten | Rest | Rest |

Ursachen mit Beleg (Lauf `wortlaut-tests-827`, 402 Tsd. Neu-Tokens, 45 Nachrichten):
- Vier Neuaufbauten à 64–85 Tsd. nach dem Warten auf einen im Hintergrund laufenden
  Gesamtlauf (Polling mit `sleep`/`until`, Turn-Ende „Suite läuft noch“); der Gesamtlauf
  lief zweimal, obwohl sich der Baum nicht änderte.
- Dateien erst komplett ausgegeben, dann Bereiche per `sed` erneut; Ergebnisdateien
  (`tool-results`) per Read nachgeladen (35–46 Tsd. Zeichen je Lauf).
- Dialog-Datei dreimal neu geschrieben.

## Entscheidung

Alternative „Prüfer verkürzen (weniger Runden, kein Gesamtlauf, kleineres Modell)“ verworfen:
senkt die Prüfqualität. Gewählt: Verschwendung entfernen, Prüfumfang bleibt.

## Scope

- In: neues Messwerkzeug `scripts/pruefer_report.py` (Aufschlüsselung wiederholbar,
  für die Nachmessung); Abschnitt „Token-Disziplin“ in `core/agents/implementation-validator.md`
  samt Generat `.claude/agents/`; doppelte Regelzeile 8 entfernen; Test, CHANGELOG, Version.
- Out: Gates/Hooks, Rundenzahl, Modell, Orchestrator-Ablauf (`50-implement`), Phase 7.

## Was darf sich nicht ändern

Pflichten des Prüfers: Gesamtlauf über `qa_gate.py --run`, Belege je Checklistenpunkt,
jede Datei aus `required-files` zitiert, Stempel, mindestens 2 Runden bei hohem Risiko,
Early-Agreement-Skepsis.

## Acceptance Criteria

- AC-1: `scripts/pruefer_report.py` liest Subagent-Protokolle vom Typ `implementation-validator`
  und weist je Lauf und gesamt aus: Nachrichten, Neu-Tokens, Anteil Ausgabe, Anteil
  Neuaufbau nach Pause > 300 s (nur Lücken zwischen Assistent-Nachrichten), Ergebnisvolumen je
  Werkzeugklasse (Dateien lesen, git, Tests, Dialog, Suche, Read).
  Ein Fixture-Protokoll liefert genau die erwarteten Zahlen; fremde Agenttypen zählen nicht.
- AC-2: Die Prüfer-Anweisung enthält den Abschnitt „Token-Disziplin“ (Gesamtlauf genau einmal
  und blockierend ohne Polling; Zweitlauf nur bei geändertem Baum; Diff einmal lesen, nie
  Datei ganz ausgeben und erneut bereichsweise lesen; Ausgaben begrenzen; keine
  `tool-results`-Dateien nachladen; Dialog-Datei einmal schreiben; Befehle bündeln).
  Alle unter „Was darf sich nicht ändern“ genannten Pflichten stehen weiterhin darin;
  Quelle und Generat `.claude/agents/` sind gleich.
- AC-3: Nachmessung: nach 3 weiteren Issues mit Prüferlauf Werte mit `pruefer_report.py`
  an #871 posten (Ziel: Neuaufbau-Anteil < 5 %, Neu-Tokens je Lauf Median unter 80 Tsd.).
  Vermerk in Memory.

## Test Plan

- `tests/test_pruefer_report_871.py`: Fixture-Protokolle (Prüfer mit Lücke, Prüfer ohne,
  fremder Typ) → Zahlen laut AC-1; Anweisung: Abschnitt vorhanden, Pflichtbezeichner
  (`required-files`, `stamp`, `qa_gate.py --run`) erhalten, Generat gleich Quelle.
- Ganze Suite grün.

## Definition of Done

AC-1 bis AC-3 (AC-3 als Memory-Termin), Suite und CI grün, Version veröffentlicht.
