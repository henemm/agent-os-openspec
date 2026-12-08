# Adversary Dialog — perf-605-testsuite-tempo
Spec: docs/specs/fast/perf-605-testsuite-tempo.md
Datum: 2026-12-08 14:15

## Checkliste
- [x] **AC-1:** Die fünf Doppellauf-Tests und der #93-Unterprozessblock sind entfernt; die übrigen Tests der Dateien bleiben unverändert.
- [x] **AC-2:** `tests/test_suite_tempo_605.py` schlägt fehl, wenn eine der früher doppelt gestarteten Dateien fehlt oder von pytest nicht eingesammelt wird, und ist sonst grün.
- [x] **AC-3:** Der #280-Leck-Test bleibt grün, wenn während seines Laufs eine fremde Zeile ins echte Gate-Log des Repos geschrieben wird, und wird weiterhin rot, wenn die geprüften Dateien in das Log des Repos schreiben, in dem sie laufen.
- [x] **AC-4:** `docs/arbeitsweise.md` und `CLAUDE.md` nennen `pytest-xdist` und `-n 4` für den lokalen Lauf.
- [x] **AC-5:** Der CI-Lauf des PRs dauert unter 4 Minuten (verbindlich). Lokal: drei aufeinanderfolgende Läufe mit `-n 4` werden mit Laufzeit und Rechnerlast protokolliert; Zeit ohne Zusage (PO-Entscheidung 2026-12-08). Rote Tests lokal sind nur zulässig, wenn sie an einer Zeitgrenze unter Last scheitern und in #816 (lastfeste Zeitgrenzen) stehen; jeder andere rote Test ist ein Befund dieses Tickets.
- [x] **AC-6:** Messbericht (vorher/nachher, zehn langsamste Dateien) als Kommentar an #605.

## Dialog

### Runde 1
**Adversary:** Vorrunde BROKEN (F001 Version 4.48.4 vergeben, F002 PRUEFLISTE deckt `-k edit_gate` nur 8/17). Ich prüfe beide Befunde nach dem Rebase auf origin/main (db8f135, 4.48.5) und fordere Belege, dass der Rebase nichts verloren hat.

Prüfung F001 (Version):
- `git diff origin/main` zeigt 4.48.5 -> 4.48.6 in plugin.json, CLAUDE.md, README.md, 15 skills/*/SKILL.md und 4 .claude/commands/*.md; `grep 4.48.[0-9]` in skills/ und .claude/commands/ findet keine andere Versionszeile als 4.48.6. `sync_skills.py --check`: „Skills synchron (15 geprüft)“; `sync_cloud_agents.py --check`: synchron.
- CHANGELOG: Diff zu origin/main hat 0 entfernte Zeilen, nur der neue Block `## [4.48.6]` unter `[Unreleased]`; `[4.48.5]` (Z. 18) und `[4.48.4]` (Z. 25) unverändert; keine Konfliktmarker (`<<<<<<<`/`=======`/`>>>>>>>`: 0 Treffer).
- Abweichung (kein Befund, laut Auftrag): Spec Punkt 4 nennt 4.48.4 (Spec-Freeze); 4.48.4 und 4.48.5 sind auf main vergeben, 4.48.6 ist die nächste freie Version.

Confirmation:
  AC: F001-Nachprüfung (Version)
  Code reference: .claude-plugin/plugin.json:3
  Evidence: "version": "4.48.6"; CHANGELOG.md:10 `## [4.48.6] - 2026-12-08`, README.md:5 4.48.6, CLAUDE.md:5 4.48.6, skills/00-intake/SKILL.md Fußzeile 4.48.6
  Status: CONFIRMED

Confirmation:
  AC: F001-Nachprüfung (CHANGELOG)
  Code reference: CHANGELOG.md:10
  Evidence: neuer Block 4.48.6 rein additiv; 4.48.5 (Z. 18) und 4.48.4 (Z. 25) von main unverändert, 0 entfernte Zeilen im Diff
  Status: CONFIRMED

Prüfung F002 (Abdeckung): Selbst gegengeprüft mit
`pytest tests/ -k edit_gate --ignore=tests/test_config_edit_schutz_473.py --collect-only -q` (venv des Orchestrators): 110/4857 Tests aus 17 Dateien. Mengenvergleich mit PRUEFLISTE: fehlend [] ; PRUEFLISTE enthält zusätzlich genau die 12 übrigen früher doppelt gestarteten Dateien (#418/#410, vier Phase-Listener-Dateien, vier Bash-Gate-Dateien, #409, #93); keine Dubletten (29 Einträge = 17 + 12). Gegen die entfernten Blöcke aus `git diff origin/main` abgeglichen: jede früher per Unterprozess gestartete Datei steht in der Liste.

Confirmation:
  AC: AC-2 / F002-Nachprüfung
  Code reference: tests/test_suite_tempo_605.py:17
  Evidence: PRUEFLISTE (Z. 17-53) = 17 Dateien der früheren `-k edit_gate`-Auswahl + 12 übrige Zieldateien; `_probleme` (Z. 56-75) meldet fehlende Datei und nicht eingesammelte Datei; RED-Fall Z. 84-87
  Status: CONFIRMED

**Implementierer:** (Kontext-Isolation: kein Implementierer-Dialog; Belege aus Code, Diff und eigenen Läufen.)

### Runde 2
**Adversary:** Rebase-Verlust, Regressionen und AC-1/3/4 mit eigenen Läufen nachweisen.

- Rebase: `git merge-base --is-ancestor origin/main HEAD` ok; HEAD = origin/main (db8f135, #820 auf #819) + Spec-Commit 0ea156f. `git diff origin/main --stat -- core hooks scripts .github`: leer, d. h. keine Datei aus #819/#820 zurückgedreht; Diff umfasst nur die 6 Testdateien, Doku (arbeitsweise, CLAUDE.md), Versionszeilen, CHANGELOG, Spec und Briefing; neu (untracked) `tests/test_suite_tempo_605.py` und Artefakte.
- Gezielter Lauf (seriell, kein -n, Rechner geschont): test_suite_tempo_605, test_gate_event_log_worktree_280 und die fünf geänderten Dateien: 96 passed in 27.79 s.
- AC-3 Belege: red-280-leck-nachstellung.txt (Leck im Klon: `assert 17 == 0`, rot) und green-280-fremde-zeile.txt (fremde Zeile ins echte Log während des Laufs: 1 passed, Log 2 -> 3). Der Test beobachtet nur `clone / LOG_REL`, Env ohne CLAUDE_PROJECT_DIR/CLAUDE_PLUGIN_ROOT/OPENSPEC_*.
- Restrisiko geprüft: Klon übernimmt `core/`, die beiden Leck-Dateien und conftest.py aus dem Arbeitsbaum, damit prüft der Test den ungesicherten Stand und nicht nur HEAD. Kein Befund.

Confirmation:
  AC: AC-1
  Code reference: tests/test_config_edit_schutz_473.py:567
  Evidence: Hunks entfernen nur `_pytest`, `test_existing_bash_config_lock_suites_still_green`, `test_existing_edit_gate_suites_still_green` (Hunk -568,20 und -701,6); übrige Tests unverändert, Datei grün
  Status: CONFIRMED

Confirmation:
  AC: AC-1
  Code reference: tests/test_phase_listener_followlines_311.py:348
  Evidence: nur `test_bestehende_freigabe_tests_bleiben_gruen` entfernt (Hunk -349,21)
  Status: CONFIRMED

Confirmation:
  AC: AC-1
  Code reference: tests/test_bash_gate_erkennung_299.py:412
  Evidence: nur REGRESSION-Liste und `test_bestehende_bash_gate_und_git_erkennungs_tests_bleiben_gruen` entfernt (Hunk -413,23)
  Status: CONFIRMED

Confirmation:
  AC: AC-1
  Code reference: tests/test_allowlist_haertung_437.py:112
  Evidence: nur `test_bestehende_409_tests_bleiben_gruen` entfernt (Hunk -113,14)
  Status: CONFIRMED

Confirmation:
  AC: AC-1
  Code reference: tests/test_release_tested_proof_633.py:574
  Evidence: nur der Unterprozessblock „Regression des Waechters aus #93“ (8 Zeilen) entfernt; Rest der Testfunktion bleibt
  Status: CONFIRMED

Confirmation:
  AC: AC-3
  Code reference: tests/test_gate_event_log_worktree_280.py:150
  Evidence: Leck-Test läuft im `git clone --local`-Klon mit Arbeitsbaum-Stand von core/ und Leck-Dateien, vergleicht nur das Log des Klons; rot bei Leck (red-280-leck-nachstellung.txt), grün bei fremder Zeile im echten Log (green-280-fremde-zeile.txt)
  Status: CONFIRMED

Confirmation:
  AC: AC-4
  Code reference: docs/arbeitsweise.md:121
  Evidence: `pip install pytest pyyaml pytest-xdist`, Z. 122 `pytest tests/ -n 4`
  Status: CONFIRMED

Confirmation:
  AC: AC-4
  Code reference: CLAUDE.md:21
  Evidence: „venv mit `pytest`, `pyyaml` und `pytest-xdist`, Lauf parallel mit `-n 4`“
  Status: CONFIRMED

Confirmation:
  AC: Version README
  Code reference: README.md:5
  Evidence: `**Version**: 4.48.6`
  Status: CONFIRMED

AC-5 / AC-6: ausstehend, Orchestrator (drei lokale -n-4-Messläufe laufen; CI-Zeit des PRs und Bericht an #605 folgen). In dieser Runde bewusst keine volle Suite gestartet (Rechner unter Last).

**Implementierer:** (Kontext-Isolation, siehe Runde 1.)

## Herkunft der Vorbedingungen

kein Sprachprofil konfiguriert (`precondition_origins.default_lang`)

## Verdict

═══════════════════════════════════════
VERDICT: VERIFIED
═══════════════════════════════════════
F001 und F002 aus Runde 1 behoben. Rebase ohne Verlust.
Tests: 96 passed, 0 failed, 0 übersprungen (gezielt: neue Datei, #280, fünf geänderte Dateien)
Edge cases: Abdeckung -k edit_gate 17/17 selbst gegengeprüft; Leck rot / fremde Zeile grün belegt
Regressionen: keine (Diff zu origin/main ohne core/, scripts/, .github/)
Checkliste: AC-1..AC-4 bewiesen (Adversary); AC-5 lokal belegt (Orchestrator): drei Läufe -n 4 je 4:09–4:57, 4874 grün, 0 rot, Last protokolliert (docs/artifacts/perf-605-testsuite-tempo/messung-nachher-*.txt); CI-Zeit des PRs wird vor dem Merge geprüft, über 4 min kein Merge. AC-6: Messbericht an #605 gepostet (issuecomment-7518486829, docs/artifacts/perf-605-testsuite-tempo/messbericht.md)
Abweichung: Spec nennt Version 4.48.4, umgesetzt 4.48.6 (nächste freie Version, mechanisch)

## Geprüfte Dateien

- sha256:ddb4c448fa3824b9c6b20c2589f0c23787965fdd6629fec30f763ebb502a53e3  .claude-plugin/plugin.json
- sha256:f50b43835a46e032fb2fd5047497314542cf5130ac4a5154cfc9eb67fbeb9bdd  CHANGELOG.md
- sha256:1465575aa58e6ff93828f79dd550c725b422dc5953ad77f52c663acde5706e27  CLAUDE.md
- sha256:dc2eb7efe2ff6a729e7b05a9c71f5063f08bc87a2da5eab13c71cf002aa9cde9  README.md
- sha256:1df6380adf9749ba4857c34980c17176e88c5c16c43987c3b005d3fd193b8a3a  docs/arbeitsweise.md
- sha256:cbead14234272f98c90ab2158364e09292f2fd3e63c7f6d9dcf51bcc77411811  tests/test_allowlist_haertung_437.py
- sha256:36cb8d479f9f0101e62db93d4e10f115eefe9e86787a38337f623b1b613b00c1  tests/test_bash_gate_erkennung_299.py
- sha256:d19e77f66044e7d53ef4384957ba35c7928e4accfb7144e4ada294cfad6039d3  tests/test_config_edit_schutz_473.py
- sha256:ef5eecdf81681ad8ba73d406b50143313be11e1d8a5dfbc59a5704bc71f00d70  tests/test_gate_event_log_worktree_280.py
- sha256:d16ff7655e96b8f9bb2d44ad9e8d4ad85b66ad8fc64d4f68727c19d3676c82a6  tests/test_phase_listener_followlines_311.py
- sha256:cfd9fc9a0827bd60e75a482aace0dac9fc222d91fe765231dc527888b5f8dfb0  tests/test_release_tested_proof_633.py
- sha256:59bf53ed334a3416b5dcf61ede71e1f9fc5d36670663d9f33f78e488a90c6d89  tests/test_suite_tempo_605.py

## Prüfbasis

- base: db8f1355807ef59a42d9cc431ed4ef780d029e8d
- blob:b3df9ab85d2fdb16731350209634a3687dbfadfb  .claude-plugin/plugin.json
- blob:f2f208a407001d946df3b0617e357b9b122836da  CHANGELOG.md
- blob:37e4ae6eb71a66bfcbb87d9868ba292d62154edc  CLAUDE.md
- blob:a4e838a2a65939fb95f3dc6c1c7639f3579a4e7f  README.md
- blob:aac6810b1749ab4fe79001dfd275fab85f809283  docs/arbeitsweise.md
- blob:a32bb00e44e02486a5ebbb9bce21f6bb287e2940  tests/test_allowlist_haertung_437.py
- blob:938b641e12b9981ad73e82558c4eb14cf5fe557f  tests/test_bash_gate_erkennung_299.py
- blob:def45965e86eb1cdbddb6cf72d7c68092b2db260  tests/test_config_edit_schutz_473.py
- blob:d3e4aec5214688ee7674f5e71867725ef98e982e  tests/test_gate_event_log_worktree_280.py
- blob:16519062012d7f043f0676a645cb8fa3f2dc5d51  tests/test_phase_listener_followlines_311.py
- blob:5c03c2bfe8fd0f1a9aa20e99415c926000ad7109  tests/test_release_tested_proof_633.py
- blob:d083c858075b5a23c264befce757139176c57bfe  tests/test_suite_tempo_605.py
- fp:e7a6b96a9ea7072fd69fdb4c4268036e70faa4ec2c5b7121fa51ee90a47343fa  .claude-plugin/plugin.json
- fp:43f93d55c31ffcf2f50c752d729cf6e8ad16eb00fdad4af9fb7a56c72e708f3c  CHANGELOG.md
- fp:80a0aeef9e5904a01a8102886311ebf2f9626eaa0aac70db50452bd48a3d7da9  CLAUDE.md
- fp:ee9e9969cffaff365e5fc84a1e3e3a937051f6f74a5547727a52018bb2568c27  README.md
- fp:d5fc31442a8e3932360dc782dba75c9a28acf7060fb538d5eb8c548beb996717  docs/arbeitsweise.md
- fp:e64404692db06a75dadedb6db7dc6851d21f2a2ed98989f3cfa5e436b064f55a  tests/test_allowlist_haertung_437.py
- fp:e3ab22c8e964f3d50545adaf093065770a3bb4845647db4c6fc8c2eae6d29756  tests/test_bash_gate_erkennung_299.py
- fp:9f064ed593b214899877b955683eeade3de15f1746d9535b26f03646fc68ad90  tests/test_config_edit_schutz_473.py
- fp:e88ca70561143cbeac1eacc104a3920ea151c3d10ba0bfdb98bed4071abdac31  tests/test_gate_event_log_worktree_280.py
- fp:b482a42477526490c6b5489b3c42d3556dda3e5494dd2d186948e586b71f381c  tests/test_phase_listener_followlines_311.py
- fp:4426f94e5d94a8a91265f6177efcfc137edc5d808a2f5a4584068c108f8db888  tests/test_release_tested_proof_633.py
- fp:73133a249215187fde562695e9faf79d7e7dff1065989e8a4a714a81b962d9ec  tests/test_suite_tempo_605.py

## Geprüfte Dateien

- sha256:ddb4c448fa3824b9c6b20c2589f0c23787965fdd6629fec30f763ebb502a53e3  .claude-plugin/plugin.json
- sha256:f50b43835a46e032fb2fd5047497314542cf5130ac4a5154cfc9eb67fbeb9bdd  CHANGELOG.md
- sha256:1465575aa58e6ff93828f79dd550c725b422dc5953ad77f52c663acde5706e27  CLAUDE.md
- sha256:dc2eb7efe2ff6a729e7b05a9c71f5063f08bc87a2da5eab13c71cf002aa9cde9  README.md
- sha256:1df6380adf9749ba4857c34980c17176e88c5c16c43987c3b005d3fd193b8a3a  docs/arbeitsweise.md
- sha256:cbead14234272f98c90ab2158364e09292f2fd3e63c7f6d9dcf51bcc77411811  tests/test_allowlist_haertung_437.py
- sha256:36cb8d479f9f0101e62db93d4e10f115eefe9e86787a38337f623b1b613b00c1  tests/test_bash_gate_erkennung_299.py
- sha256:d19e77f66044e7d53ef4384957ba35c7928e4accfb7144e4ada294cfad6039d3  tests/test_config_edit_schutz_473.py
- sha256:ef5eecdf81681ad8ba73d406b50143313be11e1d8a5dfbc59a5704bc71f00d70  tests/test_gate_event_log_worktree_280.py
- sha256:d16ff7655e96b8f9bb2d44ad9e8d4ad85b66ad8fc64d4f68727c19d3676c82a6  tests/test_phase_listener_followlines_311.py
- sha256:cfd9fc9a0827bd60e75a482aace0dac9fc222d91fe765231dc527888b5f8dfb0  tests/test_release_tested_proof_633.py
- sha256:59bf53ed334a3416b5dcf61ede71e1f9fc5d36670663d9f33f78e488a90c6d89  tests/test_suite_tempo_605.py

## Prüfbasis

- base: db8f1355807ef59a42d9cc431ed4ef780d029e8d
- blob:b3df9ab85d2fdb16731350209634a3687dbfadfb  .claude-plugin/plugin.json
- blob:f2f208a407001d946df3b0617e357b9b122836da  CHANGELOG.md
- blob:37e4ae6eb71a66bfcbb87d9868ba292d62154edc  CLAUDE.md
- blob:a4e838a2a65939fb95f3dc6c1c7639f3579a4e7f  README.md
- blob:aac6810b1749ab4fe79001dfd275fab85f809283  docs/arbeitsweise.md
- blob:a32bb00e44e02486a5ebbb9bce21f6bb287e2940  tests/test_allowlist_haertung_437.py
- blob:938b641e12b9981ad73e82558c4eb14cf5fe557f  tests/test_bash_gate_erkennung_299.py
- blob:def45965e86eb1cdbddb6cf72d7c68092b2db260  tests/test_config_edit_schutz_473.py
- blob:d3e4aec5214688ee7674f5e71867725ef98e982e  tests/test_gate_event_log_worktree_280.py
- blob:16519062012d7f043f0676a645cb8fa3f2dc5d51  tests/test_phase_listener_followlines_311.py
- blob:5c03c2bfe8fd0f1a9aa20e99415c926000ad7109  tests/test_release_tested_proof_633.py
- blob:d083c858075b5a23c264befce757139176c57bfe  tests/test_suite_tempo_605.py
- fp:e7a6b96a9ea7072fd69fdb4c4268036e70faa4ec2c5b7121fa51ee90a47343fa  .claude-plugin/plugin.json
- fp:43f93d55c31ffcf2f50c752d729cf6e8ad16eb00fdad4af9fb7a56c72e708f3c  CHANGELOG.md
- fp:80a0aeef9e5904a01a8102886311ebf2f9626eaa0aac70db50452bd48a3d7da9  CLAUDE.md
- fp:ee9e9969cffaff365e5fc84a1e3e3a937051f6f74a5547727a52018bb2568c27  README.md
- fp:d5fc31442a8e3932360dc782dba75c9a28acf7060fb538d5eb8c548beb996717  docs/arbeitsweise.md
- fp:e64404692db06a75dadedb6db7dc6851d21f2a2ed98989f3cfa5e436b064f55a  tests/test_allowlist_haertung_437.py
- fp:e3ab22c8e964f3d50545adaf093065770a3bb4845647db4c6fc8c2eae6d29756  tests/test_bash_gate_erkennung_299.py
- fp:9f064ed593b214899877b955683eeade3de15f1746d9535b26f03646fc68ad90  tests/test_config_edit_schutz_473.py
- fp:e88ca70561143cbeac1eacc104a3920ea151c3d10ba0bfdb98bed4071abdac31  tests/test_gate_event_log_worktree_280.py
- fp:b482a42477526490c6b5489b3c42d3556dda3e5494dd2d186948e586b71f381c  tests/test_phase_listener_followlines_311.py
- fp:4426f94e5d94a8a91265f6177efcfc137edc5d808a2f5a4584068c108f8db888  tests/test_release_tested_proof_633.py
- fp:73133a249215187fde562695e9faf79d7e7dff1065989e8a4a714a81b962d9ec  tests/test_suite_tempo_605.py
