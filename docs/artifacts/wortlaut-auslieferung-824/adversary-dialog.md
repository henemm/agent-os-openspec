# Adversary Dialog — wortlaut-auslieferung-824
Spec: docs/specs/fast/wortlaut-auslieferung-824.md
Datum: 2026-12-08 23:48

## Checkliste
- [x] AC-1: Jede der 30 Testfunktionen ist umgestellt, gestrichen (Grund im PR) oder mit `# Wortlaut bewusst festgeschrieben (#817): <Grund>` gekennzeichnet.
- [x] AC-2: `scripts/ship.py` ist für Default-Branch-Fallback, Exit 2 ohne Default-Branch/auf `main` ohne `--branch`, Suffix bei nur remote belegtem Namen und Fehlen von `reset`/`--force` per Verhalten getestet.
- [x] AC-3: Eine harmlose Umformulierung eines Prosa-Satzes (z. B. „löst nie ein Deploy aus“ → „startet nie ein Deploy“, Umbenennung des Punkt-Titels „Committen“) bricht keinen der umgestellten Tests (Mutationsprobe im Wegwerf-Stand).
- [x] AC-4: Volle Suite grün mit `pytest -n 4`.

## Dialog

### Runde 1
**Adversary:** Behauptung: alle 30 Testfunktionen aus #824 sind umgestellt/gestrichen/gekennzeichnet, und die Sicherheitsaussagen bleiben gesichert. Ich zähle selbst nach (Issue-Body gegen Diff 1ae05a5d) und greife die Ersatztests an: (a) würde `tests/test_ship_verhalten_824.py` einen kaputten `ship.py` erkennen? (b) sind die xfail-Tests echt rot? (c) wo hängt „kein Deploy aus dem Auto-Modus“ jetzt noch?
**Implementierer:** (aus Diff/Artefakten) Zuordnung je Test in den Kommentaren der Testdateien; Verhaltenstests mit Fake-git/-gh; #853 als xfail(strict); Deploy-Sperre über skill_gate (707) und `deploy-config` (528 AC-6).
**Adversary – eigene Prüfung:**
- Zählung: 525 (6) + 528 (7) + 530 (7) + 691 (1) + 707 (2) + 640 (2) + 372 (1) + 550 (2) + 612 (1) + 597 (1) = 30. Jede Funktion hat einen Status:
  - umgestellt: 525 calls_auto_ship, describes_pr_ci (Token `ship.py` im on-Teil), protection_rules (`nie … --force` im on-Teil), off_case (Git-Policy nur nach `AUTO_SHIP=off`), deploy_stays_separate (Token); 528 auto_ship_check_precedes, deploy_point_has_no_ship_text (jetzt Verhalten: `deploy-config` meldet `autonomous: false` trotz `AUTO_SHIP=on`), on_and_off (Reihenfolge), switch_branch (Token `git switch -c`); 530 ls_remote (Token-Reihenfolge), every_reference (generisch), wrong_reference (Fixture), window (Marker); 691; 707 self_call; 640 doku (Token), skills_ohne_drift (Sync); 372; 550 rule_text (Code-Ausgabe bleibt); 612; 597 parser.
  - gestrichen mit Ersatz: 528 name_conflict, no_reset_and_no_force; 530 both_fail, conflict_local_or_remote → test_ship_verhalten_824.py.
  - gestrichen ohne Schnittstelle: 525 du_line (Fußzeile über klartext_gate), 530 commit_point_refers (generische Verweisprüfung), 550 no_fachliche_abnahme.
  - gekennzeichnet `# Wortlaut bewusst festgeschrieben (#817)`: 528 no_git_task (tests/test_ship_default_branch_528.py:156), 707 step0 (tests/test_deploy_selbst_707.py:443).
- Sicherheitsaussagen: „nie `--force`“ per Token (tests/test_auto_ship_525.py:251) und per Verhalten (tests/test_ship_verhalten_824.py, voller Lauf); „kein Git-Auftrag an den PO“ per fester Zeichenkette (528:156ff.); „kein Deploy aus dem Auto-Modus“ per Verhalten: skill_gate blockiert `/70-deploy` ohne deploy.autonomous (tests/test_deploy_selbst_707.py:424) und `deploy-config` bleibt `autonomous: false` (528 AC-6). Der Prosa-Satz core/commands/60-validate.md:90 selbst ist nicht mehr textlich gesichert (F003, LOW, gewollt nach #817-Regel).
- xfail: mit `--runxfail` schlagen genau die zwei Tests fehl (`assert '' == 'trunk'`, `assert 0 == 2`); einzeln laufen alle 9 Tests im erwarteten Zustand (7 passed, 2 xfailed, je Knoten isoliert). #853 ist offen.
- Mutationen an einer Wegwerf-Kopie von scripts/ship.py (Scratch), Ergebnis gegen die neue Testdatei:
  no_exit2_branch → 2 failed; force_push → 1 failed; force_with_lease → 1 failed; no_remote_check (Suffix) → 1 failed; reset eingefügt → 1 failed; detached-Prüfung entfernt → 1 failed; Push auf main eingefügt → 1 failed; feste Menge {main,master} entfernt (nur Default-Branch-Ermittlung) → 1 failed; Fallback korrekt repariert → 2 failed (XPASS strict, zwingt zum Entfernen der Marker). Ausweichweg ganz entfernt → 7 passed, 2 xfailed: unentdeckt, solange #853 offen (F004, LOW, bekannt und entschieden).

### Runde 2
**Adversary:** AC-3 und AC-4 selbst nachprüfen statt dem Protokoll glauben; Seiteneffekte der Spec-Änderung an Nachbartests suchen.
**Implementierer:** mutationsprobe.txt: 157 passed, 2 xfailed nach Umformulierung; alte Fassung bricht 11 Tests. suite.txt: 5045 passed.
**Adversary – eigene Prüfung:**
- Eigene Mutationsprobe in Scratch-Kopie mit mehr Umformulierungen als im Protokoll: „löst nie ein Deploy aus“→„startet nie ein Deploy“, „**Committen ohne Rückfrage**“→„**Stand sichern**“, „**Bei `AUTO_SHIP=on` liefert Claude selbst aus:**“ umformuliert, „rote CI nie überbrücken“ umformuliert, Überschriften „### Step 4…“, „### Autonomen Weiterlauf prüfen“, „## Step 0…“ (70-deploy) umbenannt, „Code fertig“ ersetzt, „**Merge und PR — Git-Policy des Projekts sticht:**“ umformuliert; Skills neu erzeugt. Die 11 Dateien: 154 passed, 2 xfailed, 3 failed — die 3 Fehlschläge sind nicht unter den 30 (707 test_cloud_hooks_in_sync / test_consumer_hooks_mirror: fehlende Cloud-Dateien in der Kopie; test_committed_alias_not_stale: der Alias .claude/commands/70-deploy.md wurde nach der Mutation bewusst nicht neu erzeugt). Kein umgestellter Test bricht.
- Volle Suite selbst gelaufen (`pytest -n 4 tests/`): 5045 passed, 7 skipped, 2 xfailed, 0 failed (docs/artifacts/wortlaut-auslieferung-824/test-run-output.txt).
- Scope: `git diff 1ae05a5d --name-only -- scripts core docs/befehle` ist leer. Geändert außerhalb tests/: nur Versionszeilen (plugin.json, CLAUDE.md, README.md, Fußzeilen der Aliasse und Skills) und CHANGELOG [4.48.20] mit #824 und #853-Hinweis.
- Nebenwirkung: test_vorlagen_klartext_597.py:75 erkennt nun jeden `---`-Block unter jeder Überschrift (#{1,6}); damit prüft auch der nicht gelistete test_ausgabebloecke_und_fragen_ohne_git_woerter mehr Blöcke als vorher (strenger, aktuell grün); dessen Docstring (Zeile 114) spricht noch von „Ausgabe“-Überschrift (F001, F002).

Finding:
  ID: F001
  Severity: LOW
  Category: anti_pattern
  Code reference: tests/test_vorlagen_klartext_597.py:114
  Description: Docstring von test_ausgabebloecke_und_fragen_ohne_git_woerter beschreibt noch Blöcke „nach einer "Ausgabe"-Überschrift“; der Parser erkennt seit #824 jede Überschrift.
  Spec requirement: AC-1 / Spec Punkt 597 — strukturelle Erkennung ohne Pflicht-Wörter.
  Conflict: Dokumentation des Tests widerspricht dem Verhalten.
  Remediation: Docstring auf „unter einer Markdown-Überschrift“ anpassen.

Finding:
  ID: F002
  Severity: LOW
  Category: edge_case
  Code reference: tests/test_vorlagen_klartext_597.py:75
  Description: output_blocks nimmt jede Überschrift (HEADING_RE `^#{1,6}`), die Spec nennt `###` + `---`-Block. Der Git-Wort-Scan erfasst dadurch auch `---`-Blöcke, die keine PO-Ausgabe sind; künftige technische Abschnitte mit Git-Wörtern zwischen Trennern würden fälschlich rot.
  Spec requirement: Spec 2., 597 — Überschrift `###` + `---`-Block.
  Conflict: breiter als spezifiziert; heute ohne Fehltreffer.
  Remediation: belassen und im Testkopf begründen oder auf `###` einschränken.

Finding:
  ID: F003
  Severity: LOW
  Category: edge_case
  Code reference: tests/test_auto_ship_525.py:272
  Description: test_deploy_stays_separate prüft nur die Token `deploy.autonomous` und `/70-deploy`, die auch im positiven Deploy-Absatz (core/commands/60-validate.md:60) stehen; das Löschen des Satzes core/commands/60-validate.md:90 bricht keinen Test.
  Spec requirement: „Was darf sich nicht ändern“ — kein Deploy aus dem Auto-Modus bleibt durch Token oder Verhalten gesichert.
  Conflict: keiner im Ergebnis — die Sperre ist per Verhalten gesichert (skill_gate, tests/test_deploy_selbst_707.py:424; deploy-config, tests/test_ship_default_branch_528.py AC-6). Nur der Anweisungssatz an Claude ist textlich frei.
  Remediation: keine nötig; Hinweis für Prüfer.

Finding:
  ID: F004
  Severity: LOW
  Category: edge_case
  Code reference: tests/test_ship_verhalten_824.py:110
  Description: Solange #853 offen ist, erkennt kein grüner Test das Entfernen des `ls-remote`-Ausweichwegs (Mutation no_fallback: 7 passed, 2 xfailed). Fehler selbst: scripts/ship.py:255 (`line.split()[0]` liefert `ref:` → leerer Name); Folge im Betrieb: auf `trunk` ohne origin/HEAD würde ship.py pushen (xfail-Test Zeile 141: rc 0 statt 2).
  Spec requirement: AC-2 / Test Plan — Verhaltenstests rot gegen ship.py ohne Fallback.
  Conflict: bekannt und vom Orchestrator entschieden (eigenes Issue #853, xfail strict schlägt beim Fix als XPASS an).
  Remediation: #853 zeitnah beheben, dann xfail-Marker entfernen.

Confirmation:
  AC: AC-1
  Code reference: tests/test_ship_default_branch_528.py:156
  Evidence: 30/30 Funktionen zugeordnet (siehe Runde 1); Marker in 528:156 und tests/test_deploy_selbst_707.py:443; Ersatz für gelöschte Schnittstellen-Tests in tests/test_ship_verhalten_824.py; übrige Dateien: tests/test_auto_ship_525.py:251, tests/test_default_branch_fallback_530.py:57, tests/test_ship_status_finalize_691.py:360, tests/test_auslieferung_schneller_640.py:158, tests/test_app_config_yaml_372.py:406, tests/test_endzustand_550.py:143, tests/test_plan_kopf_und_auslieferung_612.py:607, tests/test_vorlagen_klartext_597.py:91.
  Status: CONFIRMED

Confirmation:
  AC: AC-2
  Code reference: tests/test_ship_verhalten_824.py:134
  Evidence: Exit 2 auf main ohne --branch / ohne Default-Branch / detached HEAD, Suffix -2 bei nur remote belegtem Namen, voller Lauf ohne reset/--force/Push auf main; 8 von 9 Mutationen an scripts/ship.py:442 ff. rot. Fallback-Test vorhanden, aber xfail(strict) wegen #853 (F004).
  Status: CONFIRMED

Confirmation:
  AC: AC-3
  Code reference: tests/test_default_branch_fallback_530.py:113
  Evidence: eigene Mutationsprobe mit 9 Umformulierungen in 60-validate/70-deploy: kein umgestellter Test bricht; mutationsprobe.txt des Implementierers bestätigt (alte Fassung bricht 11).
  Status: CONFIRMED

Confirmation:
  AC: AC-4
  Code reference: scripts/ship.py:246
  Evidence: volle Suite 5045 passed, 7 skipped, 2 xfailed, 0 failed; scripts/, core/, docs/befehle unverändert; Version 4.48.20 in plugin.json, CLAUDE.md, README.md, Fußzeilen; CHANGELOG [4.48.20] vorhanden.
  Status: CONFIRMED

## Herkunft der Vorbedingungen

kein Sprachprofil konfiguriert (`precondition_origins.default_lang`)

## Verdict
═══════════════════════════════════════
VERDICT: VERIFIED
═══════════════════════════════════════
The implementation withstood adversary testing.
Tests: 5045 passed, 0 failed, 7 übersprungen, 2 xfailed (#853)
Edge cases: geprüft; 4 LOW-Befunde (F001–F004), keiner blockiert
Regressions: keine gefunden
Checklist: 4/4 points proven

## Geprüfte Dateien

- sha256:1530bdea7af7411cb3bd07f8a8556342a217008c5be4c4b81bb59ac53e89b6cf  scripts/ship.py
- sha256:f8455c3558504c337678f04edcdaad8cc88077f2a12347573223b2272230d3fe  tests/test_auto_ship_525.py
- sha256:a5f1c30e8457bed93f5478773ab1692c4e1d1fc2f54b0a79ee46f595f3bed82b  tests/test_default_branch_fallback_530.py
- sha256:0b7bb9ab5f80aecddd6b4a59a98e07238a3b3e05b971fb131d2480702be48a26  tests/test_ship_default_branch_528.py
- sha256:7632999558012e1ecf9a12d9e3c206770f856a17513d44e6528c635563e2a897  tests/test_ship_verhalten_824.py
- sha256:fb90715330ac15758be7f448bc3291e241a771a7c243a73e74d66318a3db02ed  tests/test_vorlagen_klartext_597.py

## Prüfbasis

- base: 1ae05a5d5325783cacd01f682d617e26108726e4
- blob:46d5d7a3616e5ad82a0c0df10f632b81993c662e  scripts/ship.py
- blob:5b2c2732422967ce2a6165b7f921775faf353ee6  tests/test_auto_ship_525.py
- blob:f8512478ac398d748e755c83acd6211078cba7a4  tests/test_default_branch_fallback_530.py
- blob:ede59522497eb06fe8816e64613756e50015530c  tests/test_ship_default_branch_528.py
- blob:f2338ca49e392d1f5a90d2902189b6e8a0415158  tests/test_ship_verhalten_824.py
- blob:c9b1873f86f626df05867c999f0842bd831b2d09  tests/test_vorlagen_klartext_597.py
- fp:e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855  scripts/ship.py
- fp:2a92fdc844726457c0dade9e0f0f35b1e474d3627eb80a3aea0888ed49cb5184  tests/test_auto_ship_525.py
- fp:405723bd764b2bb26616bfb4e0f7dd001bb853652fee76a289f316fbde1ed8b9  tests/test_default_branch_fallback_530.py
- fp:c4175a564cf249e09bc51549f2cff5823482b08f17f8dc3e79d4bc523061296a  tests/test_ship_default_branch_528.py
- fp:2b0d20c535c15317999fcab8c50e81a1da2c58e40ca5d5deb2025448e20574be  tests/test_ship_verhalten_824.py
- fp:29beefa49f5660cb2125aec6b36137316e61d5a2b3471a593b3418a92ba97bb5  tests/test_vorlagen_klartext_597.py

## Geprüfte Dateien

- sha256:1530bdea7af7411cb3bd07f8a8556342a217008c5be4c4b81bb59ac53e89b6cf  scripts/ship.py
- sha256:f8455c3558504c337678f04edcdaad8cc88077f2a12347573223b2272230d3fe  tests/test_auto_ship_525.py
- sha256:a5f1c30e8457bed93f5478773ab1692c4e1d1fc2f54b0a79ee46f595f3bed82b  tests/test_default_branch_fallback_530.py
- sha256:0b7bb9ab5f80aecddd6b4a59a98e07238a3b3e05b971fb131d2480702be48a26  tests/test_ship_default_branch_528.py
- sha256:7632999558012e1ecf9a12d9e3c206770f856a17513d44e6528c635563e2a897  tests/test_ship_verhalten_824.py
- sha256:fb90715330ac15758be7f448bc3291e241a771a7c243a73e74d66318a3db02ed  tests/test_vorlagen_klartext_597.py

## Prüfbasis

- base: 1ae05a5d5325783cacd01f682d617e26108726e4
- blob:46d5d7a3616e5ad82a0c0df10f632b81993c662e  scripts/ship.py
- blob:5b2c2732422967ce2a6165b7f921775faf353ee6  tests/test_auto_ship_525.py
- blob:f8512478ac398d748e755c83acd6211078cba7a4  tests/test_default_branch_fallback_530.py
- blob:ede59522497eb06fe8816e64613756e50015530c  tests/test_ship_default_branch_528.py
- blob:f2338ca49e392d1f5a90d2902189b6e8a0415158  tests/test_ship_verhalten_824.py
- blob:c9b1873f86f626df05867c999f0842bd831b2d09  tests/test_vorlagen_klartext_597.py
- fp:e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855  scripts/ship.py
- fp:2a92fdc844726457c0dade9e0f0f35b1e474d3627eb80a3aea0888ed49cb5184  tests/test_auto_ship_525.py
- fp:405723bd764b2bb26616bfb4e0f7dd001bb853652fee76a289f316fbde1ed8b9  tests/test_default_branch_fallback_530.py
- fp:c4175a564cf249e09bc51549f2cff5823482b08f17f8dc3e79d4bc523061296a  tests/test_ship_default_branch_528.py
- fp:2b0d20c535c15317999fcab8c50e81a1da2c58e40ca5d5deb2025448e20574be  tests/test_ship_verhalten_824.py
- fp:29beefa49f5660cb2125aec6b36137316e61d5a2b3471a593b3418a92ba97bb5  tests/test_vorlagen_klartext_597.py
