# Mini-Spec: fix-792-token-phasen

Issue: #792 (Epic #734)

## Messung (Ausgangslage, 08.12.2026, alle Sitzungen dieses Rechners)

`scripts/token_report.py` ordnet 46,4 von 49,6 Mio. Neu-Tokens der Phase „vor-workflow“ zu.
Ursache: Phasen stammen nur aus dem wörtlichen Kommandotext `workflow.py phase phaseN_…`
der Hauptsitzung. Nicht erkannt werden `$WF phase …` (43 Aufrufe), `workflow.py start`
(setzt die Startphase selbst), `auto-approve`, und Sitzungen, die einen laufenden Workflow
nach Übergabe/`/clear` fortsetzen (kein Phasenkommando in der neuen Sitzung).
Phase aus dem `phase_log` der Workflow-Zustände je Issue gerechnet: 32,7 Mio. in Phasen,
12,0 Mio. in Sitzungen ohne Issue, 1,8 Mio. Issue ohne Workflow-Zustand, nur 3,0 Mio.
echt vor dem Start. „Vor-workflow“ ist damit zu ~94 % ein Zuordnungsfehler.

## Abgrenzung (Entscheidung Tech Lead, abgestimmt mit der steuernden Sitzung des Epics #734)

- Der Auftrag lautete: erst messen, dann die **eine** Maßnahme mit der größten Wirkung. Die Messung
  widerlegt die Annahme des Tickets: echte Vorarbeit vor dem Start sind nur 3,0 Mio. (Median 64.000
  je Issue), „doppeltes Einlesen vor dem Start“ durch Developer-Agenten nur 0,08 Mio. Eine Spar-Maßnahme
  an dieser Stelle hätte kaum Wirkung. Die Maßnahme mit der größten Wirkung ist deshalb, die Messung
  zu berichtigen: jede weitere Spar-Entscheidung des Epics stützt sich auf diese Phasen-Zahlen.
- Die echten großen Posten (phase6 developer-agent ~6,0 Mio., phase7 general-purpose ~4,0 Mio.,
  phase6b Adversary ~3,1 Mio.) legt die steuernde Sitzung als eigene Issues an; sie werden **nicht** in #792 gebaut
  (Rückmeldung der steuernden Sitzung vom 08.12.2026).
- **Nachmessung** (Teil der Auslieferung, kein Code): nach dem Fix Kommentar an #792 und #734 mit
  korrigierter Aufschlüsselung Phasen × Akteure, Median je Issue gegen 378.676 (Basis #738 und
  Nachmessung 2 neu gerechnet). Erwartung: der Median je Issue bleibt gleich, weil der Fix nur die
  Phasen-Zuordnung ändert, nicht die Issue-Zuordnung; das wird im Kommentar so benannt.

## Was ändert sich

- Neue Funktion `phase_log_index(workflow_dirs)`: je Issue `#N` die sortierten
  `(entered_at, phase)` aus `phase_log` aller Workflow-Zustände (`*.json` und `_archive/*.json`;
  Issue aus `issue_number`, sonst aus dem Namen wie bei `issue_ways`). Unlesbare Dateien,
  Einträge ohne gültigen Zeitstempel oder Phase werden übersprungen.
- `collect(..., workflow_dirs=None)`: Mit `workflow_dirs` bestimmt sich die Phase einer Nachricht so:
  1. Issue der Nachricht per bestehender Issue-Zuordnung (`issue_of`).
  2. Hat dieses Issue einen Phasenverlauf: letzter Eintrag mit `entered_at <= ts`; liegt `ts` vor dem ersten Eintrag → `vor-workflow`.
  3. Sonst Rückfall auf die bisherige Kommandotext-Erkennung; ergibt sie `vor-workflow`, heißt die Zeile `ohne Workflow` (Sitzung/Issue ohne Workflow-Zustand, keine Vorarbeit).
- `main()` übergibt die Workflow-Ordner (`--workflows` bzw. Default) auch an `collect`.
- Docstring nennt die neue Quelle der Phasen und die Zeile `ohne Workflow`.

## Was darf sich nicht ändern

- `collect(dirs, …)` ohne `workflow_dirs` liefert exakt das bisherige Ergebnis (bestehende Tests).
- Je-Issue-Tabelle, Modelltabelle, Basiswert (`--baseline`) und Spalte „Weg“ bleiben unverändert.
- Nur Standardbibliothek; Werkzeug bleibt reines Lesen (kein Hook/Gate, schreibt nichts).
- `scripts/ship.py` und `scripts/ci_spec_gate.py` werden nicht angefasst.

## Manuelle Test-Schritte

1. `python3 scripts/token_report.py --md` im Worktree: Zeile `vor-workflow` deutlich kleiner, Zeilen `ohne Workflow` und Phasen sichtbar, Summe unverändert.

## Inline-Test (wird während Implementierung geschrieben)

- [ ] Fortsetzungs-Sitzung ohne Phasenkommando, Workflow-Zustand mit `phase_log` → Nachrichten landen in der Phase aus `phase_log`, nicht `vor-workflow`.
- [ ] Nachricht vor dem ersten `entered_at` → `vor-workflow`.
- [ ] Sitzung ohne Issue/ohne Zustand → `ohne Workflow`.
- [ ] `$WF phase`-Sitzung mit Zustand → richtige Phase.
- [ ] Ohne `workflow_dirs` → altes Verhalten; Summe der Neu-Tokens gleich zwischen alt und neu.
- [ ] Kaputte/fremde JSON-Datei im Workflow-Ordner wird übersprungen.
