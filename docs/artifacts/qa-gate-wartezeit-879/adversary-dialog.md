# Adversary Dialog — qa-gate-wartezeit-879
Spec: docs/specs/fast/qa-gate-wartezeit-879.md
Datum: 2026-12-22 00:35

## Checkliste
- [x] **AC-1:** Given `start_signal: true` und ein Testbefehl, der laenger als `run_timeout` wartet und erst dann die Startdatei anlegt und gruen endet / When `--run` laeuft / Then ist das Urteil VERIFIED, nicht BROKEN:Timeout (Wartezeit zaehlt nicht gegen `run_timeout`).
- [x] **AC-2:** Given `start_signal: true` und ein Befehl, der ohne Startdatei endet (Exit != 0) / When `--run` laeuft / Then meldet das Gate "NICHT GELAUFEN" mit Exit-Code 3, setzt keinen BROKEN-Verdict und keinen Stempel, und fordert zum erneuten Aufruf auf.
- [x] **AC-3:** Given `start_signal: true`, Startdatei angelegt, danach Haenger ueber `run_timeout` oder Exit != 0 / When `--run` laeuft / Then bleibt es BROKEN (Timeout bzw. Exit-Code), Prozessgruppe beendet.
- [x] **AC-4:** Given `wait_timeout` ueberschritten ohne Startdatei / When `--run` laeuft / Then wird die Prozessgruppe beendet, Meldung nennt die Wartegrenze klar, Ausgang NICHT GELAUFEN (Exit 3, kein Verdict).
- [x] **AC-5:** Given `start_signal` nicht gesetzt / When `--run` laeuft / Then verhaelt sich das Gate wie bisher (Timeout ab Prozessstart, kein `QA_GATE_START_FILE` in der Umgebung).

## Dialog

### Runde 1
**Adversary:** Alle fünf Kriterien angegriffen: Race Startdatei kurz vor Exit, Exit 0 ohne Startdatei, Waisen bei wait_timeout (trap "" TERM), Pipe-haltendes Kind, Startdatei-Reste, Rückwärtskompatibilität run_and_capture. 
Code reference: core/hooks/qa_gate.py:690 (Wartephase)
Code reference: core/hooks/qa_gate.py:715 (Prüfung nach Ende)
Code reference: core/hooks/qa_gate.py:999 (NOT_RUN Exit 3 vor Stempel)
**Implementierer:** Keine Befunde; 147 qa_gate-Tests grün, 6 neue Tests in tests/test_qa_gate_wartezeit_879.py decken AC-1 bis AC-5.

### Runde 2
**Adversary:**
**Implementierer:**

## Herkunft der Vorbedingungen

Keine externen Vorbedingungen; Prozess-Verhalten mit echten Subprozessen belegt.

## Verdict

VERDICT: VERIFIED

## Geprüfte Dateien

- sha256:9c14fd2f3cdaeda718afd8efec44a185820ef43cbb57291767e05a9a0bf98e82  core/hooks/qa_gate.py

## Prüfbasis

- base: 908e97f1454e059e735347cbe6393ab2aac92cd2
- blob:94e6ddca8d5a00d9ae11c1ff20592cc51802a3db  core/hooks/qa_gate.py
- fp:912ae0efea969badb9ae8f33338ec9f71edbcfb94f852553ef64c70f35ef98a3  core/hooks/qa_gate.py
