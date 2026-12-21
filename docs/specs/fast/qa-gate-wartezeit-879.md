# Mini-Spec: qa_gate zaehlt Wartezeit auf Rechnersperren nicht als BROKEN (#879)

Befund (Restock #299/#311): Der Projekt-Testbefehl nimmt zuerst Rechnersperren. Wartet er, laeuft
`run_timeout` ab, bevor ein Test startet; `run_and_capture` meldet `timed_out`, `_judge_run`
liefert `BROKEN:Timeout`. Zwei solche Abbrueche erreichen die Grenze, der PO muss `override` tippen.
Ursache: `run_and_capture` startet die Zeituhr mit dem Prozess, nicht mit dem ersten Test
(`core/hooks/qa_gate.py`, `run_and_capture` / `_judge_run`). #1033 deckt nur die Sperre des Gates selbst ab.

Loesung: Opt-in `qa_gate.start_signal: true`. Das Gate setzt `QA_GATE_START_FILE=<Pfad>`; der
Testbefehl legt die Datei an, sobald er die Sperren hat und die Tests beginnen. Davor zaehlt
nur `qa_gate.wait_timeout` (Standard 21600 s), danach wie bisher `run_timeout`.

## Acceptance Criteria
- **AC-1:** Given `start_signal: true` und ein Testbefehl, der laenger als `run_timeout` wartet und
  erst dann die Startdatei anlegt und gruen endet / When `--run` laeuft / Then ist das Urteil
  VERIFIED, nicht BROKEN:Timeout (Wartezeit zaehlt nicht gegen `run_timeout`).
- **AC-2:** Given `start_signal: true` und ein Befehl, der ohne Startdatei endet (Exit != 0) /
  When `--run` laeuft / Then meldet das Gate "NICHT GELAUFEN" mit Exit-Code 3, setzt keinen
  BROKEN-Verdict und keinen Stempel, und fordert zum erneuten Aufruf auf.
- **AC-3:** Given `start_signal: true`, Startdatei angelegt, danach Haenger ueber `run_timeout` oder
  Exit != 0 / When `--run` laeuft / Then bleibt es BROKEN (Timeout bzw. Exit-Code), Prozessgruppe beendet.
- **AC-4:** Given `wait_timeout` ueberschritten ohne Startdatei / When `--run` laeuft / Then wird
  die Prozessgruppe beendet, Meldung nennt die Wartegrenze klar, Ausgang NICHT GELAUFEN (Exit 3, kein Verdict).
- **AC-5:** Given `start_signal` nicht gesetzt / When `--run` laeuft / Then verhaelt sich das Gate
  wie bisher (Timeout ab Prozessstart, kein `QA_GATE_START_FILE` in der Umgebung).

## Was darf sich nicht aendern
- Urteil "rot gewinnt", Stempel, Belegdatei und `serial_run`-Sperre (#1033) bleiben unveraendert.
- Ohne Opt-in keine Verhaltensaenderung fuer bestehende Projekte.

## Manuelle Test-Schritte
Keine; automatisierte Tests in `tests/test_qa_gate_wartezeit_879.py` (echte Subprozesse in Sandbox).

## Inline-Test (wird waehrend Implementierung geschrieben)
- [ ] AC-1 bis AC-5 je ein Test mit `run_timeout`/`wait_timeout` von 1-3 s

## Scope
`core/hooks/qa_gate.py` (Opt-in `start_signal`, `wait_timeout`, Ausgang NICHT GELAUFEN),
neuer Test `tests/test_qa_gate_wartezeit_879.py`, Notiz `changes/879-qa-gate-wartezeit.md`,
Beschreibung der zwei Config-Schluessel in `docs/arbeitsweise.md`. Ca. 40 Zeilen App-Code.

## Definition of Done
- [ ] AC-1 bis AC-5 durch Tests belegt, betroffene qa_gate-Tests gruen
- [ ] Notizdatei und Doku-Absatz vorhanden

## Test Plan
Neuer Test mit echten Subprozessen gegen Sandbox (Muster `tests/test_qa_gate_run_345.py`),
zuerst rot; danach `pytest -n 4 tests/test_qa_gate*.py`.
