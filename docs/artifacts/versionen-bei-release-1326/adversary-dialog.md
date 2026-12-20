# Adversary Dialog — versionen-bei-release-1326
Spec: docs/specs/fast/versionen-bei-release-1326.md
Datum: 2026-12-20 09:13

## Checkliste
- [x] **AC-1:** Given zwei Zweige vom selben Stand mit je eigener Notizdatei und ohne inhaltliche Überschneidung / When beide nacheinander in den Hauptstand übernommen werden / Then gibt es keinen Konflikt, auch wenn zwischen beiden eine Version veröffentlicht wurde.
- [x] **AC-2:** Given mehrere Notizen mit `patch` und `minor` / When `release_notes.py build` läuft / Then entsteht genau eine neue Version nach der höchsten Stufe, ihr CHANGELOG-Abschnitt enthält jede Notiz genau einmal, und die Notizdateien sind gelöscht.
- [x] **AC-3:** Given ein Stand nach `build` / When die Release-Prüfungen für Version, README, CLAUDE.md und Skills laufen / Then sind alle grün und nennen dieselbe neue Version; ein gefüllter `[Unreleased]`-Text steht im neuen Abschnitt.
- [x] **AC-4:** Given eine Notiz ohne gültige `bump`-Zeile, ohne `### `-Block oder ohne Issue-Nummer, oder ein PR mit Notiz und eigenem Versions-Bump / When `release_check.py --pr-gate` läuft / Then endet es rot und nennt Datei und Grund; ein gültiger PR mit Notiz ist grün.
- [x] **AC-5:** Given ein Versions-Commit auf `release/**` / When der Testumfang bestimmt wird / Then ist er nur bei Tested-Nachweis des Elterncommits und identischem Nachbau kurz, bei jeder Abweichung oder jedem Fehler voll.
- [x] **AC-6:** Given der Hauptstand ist während der Prüfung weitergelaufen, die Checks sind rot oder der Schlüssel fehlt / When der Veröffentlichungsschritt läuft / Then bleiben `main` und Tags unverändert, und der Hilfszweig ist entfernt; nur der erste Fall endet grün.
- [x] **AC-7:** Given ein PR nach altem Muster mit eigenem Versions-Bump und ohne Notiz / When er im Hauptstand ist / Then wird seine Version wie bisher veröffentlicht, ohne neuen Versions-Commit.
- [x] **AC-8:** Given ein PR mit Notiz wurde per `ship.py --merge` übernommen / When die Notiz auf `origin/main` verschwindet oder die Wartezeit abläuft / Then meldet `ship.py` `RELEASE=yes` bzw. `RELEASE=pending`, aktualisiert die Plugin-Stände erst danach und endet in beiden Fällen mit Exit 0.
- [x] **AC-9 (nachgelagert):** Given diese Änderung ist übernommen und bringt selbst eine Notizdatei mit / When `release.yml` auf `main` läuft / Then erscheint ohne Handgriff eine neue Version mit Tag und Release, und #1326 steht in deren CHANGELOG-Abschnitt. — NACHGELAGERT
- [x] **AC-10 (nachgelagert):** Given zwei gleichzeitig fertige echte Änderungen mit Notizdatei / When sie nacheinander ausgeliefert werden / Then braucht keine eine Konfliktlösung in Versionsnummer oder CHANGELOG, und beide stehen unter einer veröffentlichten Version. — NACHGELAGERT

## Dialog

### Runde 1 (Angriff, Beweise)

Befehle: pytest tests/test_release_notes_1326.py (11 passed); Probe-Skript mit Temp-Repo (Committer-Datum -05:00 ergibt UTC-Tag korrekt, Unreleased gefuellt, README in changes/ ignoriert, gleiche Stufe, Sortierung numerisch); publish_decision-Matrix; CLI scope mit falschem SHA und decide mit unbekanntem Wert -> fail-closed. Volle Suite: 8357 passed, 39 skipped (qa_gate hat keinen test_command, Suite direkt mit -n 4 gelaufen, test-run-output.txt).

Confirmation:
  AC: AC-1
  Code reference: tests/test_release_notes_1326.py:104
  Evidence: zwei Zweige mit je eigener Notiz mergen konfliktfrei, auch nach dazwischenliegender Version
  Status: CONFIRMED

Confirmation:
  AC: AC-2
  Code reference: scripts/release_notes.py:222
  Evidence: build: hoechste Stufe, Bloecke nach Issue sortiert (Probe 2 vor 10), Notizen geloescht, README zaehlt nie (Probe)
  Status: CONFIRMED

Confirmation:
  AC: AC-3
  Code reference: scripts/release_notes.py:179
  Evidence: Unreleased-Text wandert in neuen Abschnitt (Probe: 'Carried text'), plugin.json/README/CLAUDE.md/skills synchron
  Status: CONFIRMED

Confirmation:
  AC: AC-4
  Code reference: scripts/release_check.py:432
  Evidence: validate_notes + Notiz-mit-Bump rot mit Datei und Grund; Probe: Bump klein/ohne ###/ohne Issue/leer abgelehnt
  Status: CONFIRMED

Confirmation:
  AC: AC-5
  Code reference: scripts/release_notes.py:105
  Evidence: decide_test_scope fail-closed (proof!=True, leer, None -> full); scope mit unbekanntem SHA -> SCOPE=full
  Status: CONFIRMED

Confirmation:
  AC: AC-6
  Code reference: scripts/release_notes.py:116
  Evidence: publish_decision: Matrix aus 5x3x5 Werten, push_main nur bei key True, green, moved False; Hilfszweig immer geloescht; nur moved=True ist ok
  Status: CONFIRMED

Confirmation:
  AC: AC-7
  Code reference: scripts/release_notes.py:249
  Evidence: plan: Version ohne Tag -> legacy (alter Weg), kein Versions-Commit
  Status: CONFIRMED

Confirmation:
  AC: AC-8
  Code reference: scripts/ship.py:463
  Evidence: wait_for_release + RELEASE=yes|pending vor sync_main_folder, Exit nur am Merge
  Status: CONFIRMED

Finding:
  ID: F001
  Severity: MEDIUM
  Category: edge_case
  Code reference: .github/workflows/release.yml:150
  Description: Der Push auf release/v<x.y.z> ist ohne Zwang und ohne vorheriges Loeschen; der Loesch-Schritt laeuft nur bei pushed=yes. Bleibt ein Hilfszweig nach hartem Runnerabbruch stehen, scheitert jeder Folgelauf (anderer Commit-Hash) am Push, ohne Aufraeumen, bis jemand den Zweig von Hand loescht.
  Spec requirement: AC-6 — Hilfszweig ist entfernt
  Conflict: Selbstheilung fehlt im seltenen Abbruchfall; main/Tags bleiben unberuehrt, also kein Datenverlust.
  Remediation: Vor dem Push `git push --delete` des gleichnamigen Zweigs (|| true) oder vor dem Bau veraltete release/*-Zweige loeschen.

Finding:
  ID: F002
  Severity: LOW
  Category: edge_case
  Code reference: scripts/ship.py:476
  Description: wait_for_release meldet yes, sobald die Notiz nicht auf dem frisch geholten origin/main liegt; ein veralteter Fetch direkt nach dem Merge koennte die Notiz noch nicht enthalten und faelschlich yes liefern.
  Spec requirement: AC-8
  Conflict: Nur Zeitfenster-Risiko, gh pr merge kehrt erst nach dem Merge zurueck; Exit-Code unberuehrt.
  Remediation: Zusaetzlich pruefen, dass der Merge-Commit auf origin/main liegt.

### Runde 2 (Nachpruefung)

Nachgeprueft: Key fehlt -> build-Schritt exit 0 mit key=no, publish-Schritt entscheidet red (BASE leer -> MOVED=yes, decide key=no -> ok=no, Ergebnisschritt exit 1, main unberuehrt). Checks rot/Timeout -> push_main=no. main weitergelaufen -> ok=yes, kein Push, gruen. Push von main abgelehnt und main weiter -> gruen, sonst rot. Tag-Push scheitert nach main-Push -> naechster Lauf plan=legacy tagt nach (selbstheilend). Concurrency-Gruppe release ohne cancel. ci.yml: spec-gate/adversary/release-readiness auf release/** uebersprungen, tests laeuft voll oder kurz. Beide Findings ohne Auswirkung auf AC-1 bis AC-8; kein Befund bricht eine AC.

Weitere Code reference fuer geaenderte Dateien:
Code reference: scripts/release_notes.py:1
Code reference: scripts/release_check.py:421
Code reference: .github/workflows/ci.yml:3
Code reference: .github/workflows/release.yml:110
Code reference: scripts/ship.py:463
Code reference: tests/_changelog.py:35
Code reference: tests/test_release_notes_1326.py:1
Code reference: changes/README.md:1
Code reference: CLAUDE.md:1
Code reference: docs/arbeitsweise.md:1
Code reference: docs/architektur.md:1
Code reference: core/commands/60-validate.md:1
Code reference: core/commands/bauen.md:1
Code reference: core/agents/docs-updater.md:1

## Herkunft der Vorbedingungen

kein Sprachprofil konfiguriert (`precondition_origins.default_lang`)

## Verdict

VERDICT: VERIFIED

Tests: 8357 passed, 0 failed, 39 uebersprungen. Findings F001 (MEDIUM) und F002 (LOW) ohne ACs zu brechen.

## Geprüfte Dateien

- sha256:33759e88486fd18d36f8e1dbb29ef6771598fd9fcaa420f0f6d2b88c123f177e  .github/workflows/ci.yml
- sha256:358547263fd7301113c048a4927bcc12de05eb119f15f8c7bd531cdfe6fcb5c5  .github/workflows/release.yml
- sha256:ee2e7d529b950b5539676f21d504b7bb5ddebdf51a47d53cfeb585b932785074  CLAUDE.md
- sha256:d31da693351301bf3eb2b919f2948dafcf00e8aaac9e46dcea23c99f72dc4d26  changes/README.md
- sha256:378081027affb2956ba4c27ad231ce7f5e6560bdb79be6aeb24949cab1bba8fc  core/agents/docs-updater.md
- sha256:244dd550ce68c276196c187c5b50befe25129038c2914ce97c63c6bd9d0d2ddd  core/commands/60-validate.md
- sha256:36142f8120e96be0485d8285292055144c4c4d97cbb62ec8918f3a23baaaa2e4  core/commands/bauen.md
- sha256:8f7fac64ab9dcf9db8015d5029c9ec8b3261395b843ad97efd09b1db7486dd7f  docs/arbeitsweise.md
- sha256:e9dbadd079742106b5b4bb863a96b6d91c610f5ee5b7d751801e408906c4b64a  docs/architektur.md
- sha256:25c87a1e2204fdca85d4b2ed52ba7a3155b627589a64dd8c20425ac2844c424e  scripts/release_check.py
- sha256:c0c5365acca0ece4d7c2b709ee86cc24ee13cbd94d9d43d6bd6620387d8592e7  scripts/release_notes.py
- sha256:0891358e595af65c8436b0798d40ac9ef3af560769d0af9e3613e06bc8e06013  scripts/ship.py
- sha256:676a685623e42c4438022ec2d067d5a604053c009968cbed98efeecf28f34751  tests/_changelog.py
- sha256:3387c93c999058a4585a908babd302b4b37d730b30fc9c6f36a5fced50e3f13d  tests/test_release_notes_1326.py

## Prüfbasis

- base: 9d7962b0d6e654d3b674dd495843c189a5d6b204
- blob:9f0d01e35fc49d622e05e82cbef066b5d7897395  .github/workflows/ci.yml
- blob:35de060ad6f8570b1eca6cfbeab5698b87e5f9fc  .github/workflows/release.yml
- blob:0de35fd00c484010eaeea91b3aef94f9a2ca3d84  CLAUDE.md
- blob:15a5f27b412170f7a14b991fcefd4ed4fe09e5a5  changes/README.md
- blob:9f44c867320ed69b6b47211d9883f1bd72a4f59c  core/agents/docs-updater.md
- blob:380dd19ad4647f6f5e78e96c688d5be78290795b  core/commands/60-validate.md
- blob:1afabd4f2068bbb301b8d2307db93d8f6d417385  core/commands/bauen.md
- blob:2c0ba0f01d5e628c0ea71a4c1dd8c0697558ff6a  docs/arbeitsweise.md
- blob:f5101c9f811e77b1ea39e7770000011b82b3fff9  docs/architektur.md
- blob:78277f16d54faca4fe945355deac7f136033a3c8  scripts/release_check.py
- blob:bf0cb00ca3c0394efe22b22c3fd66f8377b0daaa  scripts/release_notes.py
- blob:7f7e765d2df2a706e24bfbff793be0d6e0cad098  scripts/ship.py
- blob:0bbfe3d0c78548da2538ea7e64f9da50726054a1  tests/_changelog.py
- blob:bb0183e9fcac35623c897b9b18cc4ff6f5008d38  tests/test_release_notes_1326.py
- fp:c4ffb161329c46fffb6e090f1d8a291e9a46b7ba6e5b84929c99a07bb4adfccd  .github/workflows/ci.yml
- fp:22e20ab8efef7ed8b0b5136322e988a25d4f74b9c190d183568ae804a16db1d5  .github/workflows/release.yml
- fp:ee8c7e95d5896c4dc856e4bee67a4ddeff57828b9204ee1e689d04eca3a18be1  CLAUDE.md
- fp:5489baf1efe1f1773211c93ec8361b46a1efd57dd285f3af80da98bef419df84  changes/README.md
- fp:63a5c2ca666fba26d8f2dcbceffbf166bdc41d0511116d506cec805079715a9b  core/agents/docs-updater.md
- fp:0802c2bbd936146c5367834bc3fd27b1a792ae33a30b5eb5c66f4bf2dbb893af  core/commands/60-validate.md
- fp:afaf3290416843bf47fa72b1e6e9a6f4f6a36637649773bcb39fd3c7a5b1fed6  core/commands/bauen.md
- fp:737493a0b99e76316094f4fedc0b76c5a3f9dd008d58bed232092d4d4f546a56  docs/arbeitsweise.md
- fp:ac92c0eb10cb22def7efae38985a9c3e0b1f2396645acfaeb4095dc8eb9ef5c5  docs/architektur.md
- fp:61c9591eee9244aa06e9be912e7a6b4444ac884e97ca825ef713b1588310fa43  scripts/release_check.py
- fp:c72ee3c1e1abea9677f5262751f02f2e7afc9677e97ce3edf3b35dc526416fce  scripts/release_notes.py
- fp:e37aa16f6c7cf2aec161241456c955bfc4c07ac0eb8ec9f087e9e6fab24eeea9  scripts/ship.py
- fp:91b4dcfe68dbcf0d2a8287bb489178ce59a6808e46ee47e398a73c6f85f8c663  tests/_changelog.py
- fp:5be7a503a0b49bb53ac7144dfe8dc3a709b806cbce3dd57051e0af0d1399609f  tests/test_release_notes_1326.py

## Geprüfte Dateien

- sha256:33759e88486fd18d36f8e1dbb29ef6771598fd9fcaa420f0f6d2b88c123f177e  .github/workflows/ci.yml
- sha256:358547263fd7301113c048a4927bcc12de05eb119f15f8c7bd531cdfe6fcb5c5  .github/workflows/release.yml
- sha256:ee2e7d529b950b5539676f21d504b7bb5ddebdf51a47d53cfeb585b932785074  CLAUDE.md
- sha256:d31da693351301bf3eb2b919f2948dafcf00e8aaac9e46dcea23c99f72dc4d26  changes/README.md
- sha256:378081027affb2956ba4c27ad231ce7f5e6560bdb79be6aeb24949cab1bba8fc  core/agents/docs-updater.md
- sha256:244dd550ce68c276196c187c5b50befe25129038c2914ce97c63c6bd9d0d2ddd  core/commands/60-validate.md
- sha256:36142f8120e96be0485d8285292055144c4c4d97cbb62ec8918f3a23baaaa2e4  core/commands/bauen.md
- sha256:8f7fac64ab9dcf9db8015d5029c9ec8b3261395b843ad97efd09b1db7486dd7f  docs/arbeitsweise.md
- sha256:e9dbadd079742106b5b4bb863a96b6d91c610f5ee5b7d751801e408906c4b64a  docs/architektur.md
- sha256:25c87a1e2204fdca85d4b2ed52ba7a3155b627589a64dd8c20425ac2844c424e  scripts/release_check.py
- sha256:c0c5365acca0ece4d7c2b709ee86cc24ee13cbd94d9d43d6bd6620387d8592e7  scripts/release_notes.py
- sha256:0891358e595af65c8436b0798d40ac9ef3af560769d0af9e3613e06bc8e06013  scripts/ship.py
- sha256:676a685623e42c4438022ec2d067d5a604053c009968cbed98efeecf28f34751  tests/_changelog.py
- sha256:3387c93c999058a4585a908babd302b4b37d730b30fc9c6f36a5fced50e3f13d  tests/test_release_notes_1326.py

## Prüfbasis

- base: 9d7962b0d6e654d3b674dd495843c189a5d6b204
- blob:9f0d01e35fc49d622e05e82cbef066b5d7897395  .github/workflows/ci.yml
- blob:35de060ad6f8570b1eca6cfbeab5698b87e5f9fc  .github/workflows/release.yml
- blob:0de35fd00c484010eaeea91b3aef94f9a2ca3d84  CLAUDE.md
- blob:15a5f27b412170f7a14b991fcefd4ed4fe09e5a5  changes/README.md
- blob:9f44c867320ed69b6b47211d9883f1bd72a4f59c  core/agents/docs-updater.md
- blob:380dd19ad4647f6f5e78e96c688d5be78290795b  core/commands/60-validate.md
- blob:1afabd4f2068bbb301b8d2307db93d8f6d417385  core/commands/bauen.md
- blob:2c0ba0f01d5e628c0ea71a4c1dd8c0697558ff6a  docs/arbeitsweise.md
- blob:f5101c9f811e77b1ea39e7770000011b82b3fff9  docs/architektur.md
- blob:78277f16d54faca4fe945355deac7f136033a3c8  scripts/release_check.py
- blob:bf0cb00ca3c0394efe22b22c3fd66f8377b0daaa  scripts/release_notes.py
- blob:7f7e765d2df2a706e24bfbff793be0d6e0cad098  scripts/ship.py
- blob:0bbfe3d0c78548da2538ea7e64f9da50726054a1  tests/_changelog.py
- blob:bb0183e9fcac35623c897b9b18cc4ff6f5008d38  tests/test_release_notes_1326.py
- fp:c4ffb161329c46fffb6e090f1d8a291e9a46b7ba6e5b84929c99a07bb4adfccd  .github/workflows/ci.yml
- fp:22e20ab8efef7ed8b0b5136322e988a25d4f74b9c190d183568ae804a16db1d5  .github/workflows/release.yml
- fp:ee8c7e95d5896c4dc856e4bee67a4ddeff57828b9204ee1e689d04eca3a18be1  CLAUDE.md
- fp:5489baf1efe1f1773211c93ec8361b46a1efd57dd285f3af80da98bef419df84  changes/README.md
- fp:63a5c2ca666fba26d8f2dcbceffbf166bdc41d0511116d506cec805079715a9b  core/agents/docs-updater.md
- fp:0802c2bbd936146c5367834bc3fd27b1a792ae33a30b5eb5c66f4bf2dbb893af  core/commands/60-validate.md
- fp:afaf3290416843bf47fa72b1e6e9a6f4f6a36637649773bcb39fd3c7a5b1fed6  core/commands/bauen.md
- fp:737493a0b99e76316094f4fedc0b76c5a3f9dd008d58bed232092d4d4f546a56  docs/arbeitsweise.md
- fp:ac92c0eb10cb22def7efae38985a9c3e0b1f2396645acfaeb4095dc8eb9ef5c5  docs/architektur.md
- fp:61c9591eee9244aa06e9be912e7a6b4444ac884e97ca825ef713b1588310fa43  scripts/release_check.py
- fp:c72ee3c1e1abea9677f5262751f02f2e7afc9677e97ce3edf3b35dc526416fce  scripts/release_notes.py
- fp:e37aa16f6c7cf2aec161241456c955bfc4c07ac0eb8ec9f087e9e6fab24eeea9  scripts/ship.py
- fp:91b4dcfe68dbcf0d2a8287bb489178ce59a6808e46ee47e398a73c6f85f8c663  tests/_changelog.py
- fp:5be7a503a0b49bb53ac7144dfe8dc3a709b806cbce3dd57051e0af0d1399609f  tests/test_release_notes_1326.py
