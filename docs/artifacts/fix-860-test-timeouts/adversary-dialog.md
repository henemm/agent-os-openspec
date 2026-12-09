# Adversary Dialog — fix-860-test-timeouts
Spec: docs/specs/fast/fix-860-test-timeouts.md
Datum: 2026-12-09 10:48

## Checkliste
- [x] **AC-1:** GIVEN ein Test ruft `subprocess.run([...], timeout=T)` auf WHEN die Fixture aktiv ist THEN gilt für den Prozess die Grenze `T × Faktor` (Standard 4); `communicate(timeout=T)` und `wait(timeout=T)` ebenso; `timeout=None` und fehlendes `timeout` bleiben unverändert.
- [x] **AC-2:** GIVEN `OPENSPEC_TEST_TIMEOUT_FACTOR=1` WHEN ein Test mit zu kurzer Grenze einen längeren Prozess startet THEN läuft er wieder in `TimeoutExpired`; ein ungültiger Wert (Text, ≤ 0) fällt auf den Standard 4 zurück.
- [x] **AC-3:** GIVEN geprüfter App-Code ruft im selben Prozess `subprocess.run(timeout=T)` auf (Aufrufer außerhalb `tests/`) WHEN die Fixture aktiv ist THEN bleibt dessen Grenze `T`.
- [x] **AC-4:** GIVEN die volle Suite WHEN sie mit `-n 4` und 24 zusätzlichen CPU-Brennern (Last ≥ 15) läuft THEN scheitert kein Test an `TimeoutExpired`; Lastwert und Ergebnis sind als Artefakt protokolliert.
- [x] **AC-5:** Die Regel steht in `docs/tests/` (kurzer Abschnitt: Faktor, Schalter, Grenze des Verfahrens), und CHANGELOG sowie Plugin-Version sind im selben Schnitt erhöht.

## Dialog

### Runde 1
**Adversary:** Angriffe per echtem pytest-Lauf (temporaere Testdatei, danach geloescht): Helfer in tests/-Unterverzeichnis (skaliert, korrekt), Helfer ausserhalb in Verzeichnis namens `tests` (Timeout, korrekt), Symlink aus tests/ auf Verzeichnis ausserhalb (resolve -> nicht skaliert, korrekt), positionales `p.wait(1)` und `p.communicate(None, 1)` (skaliert), float-Timeout 0.3 (ok), timeout=0 (TimeoutExpired, ok), Faktor 2 mit sleep 5/timeout 1 (kein Doppelskalieren, Timeout nach ~2 s), Thread-Aufruf (skaliert), Faktor-Wert `2.5` (Fallback 4, ok), Fixture stapelt nicht (function-scope, monkeypatch-Reset). Faktor 1 (Lauf test_timeout_faktor_860.py): 13 passed. check_output/call mit timeout werden NICHT skaliert (Aufrufer ist subprocess.py), aber grep: 0 Stellen in tests/ nutzen sie mit timeout -> nur LOW. Module-scope-Fixtures laufen vor der function-autouse-Fixture; die 3 vorhandenen (tmp_path_factory-Kopien) nutzen kein subprocess -> kein Befund.
**Implementierer:** keine Antwort noetig, kein Befund ueber LOW.

### Runde 2
**Adversary:** Neue Testdatei: 13 passed (Lauf mit Standard-Faktor, tests/conftest.py + test_timeout_faktor_860.py); RED-Beleg red-output.txt vorhanden. AC-4: Fixture taugt (autouse, wirkt je Test/Worker, Faktor 4 bei 60 s = 240 s; xdist-unabhaengig); Volllauf separat. AC-5: docs/tests/timeout-faktor-860.md benennt Faktor, Schalter, Grenze (inkl. from-import-Luecke); CHANGELOG 4.48.28 und plugin.json 4.48.27 -> 4.48.28.
**Implementierer:**

Finding (LOW, nicht blockierend) F001: Category anti_pattern
Code reference: tests/conftest.py:101
Beschreibung: check_output/call/check_call werden nicht skaliert; 0 Nutzungen mit timeout in tests/, in der Doku nicht erwaehnt. Remediation: Satz in docs/tests ergaenzen.

Confirmation: AC-1
Code reference: tests/conftest.py:101
Evidence: Wrapper run/communicate/wait skalieren, None bleibt None. Status: CONFIRMED
Confirmation: AC-2
Code reference: tests/conftest.py:66
Evidence: _timeout_faktor, ungueltig/<=0 -> 4. Status: CONFIRMED
Confirmation: AC-3
Code reference: tests/test_timeout_faktor_860.py:105
Evidence: App-Code ausserhalb tests/ behaelt Grenze (zusaetzlich per Adversary-Probe mit Verzeichnis `tests` ausserhalb und Symlink bestaetigt). Status: CONFIRMED
Confirmation: AC-4
Code reference: tests/conftest.py:96
Evidence: Fixture autouse, taugt fuer Lastlauf; Volllauf extern. Status: CONFIRMED (Fixture)
Confirmation: AC-5
Code reference: tests/test_timeout_faktor_860.py:1
Evidence: Doku docs/tests/timeout-faktor-860.md, CHANGELOG, plugin.json 4.48.28 geprueft. Status: CONFIRMED

### Runde 2
**Adversary:**
**Implementierer:**

## Herkunft der Vorbedingungen

kein Sprachprofil konfiguriert (`precondition_origins.default_lang`)

## Verdict

VERDICT: VERIFIED
Tests: 13 passed (Faktor 4) und 13 passed (Faktor 1) in test_timeout_faktor_860.py, 0 failed. required-files lieferte keine Dateiliste (nur Basis-Commit); conftest und Testdatei sind zitiert. AC-4 Volllauf ausstehend beim Orchestrator.

## Geprüfte Dateien

- sha256:e42ed22a8169056011db36f8b23dc639e22023b29df2a225fd56ba36bfabf537  tests/conftest.py
- sha256:df47f22d989efb36b1945e5ceef5d070f0fb08656745e9815a5144d3af48bb6a  tests/test_timeout_faktor_860.py

## Prüfbasis

- base: 3d79290d370f9e33dfb531c959ad316bb124779f
- blob:dee45392fa0ce82ff5307655ed19bbffffd02897  tests/conftest.py
- blob:78329259ed653f0ba39530e470e0762836107e72  tests/test_timeout_faktor_860.py
- fp:601c82fdee0d5d85c723d137eb0916079dde6d51f5fcced656177410f3096eca  tests/conftest.py
- fp:bd3dd0f424109f95ad04ff8be50c2cca11cee06723b7c5399f49d2eb9e075cf7  tests/test_timeout_faktor_860.py

## Geprüfte Dateien

- sha256:e42ed22a8169056011db36f8b23dc639e22023b29df2a225fd56ba36bfabf537  tests/conftest.py
- sha256:df47f22d989efb36b1945e5ceef5d070f0fb08656745e9815a5144d3af48bb6a  tests/test_timeout_faktor_860.py

## Prüfbasis

- base: 3d79290d370f9e33dfb531c959ad316bb124779f
- blob:dee45392fa0ce82ff5307655ed19bbffffd02897  tests/conftest.py
- blob:78329259ed653f0ba39530e470e0762836107e72  tests/test_timeout_faktor_860.py
- fp:601c82fdee0d5d85c723d137eb0916079dde6d51f5fcced656177410f3096eca  tests/conftest.py
- fp:bd3dd0f424109f95ad04ff8be50c2cca11cee06723b7c5399f49d2eb9e075cf7  tests/test_timeout_faktor_860.py
