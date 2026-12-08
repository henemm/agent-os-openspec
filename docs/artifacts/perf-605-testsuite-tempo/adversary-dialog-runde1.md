# Adversary Dialog — perf-605-testsuite-tempo
Spec: docs/specs/fast/perf-605-testsuite-tempo.md
Datum: 2026-12-08 14:09

## Checkliste
- [x] **AC-1:** Die fünf Doppellauf-Tests und der #93-Unterprozessblock sind entfernt; die übrigen Tests der Dateien bleiben unverändert.
- [ ] **AC-2:** `tests/test_suite_tempo_605.py` schlägt fehl, wenn eine der früher doppelt gestarteten Dateien fehlt oder von pytest nicht eingesammelt wird, und ist sonst grün.
- [x] **AC-3:** Der #280-Leck-Test bleibt grün, wenn während seines Laufs eine fremde Zeile ins echte Gate-Log des Repos geschrieben wird, und wird weiterhin rot, wenn die geprüften Dateien in das Log des Repos schreiben, in dem sie laufen.
- [x] **AC-4:** `docs/arbeitsweise.md` und `CLAUDE.md` nennen `pytest-xdist` und `-n 4` für den lokalen Lauf.
- [ ] **AC-5:** Der CI-Lauf des PRs dauert unter 4 Minuten (verbindlich). Lokal: drei aufeinanderfolgende Läufe mit `-n 4` werden mit Laufzeit und Rechnerlast protokolliert; Zeit ohne Zusage (PO-Entscheidung 2026-12-08). Rote Tests lokal sind nur zulässig, wenn sie an einer Zeitgrenze unter Last scheitern und in #816 (lastfeste Zeitgrenzen) stehen; jeder andere rote Test ist ein Befund dieses Tickets.
- [ ] **AC-6:** Messbericht (vorher/nachher, zehn langsamste Dateien) als Kommentar an #605.

## Dialog

### Runde 1
**Adversary:** Beweise AC-1 bis AC-4 am Code, nicht an der Behauptung. Gezielter serieller Lauf der sieben betroffenen Dateien, Diff je Datei, Nachstellung #280 mit fremdem Schreiber und mit echtem Leck, Einsammel-Prüfung mit kaputten Dateien.
**Implementierer:** (Belege aus Code und eigenen Läufen des Prüfers)
- Serieller Lauf `test_suite_tempo_605.py`, `test_gate_event_log_worktree_280.py`, 437, 299, 473, 311, 633: 96 passed in 33.94 s, 0 rot, 0 übersprungen.
- AC-1: `def test_`-Zählung HEAD → Arbeitsbaum: 437 8→7, 299 21→20, 473 21→19, 311 13→12, 633 8→8 (nur Block entfernt), 280 7→7. Der Diff entfernt nur die Doppellauf-Tests samt ihrer Helfer (`REGRESSION`, `_pytest`) und den #93-Block; keine weitere assert-Zeile.
- AC-2: `_probleme()` in einer Scratch-Kopie gegen präparierte Dateien: Syntaxfehler → rot (rc=2), Importfehler → rot, Modul-Skip → rot (rc=5), Datei ohne Tests → rot, fehlende Datei → rot, gesunde Datei → grün; eine kaputte Datei neben einer gesunden markiert nur die kaputte.
- AC-3 grün: sechs fremde Zeilen während des Laufs ins echte Worktree-Log (2→8) → Test grün (7.24 s); Log danach byte-genau wiederhergestellt (`cmp`).
- AC-3 rot: Scratch-Kopie des Repos, in `test_sync_main_169.py` Zeilen 25–28 (Isolation) neutralisiert → Test rot, „vorher 0, nachher 17“ im Log des Klons.
- CI-Weg: `git clone --local` aus flacher, losgelöster Kopie (wie `actions/checkout` mit Standard-Tiefe) läuft mit Warnung durch, rc=0.

### Runde 2
**Adversary:** Nachgebohrt an zwei Stellen: (a) Deckt die Prüfliste wirklich alle Dateien ab, die die entfernten Tests gestartet haben, insbesondere die `-k edit_gate`-Auswahl aus 473? (b) Ist 4.48.4 noch frei?
**Implementierer:** (Belege des Prüfers)
- (a) `pytest tests/ -k edit_gate --ignore=tests/test_config_edit_schutz_473.py --collect-only` wählt 110 Tests aus 17 Dateien. Die Prüfliste nennt nur die 8 `test_edit_gate_*`-Dateien. Nicht abgedeckt, obwohl vom entfernten Test gestartet: `test_adversary_coverage_gate_259.py` (19), `test_proof_lock_448.py` (8), `test_state_reader_source_416.py` (4), `test_evidence_gate_447.py` (3), `test_autonomy_global_481.py`, `test_bug_typ_entfernt_333.py`, `test_gate_event_excerpt_328.py`, `test_selfexplaining_gates.py`, `test_spec_freeze_continuation_440.py` (je 1). → F002.
- (b) `origin/main` steht bei 4.48.5, `CHANGELOG.md` auf main hat `[4.48.4]` bereits für #808 vergeben; der Zweig liegt 2 Commits zurück. → F001.
- Scope: `git diff --name-only -- core .github scripts hooks` leer; in `.claude/commands`, `skills`, `README.md` ändern sich nur Versionszeilen.

### Findings

Finding:
  ID: F001
  Severity: HIGH
  Category: regression
  Code reference: .claude-plugin/plugin.json:3
  Description: Der Zweig setzt die Version auf 4.48.4 (ebenso CLAUDE.md:5, CHANGELOG.md:10, Versionszeilen in skills/ und .claude/commands/). Auf origin/main ist 4.48.4 bereits für #808 veröffentlicht und die aktuelle Version ist 4.48.5.
  Spec requirement: Was ändert sich 4 / DoD — CHANGELOG und Version veröffentlicht; Versionsnummer semantisch erhöhen (CLAUDE.md Konventionen)
  Conflict: Doppelte Versionsnummer bzw. Rückschritt 4.48.5 → 4.48.4; Rebase erzeugt Konflikte in plugin.json/CHANGELOG, release.yml kann kein neues Tag 4.48.4 setzen.
  Remediation: Auf origin/main rebasen, Version auf 4.48.6 heben (plugin.json, CLAUDE.md, CHANGELOG-Abschnitt, generierte Versionszeilen per sync_skills.py), Spec/DoD-Wortlaut nachziehen.

Finding:
  ID: F002
  Severity: MEDIUM
  Category: spec_violation
  Code reference: tests/test_suite_tempo_605.py:17
  Description: PRUEFLISTE nennt für den entfernten 473-Test `test_existing_edit_gate_suites_still_green` (`pytest tests/ -k edit_gate`) nur die acht `test_edit_gate_*`-Dateien. Die `-k`-Auswahl traf aber Tests in 17 Dateien; neun davon fehlen (test_adversary_coverage_gate_259, test_proof_lock_448, test_state_reader_source_416, test_evidence_gate_447, test_autonomy_global_481, test_bug_typ_entfernt_333, test_gate_event_excerpt_328, test_selfexplaining_gates, test_spec_freeze_continuation_440).
  Spec requirement: AC-2 — der Test schlägt fehl, wenn eine der früher doppelt gestarteten Dateien fehlt oder nicht eingesammelt wird.
  Conflict: Verschwindet eine dieser neun Dateien oder hat sie einen Collect-Fehler, bleibt test_suite_tempo_605.py grün; der Ersatz deckt die entfernte Aussage nur teilweise.
  Remediation: Die neun Dateien in PRUEFLISTE aufnehmen (Kommentar „-k edit_gate-Auswahl“); optional die Liste nicht von Hand pflegen, sondern als Test über `tests/` mit `-k edit_gate --collect-only` gegen eine Mindestmenge prüfen.

### Confirmations

Confirmation:
  AC: AC-1
  Code reference: tests/test_config_edit_schutz_473.py:569
  Evidence: Helfer `_pytest` und beide Regressionsläufe entfernt, 21→19 Tests; restliche Tests (z. B. test_protected_config_paths_set) unverändert.
  Status: CONFIRMED

Confirmation:
  AC: AC-1
  Code reference: tests/test_allowlist_haertung_437.py:113
  Evidence: Nur test_bestehende_409_tests_bleiben_gruen entfernt (8→7); _make_gate_fixture und Folgetests unverändert.
  Status: CONFIRMED

Confirmation:
  AC: AC-1
  Code reference: tests/test_bash_gate_erkennung_299.py:393
  Evidence: REGRESSION-Liste und AC-20-Test am Dateiende entfernt (21→20); letzter verbleibender Test unverändert.
  Status: CONFIRMED

Confirmation:
  AC: AC-1
  Code reference: tests/test_phase_listener_followlines_311.py:350
  Evidence: AC-12-Test entfernt (13→12); AC-13-Block folgt unverändert.
  Status: CONFIRMED

Confirmation:
  AC: AC-1
  Code reference: tests/test_release_tested_proof_633.py:574
  Evidence: Nur der #93-Unterprozessblock am Ende von test_inhaltliche_pruefungen_laufen_auch_ohne_suite entfernt; übrige Asserts bleiben, 8→8 Tests.
  Status: CONFIRMED

Confirmation:
  AC: AC-2
  Code reference: tests/test_suite_tempo_605.py:61
  Evidence: Erkennung fehlender/nicht eingesammelter Dateien funktioniert (Syntax-, Import-, Modul-Skip-, Leer-Fall rot, gesund grün; Prüfer-Nachstellung). Einschränkung siehe F002 (Prüfliste unvollständig).
  Status: CONFIRMED

Confirmation:
  AC: AC-3
  Code reference: tests/test_gate_event_log_worktree_280.py:143
  Evidence: Lokaler Klon + Kopie von core/ und Testdateien; fremde Zeilen im echten Log → grün (Prüfer-Lauf 7.24 s, Log wiederhergestellt); neutralisierte Isolation → rot mit 17 Zeilen im Klon-Log (Zeile 173).
  Status: CONFIRMED

Confirmation:
  AC: AC-4
  Code reference: docs/arbeitsweise.md:121
  Evidence: `pip install pytest pyyaml pytest-xdist` und `-n 4` in arbeitsweise.md:121-122; CLAUDE.md:21 nennt pytest-xdist und -n 4.
  Status: CONFIRMED

Confirmation:
  AC: AC-4
  Code reference: CLAUDE.md:21
  Evidence: Kurzfassung nennt `pytest-xdist` und `-n 4`.
  Status: CONFIRMED

AC-5 / AC-6: ausstehend, Orchestrator (Messläufe, CI-Zeit, Bericht an #605). Nichts in der Umsetzung verhindert sie; CI-Befehl (`-n auto`) unverändert, Klon-Weg funktioniert auch aus flacher Checkout-Kopie.

## Herkunft der Vorbedingungen

kein Sprachprofil konfiguriert (`precondition_origins.default_lang`)

## Verdict

═══════════════════════════════════════
VERDICT: BROKEN
═══════════════════════════════════════
Finding F001: Version 4.48.4 kollidiert mit origin/main (4.48.4 bereits für #808 veröffentlicht, main bei 4.48.5).
  Severity: HIGH
  Evidence: .claude-plugin/plugin.json:3
  Reproduction: git show origin/main:.claude-plugin/plugin.json | grep version → 4.48.5; git show origin/main:CHANGELOG.md | grep '4.48.4' → #808
Finding F002: PRUEFLISTE deckt die -k edit_gate-Auswahl des entfernten 473-Tests nur zu 8 von 17 Dateien ab.
  Severity: MEDIUM
  Evidence: tests/test_suite_tempo_605.py:17
  Reproduction: pytest tests/ -k edit_gate --ignore=tests/test_config_edit_schutz_473.py --collect-only -q → 17 Dateien
Tests: 96 passed, 0 failed, 0 übersprungen (sieben betroffene Dateien seriell)
AC-5/AC-6: ausstehend, Orchestrator

## Geprüfte Dateien

- sha256:a394b2665403c9aa5342ed62c498d3cbb3450d1c5264a48eb5f8dfcfc8e1ceb7  .claude-plugin/plugin.json
- sha256:67093089c98f1ec3ab8aa2825786b745cb4b8531417de00c7fc3a0f00ee5ec96  CLAUDE.md
- sha256:1df6380adf9749ba4857c34980c17176e88c5c16c43987c3b005d3fd193b8a3a  docs/arbeitsweise.md
- sha256:cbead14234272f98c90ab2158364e09292f2fd3e63c7f6d9dcf51bcc77411811  tests/test_allowlist_haertung_437.py
- sha256:36cb8d479f9f0101e62db93d4e10f115eefe9e86787a38337f623b1b613b00c1  tests/test_bash_gate_erkennung_299.py
- sha256:d19e77f66044e7d53ef4384957ba35c7928e4accfb7144e4ada294cfad6039d3  tests/test_config_edit_schutz_473.py
- sha256:ef5eecdf81681ad8ba73d406b50143313be11e1d8a5dfbc59a5704bc71f00d70  tests/test_gate_event_log_worktree_280.py
- sha256:d16ff7655e96b8f9bb2d44ad9e8d4ad85b66ad8fc64d4f68727c19d3676c82a6  tests/test_phase_listener_followlines_311.py
- sha256:cfd9fc9a0827bd60e75a482aace0dac9fc222d91fe765231dc527888b5f8dfb0  tests/test_release_tested_proof_633.py
- sha256:7a9ac3132fdc0dcf96d94f1f5a94106798576c74928a21170a9ff9674008f81a  tests/test_suite_tempo_605.py

## Prüfbasis

- base: a893eb12cd3355bbb669d35284e60867ba57bc50
- blob:d8c346e649edfeefe002175ccb107c2365f49553  .claude-plugin/plugin.json
- blob:57954fd0ccd2dfb1a6427d48d9030aa5747c2db5  CLAUDE.md
- blob:aac6810b1749ab4fe79001dfd275fab85f809283  docs/arbeitsweise.md
- blob:a32bb00e44e02486a5ebbb9bce21f6bb287e2940  tests/test_allowlist_haertung_437.py
- blob:938b641e12b9981ad73e82558c4eb14cf5fe557f  tests/test_bash_gate_erkennung_299.py
- blob:def45965e86eb1cdbddb6cf72d7c68092b2db260  tests/test_config_edit_schutz_473.py
- blob:d3e4aec5214688ee7674f5e71867725ef98e982e  tests/test_gate_event_log_worktree_280.py
- blob:16519062012d7f043f0676a645cb8fa3f2dc5d51  tests/test_phase_listener_followlines_311.py
- blob:5c03c2bfe8fd0f1a9aa20e99415c926000ad7109  tests/test_release_tested_proof_633.py
- blob:2a7d5e88f39358e26b7d86203c26fde32a16b4b0  tests/test_suite_tempo_605.py
- fp:dcf5b1e6bff68e8c868d6d67614678a23516bcb7d3d0946892944b754011fce3  .claude-plugin/plugin.json
- fp:e837414ec17613565ff0a1e2b83ae065237b5e1b5effb5c3d3702da9f209fac4  CLAUDE.md
- fp:d5fc31442a8e3932360dc782dba75c9a28acf7060fb538d5eb8c548beb996717  docs/arbeitsweise.md
- fp:e64404692db06a75dadedb6db7dc6851d21f2a2ed98989f3cfa5e436b064f55a  tests/test_allowlist_haertung_437.py
- fp:e3ab22c8e964f3d50545adaf093065770a3bb4845647db4c6fc8c2eae6d29756  tests/test_bash_gate_erkennung_299.py
- fp:9f064ed593b214899877b955683eeade3de15f1746d9535b26f03646fc68ad90  tests/test_config_edit_schutz_473.py
- fp:e88ca70561143cbeac1eacc104a3920ea151c3d10ba0bfdb98bed4071abdac31  tests/test_gate_event_log_worktree_280.py
- fp:b482a42477526490c6b5489b3c42d3556dda3e5494dd2d186948e586b71f381c  tests/test_phase_listener_followlines_311.py
- fp:4426f94e5d94a8a91265f6177efcfc137edc5d808a2f5a4584068c108f8db888  tests/test_release_tested_proof_633.py
- fp:c9e89891f7349d740b7f2515a83405f277eeb4e1b901c6cdee3a45eb68b1b70f  tests/test_suite_tempo_605.py
