# Adversary Dialog — veroeffentlichung-zeitgrenzen
Spec: docs/specs/fast/veroeffentlichung-zeitgrenzen-1357.md
Datum: 2026-12-20 22:12

## Checkliste
- [x] **AC-1:** Given `gh api` haengt (Aufruf kehrt nicht zurueck) / When `wait_checks` mit `timeout_s` laeuft / Then bricht jeder `gh`-Aufruf nach hoechstens der Restzeit der Frist ab (`subprocess.run(..., timeout=...)`) und `wait_checks` liefert `timeout` spaetestens kurz nach `timeout_s` statt nie.
- [x] **AC-2:** Given die Frist ist abgelaufen oder wuerde waehrend des Schlafs ablaufen / When die Schleife schlaeft / Then wird die Frist auch im Fehlerfall und vor jedem Schlaf geprueft und der Schlaf auf die Restzeit gekuerzt; Ergebnis `timeout` wird nicht durch `unknown` verdraengt, solange die Frist zuerst ablaeuft.
- [x] **AC-3:** Given der Testjob in `.github/workflows/ci.yml` / When ein Test haengt / Then endet der Job nach hoechstens 25 Minuten rot (`timeout-minutes: 25`), und pytest bricht einen einzelnen haengenden Test nach 300 Sekunden mit Testnamen ab (`--timeout=300`, `pytest-timeout` wird mit installiert).
- [x] **AC-4:** Given `wait-checks` endet mit `timeout` oder `unknown` / When die CLI die Ausgabe schreibt / Then steht neben `CHECKS=timeout` eine klare Meldung auf stderr ("Pflicht-Checks nach <N> s nicht fertig, Abbruch") bzw. fuer `unknown` ("Abfrage der Checks mehrfach fehlgeschlagen"); ein Test prueft Meldung und unveraenderte `CHECKS=`-Zeile. Dass `pytest-timeout` installiert wird, prueft ein Test auf `pip install`-Zeile in `ci.yml`.
- [x] **AC-5:** Given ein bestehender gruener Lauf / When der normale Ablauf (gruen, rot, pending dann gruen) durchlaeuft / Then bleibt das Ergebnis unveraendert.

## Dialog

### Runde 1
**Adversary:** Angriff auf AC-1..AC-5. Haengender gh (sleep 30, Frist 3): `timeout` nach 3.0 s; mit Enkelprozess Frist 2: 2.0 s. Restzeit <=0: timeout=max(1,..), Schlaf nie negativ. Dauerfehler: 5 Fehler vor Frist -> unknown, Frist zuerst -> timeout (2.01 s). ci.yml: tests.timeout-minutes 25, beide pytest-Aufrufe `-n auto --timeout=300`, pip install mit pytest-timeout. CLI: stdout `CHECKS=timeout`, Meldung nur auf stderr. release.yml:158 ruft wait-checks unveraendert auf. Code reference: scripts/release_notes.py:333-349, .github/workflows/ci.yml:12,23,46,49, .github/workflows/release.yml:158.
**Implementierer:** Keine Befunde, nichts zu aendern.

### Runde 2
**Adversary:** Gegenprobe: `pytest -k "release_notes or wait_checks"` 25 passed; langsamste Testdateien 29 passed in 109.9 s (laengster Einzeltest 96 s < 300 s). Restrisiko LOW: Puffer ca. Faktor 3 auf CI. Code reference: tests/test_release_notes_wait_checks_1357.py:203.
**Implementierer:** Keine Befunde.

## Herkunft der Vorbedingungen

Kein Sprachprofil konfiguriert; die Aenderung schreibt keine neuen Zustandsfelder.

## Belege

Code reference: scripts/release_notes.py:333
Code reference: .github/workflows/ci.yml:12
Code reference: tests/test_release_notes_wait_checks_1357.py:203

## Verdict

VERDICT: VERIFIED

## Geprüfte Dateien

- sha256:4e9303ca96b5d9c191d0070fd145668de70668eb85036b9bb1729805ed963164  .github/workflows/ci.yml
- sha256:bb9e350c091e5fe8038792f2409d9b167e2ec2ea258affc516603513041dbe45  scripts/release_notes.py
- sha256:6b6dceec46cfeb20d5920397523363622c578a821790b6aa719824094acebe88  tests/test_release_notes_wait_checks_1357.py

## Prüfbasis

- base: 33f01d8b48c6963f503ecb200537911a8af9f231
- blob:5f886e69a71b876dc03ff0772a4f5144e8c46529  .github/workflows/ci.yml
- blob:c1c99171a313b623befc63ee7448a71b904f3bf9  scripts/release_notes.py
- blob:164a2f93a45f2936438984ef0827fd188f29cc4f  tests/test_release_notes_wait_checks_1357.py
- fp:3518a3ad13d63e2a19f4682abee176b958474c9eb1e55096235a1c29f481a6e6  .github/workflows/ci.yml
- fp:5d0f466ad74dd6c6903d393a862c56e652c2aa710a2469efb8d640994e2b5125  scripts/release_notes.py
- fp:a34d0cea8ff390f5bbacce1d9a26f9167fa613e8b033e2bb4e2599fbb3f37f77  tests/test_release_notes_wait_checks_1357.py
