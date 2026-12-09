# Mini-Spec: fix-860-test-timeouts — Subprozess-Timeouts der Tests lastfest machen

Issue: #860 (Epic #734, Tempo). Verwandt: #816 (Zeitgrenzen als Wanduhr-Assertion, bereits gelöst), #818.

## Problem

Die Tests starten `workflow.py`, Hooks und Stubs als Subprozesse und geben ihnen feste Grenzen
(`timeout=60` an rund 200 Stellen in rund 100 Dateien). Auf einem belasteten Rechner (iMac, Last 9–12,
`pytest -n 4`) wird ein Aufruf, der isoliert Sekunden braucht, über 60 s langsam: je Lauf scheitern 2–5
andere Tests mit `subprocess.TimeoutExpired`, isoliert sind alle grün. Die Grenze misst die Rechnerlast,
nicht das Verhalten.

## Scope

Nur `tests/conftest.py`, neue Testdatei `tests/test_timeout_faktor_860.py`, ein Abschnitt in `docs/tests/`, `CHANGELOG.md`
und `.claude-plugin/plugin.json` (Patch-Version). Kein Hook-, Gate-, CI- oder Befehlscode.

## Was ändert sich (nur Testcode, kein App-Code)

- `tests/conftest.py` bekommt eine autouse-Fixture, die `subprocess.run`, `Popen.communicate` und
  `Popen.wait` so umhüllt, dass ein übergebenes `timeout` mit einem Faktor multipliziert wird
  (Standard 4, per Umgebungsvariable `OPENSPEC_TEST_TIMEOUT_FACTOR` änderbar; `1` schaltet es ab).
- Skaliert wird **nur**, wenn der Aufrufer in `tests/` liegt (Prüfung am Aufrufer). Subprozess-Aufrufe
  des geprüften App-/Hook-Codes im selben Prozess behalten ihre echte Grenze, damit deren Zeitlimit-Verhalten
  weiter so getestet wird, wie es ausgeliefert wird.
- `timeout=None` bleibt `None`. Keine Änderung an einzelnen Testdateien.

## Was darf sich nicht ändern

- Kein App-Code, keine Hook-Datei, keine Gate-Config; kein Test wird gelöscht, übersprungen oder ausgeklammert.
- Ein Test, der absichtlich ein Zeitlimit des geprüften Codes auslöst (Stub schläft länger als dessen Grenze),
  bleibt unverändert aussagekräftig, weil nur die Grenze des Tests selbst wächst.

## Acceptance Criteria

- **AC-1:** GIVEN ein Test ruft `subprocess.run([...], timeout=T)` auf WHEN die Fixture aktiv ist THEN gilt für den Prozess die Grenze `T × Faktor` (Standard 4); `communicate(timeout=T)` und `wait(timeout=T)` ebenso; `timeout=None` und fehlendes `timeout` bleiben unverändert.
- **AC-2:** GIVEN `OPENSPEC_TEST_TIMEOUT_FACTOR=1` WHEN ein Test mit zu kurzer Grenze einen längeren Prozess startet THEN läuft er wieder in `TimeoutExpired`; ein ungültiger Wert (Text, ≤ 0) fällt auf den Standard 4 zurück.
- **AC-3:** GIVEN geprüfter App-Code ruft im selben Prozess `subprocess.run(timeout=T)` auf (Aufrufer außerhalb `tests/`) WHEN die Fixture aktiv ist THEN bleibt dessen Grenze `T`.
- **AC-4:** GIVEN die volle Suite WHEN sie mit `-n 4` und 24 zusätzlichen CPU-Brennern (Last ≥ 15) läuft THEN scheitert kein Test an `TimeoutExpired`; Lastwert und Ergebnis sind als Artefakt protokolliert.
- **AC-5:** Die Regel steht in `docs/tests/` (kurzer Abschnitt: Faktor, Schalter, Grenze des Verfahrens), und CHANGELOG sowie Plugin-Version sind im selben Schnitt erhöht.

## Test Plan

- Neue Datei `tests/test_timeout_faktor_860.py`: AC-1 bis AC-3 mit echten Kurzprozessen (`sleep`), ohne Wanduhr-Assertion.
- RED: Datei vor der Fixture rot. GREEN danach.
- AC-4: Volllauf unter Last, Ausgabe als Artefakt unter `docs/artifacts/fix-860-test-timeouts/`.

## Definition of Done

AC-1 bis AC-5 erfüllt, CI grün, Patch-Version veröffentlicht, #860 mit Messprotokoll geschlossen.
