# Adversary Dialog — dirigent-uhr-je-sitzung-972
Spec: docs/specs/fast/dirigent-uhr-je-sitzung-972.md
Datum: 2026-12-16 08:51

## Checkliste
- [x] **AC-1:** Given zwei Sitzungen zum selben Issue mit verschiedenen Wartevermerken / When zwei Läufe folgen, gleich in welcher Reihenfolge / Then behalten beide ihr `seit` aus dem ersten Lauf.
- [x] **AC-2:** Given zwei stehende Sitzungen zum selben Issue mit verschiedenen Wartevermerken / When zwei Läufe folgen / Then behalten beide ihr `steht_seit` aus dem ersten Lauf.
- [x] **AC-3:** Given in einem Pane läuft jetzt ein anderes Issue bei gleichem Zustand und gleicher Phase / When der Lauf folgt / Then beginnen `seit` und `steht_seit` neu.
- [x] **AC-4:** Given eine State-Datei nur mit Alt-Schlüssel `str(issue)` / When der erste Lauf der neuen Version folgt / Then werden `seit` und `steht_seit` aus dem Alt-Eintrag übernommen.
- [x] **AC-5:** Given eine Sitzung ohne Pane / When zwei Läufe folgen / Then steht ihr Eintrag unter `str(issue)` und ihre Uhr läuft weiter.

## Dialog

### Runde 1
**Adversary:** Beweis je AC. Gesamtsuite `pytest -n 4`: 5904 passed, 0 failed, 7 übersprungen (534 s; ein erster Lauf brach an meinem eigenen Zeitlimit von 590 s ab, rc=124, und wurde ohne Limit wiederholt). RED-Beleg `test-red-output.txt`: 2 failed (AC-1/AC-2, beide Reihenfolgen), 3 passed. `qa_gate.py --run` nicht möglich (`qa_gate.test_command` leer).
**Implementierer:** keine Antwort eingeholt (Kontexttrennung); Belege stammen aus Code, Tests und eigenen Proben.

Confirmation:
  AC: AC-1
  Code reference: core/hooks/dirigent.py:365
  Evidence: Schlüssel `rechner|pane`; Test `test_ac1_ac2` in beiden Reihenfolgen grün. Mutation `key = issue` bricht beide Fälle.
  Status: CONFIRMED

Confirmation:
  AC: AC-2
  Code reference: core/hooks/dirigent.py:377
  Evidence: `steht_seit` kommt aus dem eigenen Eintrag (Index 3/4); gleicher Test prüft `steht_seit == T0` für beide Panes.
  Status: CONFIRMED

Confirmation:
  AC: AC-3
  Code reference: core/hooks/dirigent.py:370
  Evidence: Abweichendes Issue (Index 6) verwirft den Eintrag, beide Uhren = jetzt; Folgelauf hält den neuen Wert (Probe). Ohne die Prüfung bricht `test_ac3`.
  Status: CONFIRMED

Confirmation:
  AC: AC-4
  Code reference: core/hooks/dirigent.py:366
  Evidence: Rückfall auf `alt[str(issue)]`; `test_ac4` grün und bricht ohne Rückfall. Proben mit 5- und 6-Feld-Alteinträgen: Uhren übernommen, abweichender Vermerk startet nur die betroffene Sitzung neu. `test_f001_alteintrag_ohne_vermerk_setzt_uhr_nicht_zurueck` grün.
  Status: CONFIRMED

Confirmation:
  AC: AC-5
  Code reference: core/hooks/dirigent.py:365
  Evidence: Ohne Pane Schlüssel `str(issue)`; `test_ac5` grün, State enthält nur `5`.
  Status: CONFIRMED

### Runde 2
**Adversary:** Gegenproben (Skript gegen `_seit`, Mutationen an einer Kopie) und Leser der State-Datei.
- Gleiche Pane-ID auf zwei Rechnern (`iMac|p1`, `Server|p1`): getrennte Einträge, beide Uhren laufen.
- Pane wiederverwendet 5 -> 6 -> 5: jeweils Neustart, kein Erben.
- Pane-ID-Wechsel derselben Sitzung bzw. Tausch zweier Panes: Uhren beginnen neu (vorher je Issue robust). Folge der in der Spec festgelegten Schlüsselwahl, die `angestossen`/`geweckt` ebenso nutzen; kein Befund.
- Alt-Kurzeintrag mit 3 Feldern: `seit` übernommen, `steht_seit` = jetzt, kein IndexError (Längenprüfungen Zeilen 368, 370, 377).
- Andere Leser von `dirigent-seit.state`: nur `_seit` (Aufruf Zeile 411) und Tests; kein weiterer Verbraucher.
- Aufrufer: `plan`, `anstoss_key`, Platzrechnung unverändert.
**Implementierer:** keine Antwort eingeholt (Kontexttrennung).

Finding:
  ID: F001
  Severity: LOW
  Category: edge_case
  Code reference: core/hooks/dirigent.py:365
  Description: Testlücke. Mutation `key = s.get("pane")` (ohne Rechner) lässt alle 5 neuen Tests grün. Verhalten selbst ist korrekt (Probe zwei Rechner).
  Spec requirement: Verhalten 1 (`rechner|pane`)
  Conflict: Der Rechner-Anteil des Schlüssels ist nicht durch einen Test gesichert.
  Remediation: Test mit gleicher Pane-ID auf zwei Rechnern und verschiedenen Vermerken.

Finding:
  ID: F002
  Severity: LOW
  Category: edge_case
  Code reference: core/hooks/dirigent.py:366
  Description: Sitzungen ohne Pane teilen weiter `str(issue)`: zwei davon mit verschiedenen Vermerken setzen sich zurück; eine neue Pane-Sitzung erbt über den Rückfall die Uhr einer panelosen Schwester desselben Issues (Probe). Nur theoretisch, da herdr `pane_id` liefert.
  Spec requirement: Verhalten 1 und 3
  Conflict: Kein Verstoß (so festgelegt); Restfall des in AC-1 behobenen Fehlers.
  Remediation: Keine nötig.

## Herkunft der Vorbedingungen

kein Sprachprofil konfiguriert (`precondition_origins.default_lang`)

## Verdict

VERDICT: VERIFIED

Tests: 5904 passed, 0 failed, 7 übersprungen. Checkliste 5/5 belegt. Zwei LOW-Befunde (F001, F002), nicht blockierend.

## Geprüfte Dateien

- sha256:d75036e369262b92618b2711a91c49c788ab7477b617546dfef1d5529306a40f  core/hooks/dirigent.py

## Prüfbasis

- base: 23cd98c19308414ff36ff1a2b9640411cb074ffb
- blob:385f3709d9e4ebe9e591444139bc1c92ca16d6fc  core/hooks/dirigent.py
- fp:60f434f2cfc83fea308db43e26c8ad31f9a955357dc40322af1f362b5022dafb  core/hooks/dirigent.py

## Geprüfte Dateien

- sha256:d75036e369262b92618b2711a91c49c788ab7477b617546dfef1d5529306a40f  core/hooks/dirigent.py

## Prüfbasis

- base: 23cd98c19308414ff36ff1a2b9640411cb074ffb
- blob:385f3709d9e4ebe9e591444139bc1c92ca16d6fc  core/hooks/dirigent.py
- fp:60f434f2cfc83fea308db43e26c8ad31f9a955357dc40322af1f362b5022dafb  core/hooks/dirigent.py
