# Mini-Spec: Veroeffentlichung haengt nicht mehr: harte Zeitgrenzen (#1357)

Befund: Lauf 50677724354 (release.yml) wartete ueber 70 Minuten statt 40 im Schritt
"Pflicht-Checks des Hilfszweigs abwarten". Ursachen: (1) `release_notes.wait_checks` ruft
`gh api` per `subprocess.run` ohne `timeout=`; ein haengender Aufruf sprengt die Frist.
(2) Der Testjob in `ci.yml` hat keine `timeout-minutes`, pytest keine Zeitgrenze je Test; im
Log von 50677758538 endet die Ausgabe bei 84 % (`-q`, xdist, kein Testname) und der Job meldet
nur noch "Terminate orphan process" fuer drei python3-Prozesse: ein Test haengt mit Kindprozessen.

## Acceptance Criteria
- **AC-1:** Given `gh api` haengt (Aufruf kehrt nicht zurueck) / When `wait_checks` mit
  `timeout_s` laeuft / Then bricht jeder `gh`-Aufruf nach hoechstens der Restzeit der Frist ab
  (`subprocess.run(..., timeout=...)`) und `wait_checks` liefert `timeout` spaetestens kurz
  nach `timeout_s` statt nie.
- **AC-2:** Given die Frist ist abgelaufen oder wuerde waehrend des Schlafs ablaufen / When die
  Schleife schlaeft / Then wird die Frist auch im Fehlerfall und vor jedem Schlaf geprueft und
  der Schlaf auf die Restzeit gekuerzt; Ergebnis `timeout` wird nicht durch `unknown`
  verdraengt, solange die Frist zuerst ablaeuft.
- **AC-3:** Given der Testjob in `.github/workflows/ci.yml` / When ein Test haengt / Then endet
  der Job nach hoechstens 25 Minuten rot (`timeout-minutes: 25`), und pytest bricht einen
  einzelnen haengenden Test nach 300 Sekunden mit Testnamen ab (`--timeout=300`,
  `pytest-timeout` wird mit installiert).
- **AC-4:** Given `wait-checks` endet mit `timeout` oder `unknown` / When die CLI die Ausgabe
  schreibt / Then steht neben `CHECKS=timeout` eine klare Meldung auf stderr ("Pflicht-Checks
  nach <N> s nicht fertig, Abbruch") bzw. fuer `unknown` ("Abfrage der Checks mehrfach
  fehlgeschlagen"); ein Test prueft Meldung und unveraenderte `CHECKS=`-Zeile. Dass
  `pytest-timeout` installiert wird, prueft ein Test auf `pip install`-Zeile in `ci.yml`.
- **AC-5:** Given ein bestehender gruener Lauf / When der normale Ablauf (gruen, rot, pending
  dann gruen) durchlaeuft / Then bleibt das Ergebnis unveraendert.

## Was darf sich nicht aendern
- Rueckgabewerte `green|red|timeout|unknown` und CLI von `wait-checks`.
- Die Testsuite bleibt parallel (`-n auto`); normale Laeufe dauern ~10 Minuten.

## Manuelle Test-Schritte
Keine; automatisierte Tests in `tests/test_release_notes_wait_checks_1357.py`. Nachweis der
CI-Konfiguration per Test, der `ci.yml` parst.

## Inline-Test (wird waehrend Implementierung geschrieben)
- [ ] haengender `gh`-Aufruf (Fake-Skript mit sleep) -> `timeout` innerhalb Frist + Toleranz
- [ ] Dauerfehler vor Fristende -> Frist gewinnt, Schlaf gekuerzt
- [ ] CLI-Meldung auf stderr bei timeout/unknown
- [ ] `ci.yml`: Testjob hat `timeout-minutes` <= 30 und pytest-Aufrufe `--timeout`
