# Adversary Dialog — testordner-aufraeumen-1665
Spec: docs/specs/fast/testordner-aufraeumen-1665.md
Datum: 2026-12-26 13:16

## Checkliste
- [x] **AC-1:** Ein per SIGKILL hart beendeter pytest-Lauf hinterlässt einen Ordner mit Sperre; dieser Rest verschwindet beim nächsten Testlauf auf demselben Rechner, weil der nächste pytest-Start mit derselben Wurzel ihn löscht (Test mit echtem Unterprozess und eigener Wurzel). — Beleg: test_ac1
- [x] **AC-2:** Ein noch laufender pytest-Lauf behält seinen Ordner, wenn parallel ein weiterer Lauf startet und aufräumt (Test mit echtem laufendem Unterprozess). — Beleg: test_ac2
- [x] **AC-3:** Ordner ohne Sperre, mit unlesbarer oder ungültiger Sperre, Symlinks und der eigene Basisordner werden nie gelöscht (Unit-Test der Funktion). — Beleg: test_ac3
- [x] **AC-4:** Eine Sperre, deren PID zwar lebt, deren Prozess aber jünger als die Sperre ist (wiederverwendete PID), gilt als tot und ihr Ordner wird gelöscht (Unit-Test mit künstlich alter Sperre). — Beleg: test_ac4
- [x] **AC-5:** In xdist-Workern (`PYTEST_XDIST_WORKER` gesetzt) räumt der Start nichts auf; nur der Hauptprozess räumt. — Beleg: test_ac5
- [x] **AC-6:** `test_previously_leaky_suites_do_not_touch_the_real_log` hinterlässt nach dem Lauf keinen Klon in seinem `tmp_path` (Test prüft den Ordner nach dem Lauf). — Beleg: test_ac6
- [ ] **AC-7 (nachgelagert):** Messung auf dem iMac nach zwei Arbeitstagen: unter `pytest-of-<user>` liegen keine Ordner beendeter Läufe mit toter Sperre, die älter sind als der letzte Testlauf auf dem Rechner; ohne Sperre höchstens die letzten drei. — NACHGELAGERT

## Dialog

### Runde 1
**Adversary:** Beweise AC-1..AC-6 mit Test und Code; versuche laufenden Lauf, Fremdordner, Symlinks zu löschen.
**Implementierer:** Testlauf test_testordner_aufraeumen_1665.py + test_gate_event_log_worktree_280.py: 16 passed. AC-1 test_ac1_rest_eines_sigkill_laufs_verschwindet_beim_naechsten_lauf, AC-2 test_ac2_laufender_lauf_behaelt_seinen_ordner, AC-3 test_ac3_nie_geloescht_ohne_sperre_ungueltig_symlink_eigener, AC-4 test_ac4_wiederverwendete_pid_gilt_als_tot, AC-5 test_ac5_nur_hauptprozess_raeumt und test_ac5_xdist_worker_raeumt_beim_start_nicht, AC-6 test_ac6_klon_test_hinterlaesst_keinen_klon.
Code reference: tests/_testordner_1665.py:92
Code reference: tests/conftest.py:85
Code reference: tests/test_testordner_aufraeumen_1665.py:236
Code reference: tests/test_gate_event_log_worktree_280.py:156
Code reference: changes/1665-testordner-aufraeumen.md:1

### Runde 2
**Adversary:** Eigene Probe in eigener Wurzel: lebender alter Prozess (Sperre frisch), tote PID, eigene PID, Sperre mit Whitespace, negative PID, Ordner ohne Sperre, Symlink-Ordner, Symlink in Ordner nach aussen, Sperre als Symlink, lebende PID mit Sperre aus 2020 (PID-Wiederverwendung).
**Implementierer:** Ergebnis: gelöscht nur pytest-2 (tot), pytest-8 (tot, Symlink im Ordner; Ziel outside/f blieb), pytest-9 (lebende PID, Sperre älter als Prozess). Erhalten: lebender Lauf, eigene PID, Whitespace-Sperre (lebend), -5, ohne Sperre, Symlink-Ordner, Sperre als Symlink. Fehlt ps-Ergebnis, bleibt Ordner (Zeile 86). Zombie bleibt (kill 0 ok, älter) = sicher. conftest ohne Modul kehrt vorher zurück (Zeile 86), Fehler werden geschluckt. xdist: is_main_process.
Code reference: tests/_testordner_1665.py:69
Code reference: tests/conftest.py:86

## Herkunft der Vorbedingungen

<!-- vom Prüfer auszufüllen, siehe `precondition_origins.py` -->

kein Sprachprofil konfiguriert (`precondition_origins.default_lang`)

## Verdict
**VERIFIED**

Alle AC-1..AC-6 durch Tests belegt, 16 grün, Grenzfälle in Probe sicher; AC-7 nachgelagert.

## Geprüfte Dateien

- sha256:326d9340b55996fdd6f8099a933736357edf25ce83e2997382271e9fc256c4ae  changes/1665-testordner-aufraeumen.md
- sha256:acb074f246e2c8741f0c247a41947f0e404b7da6239121854edafb00c85ae21a  tests/_testordner_1665.py
- sha256:74022fd93b1af82c70452b7e92017d4c0d05419aec45cb0992d36e66cacb9429  tests/conftest.py
- sha256:b3f3ee5443b91d7b51fdd65ab87b85d2ac2d2be3416aee1cf2386674133cd938  tests/test_gate_event_log_worktree_280.py
- sha256:8268af79c4ba190e6226fc862c815570eb2ffd6a51a72e4b21f143da6e66f546  tests/test_testordner_aufraeumen_1665.py

## Prüfbasis

- base: c6cd3a7617b58de90fd7bbbee050a876b4e8309e
- blob:48676029493fc93ada4a80e42a8d901d5d6cea31  changes/1665-testordner-aufraeumen.md
- blob:aff12572260f08524e5c5c71060e6573c4daa94d  tests/_testordner_1665.py
- blob:2ede999bb45ec1691895e13c9f6778d9df6cf2c0  tests/conftest.py
- blob:60f73731a1ac28a4dd7a529d4cdd909596736973  tests/test_gate_event_log_worktree_280.py
- blob:7173ab378218f47f9e6bc51a3f7f0a855e977c38  tests/test_testordner_aufraeumen_1665.py
- fp:2dd65d385eb80fdfbc2f1111a6f3705a888dc6947c26432a88c42feba62cc7fa  changes/1665-testordner-aufraeumen.md
- fp:cd91e26c77b7332388c2e1dd0b4a6bc0d23d3dbc3d9ab2c5fe59de985da98c32  tests/_testordner_1665.py
- fp:3d4f3ff9cc40f26da5f504bdf0a4eaa616023caaf2e334ea0c94c076fd6fc3f2  tests/conftest.py
- fp:f6d6b87349c640028557b38ea7b10482eca8a552da1f72d96e32de1749b1afc0  tests/test_gate_event_log_worktree_280.py
- fp:981679d768b53cefd1fc25ebd9b7a86705d340051bfe3e0313141d6d8fbcc4f8  tests/test_testordner_aufraeumen_1665.py
