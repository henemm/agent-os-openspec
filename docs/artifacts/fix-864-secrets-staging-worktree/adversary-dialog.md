# Adversary Dialog — fix-864-secrets-staging-worktree
Spec: docs/specs/infra/fix-864-secrets-staging-worktree.md
Datum: 2026-12-09 13:45

## Checkliste
- [x] **AC-1:** Given eine Worktree-Sitzung mit `.claude/staging` im Worktree-Ordner / When ein Bash- oder Read-Zugriff auf `.env` geprüft wird / Then lassen beide Gates ihn durch.
- [x] **AC-2:** Given kein Marker im eigenen Arbeitsordner oder Haupt-Ordner und kein `OPENSPEC_ENV` (auch wenn ein fremder Worktree einen Marker hat) / When `.env` gelesen werden soll / Then bleibt der Zugriff gesperrt.
- [x] **AC-3:** Given Marker im Worktree / When Schlüssel oder Zugangsdateien aus `always_blocked` gelesen werden sollen / Then bleiben sie gesperrt.
- [x] **AC-4:** Given kein Staging / When ein Gate sperrt / Then nennt die Meldung nur wirksame Wege (Marker im Arbeitsordner der Sitzung; Variable nur vor Sitzungsstart) und nie `export OPENSPEC_ENV=staging`.
- [x] **AC-5:** Given Marker im Haupt-Ordner bzw. `OPENSPEC_ENV` in der Hook-Umgebung / When `.env` gelesen wird / Then lassen beide Gates es wie bisher durch; bestehende Secrets-Tests bleiben grün.

## Dialog

### Runde 1
**Adversary:** Tests und Reproduktion. tests/test_secrets_staging_worktree_864.py: 18 passed. Gezielter Lauf (bash_gate-, secrets-, gitignore-, setup-Tests, 353 Tests): alle gruen. Volle Suite seriell lief in 590 s nur bis ca. 52 Prozent (kein xdist installiert; test-run-output.txt enthaelt den Teillauf der 353 Tests). Im Teillauf der vollen Suite zwei Rote: test_arbeitszeit_628 (Umgebung: /usr/bin/python3 ohne pytest, unabhaengig vom Diff) und tests/test_heredoc_strip_357.py::test_commit_message_in_subst_ohne_fehlalarm[secrets_guard.py] (NEU ROT durch den Diff, siehe F001).
Eigene Reproduktion mit echtem Worktree-Paar und Hooks als Subprozess (Skript im Scratchpad): Marker im Worktree -> beide Gates Exit 0 (auch Prozess-CWD ausserhalb + Payload-cwd im Worktree); ohne Marker Exit 2; Marker in fremdem Worktree Exit 2; Marker nur in Unterordner Exit 2 (CWD Wurzel und Unterordner); haengender Symlink als Marker Exit 2; Payload-cwd nicht existent oder Zahl: kein Absturz, bleibt gesperrt; always_blocked (pem, Zugangsdatei) mit Marker Exit 2 in beiden Gates, Read pem Exit 2; Marker im Haupt-Ordner Exit 0 aus Haupt-Ordner und Worktree; OPENSPEC_ENV Exit 0 in beiden Gates; Read mit Marker (Payload-cwd) Exit 0.
**Implementierer:** (nicht anwesend, kein Einwand)

### Runde 2
**Adversary:** Gezielte Angriffe. (a) CLAUDE_PROJECT_DIR=Worktree mit Marker, CWD in fremdem Worktree oder ausserhalb: beide Gates Exit 0. Das ist Absicht der Spec (Impl. Punkt 3); die Variable setzt Claude Code, nicht das Modell; nach der Leitlinie Flow vor Abwehr kein Befund. (b) Payload-cwd auf fremden Worktree mit Marker oeffnet: Payload stammt vom Host, nur ueber Hook-Konfiguration selbst setzbar; kein realistisches Risiko, bash_gate tat das schon seit #384. (c) Marker im Worktree oeffnet auch Read auf .env im Haupt-Ordner: Staging ist projektweit, wie bisher beim Marker im Haupt-Ordner; kein Befund. (d) Ausnahmen in secrets_staging_active: _staging_marker_roots() wird innerhalb des try aufgerufen, Fehler fuehren zum OPENSPEC_ENV-Rueckfall, wirft nie. (e) adopt_payload_cwd-Nebenwirkung in secrets_guard: secrets_guard nutzt find_project_root nicht mehr (grep leer), Config-Pfad unberuehrt; keine Regression gefunden. (f) Meldungen: grep nach dem alten export-Hinweis in core/ leer; beide Gates nennen nur Marker und Variable vor Sitzungsstart. ABER: die neue Meldung des secrets_guard enthaelt das Wort .env nicht mehr; der bestehende Test erwartet es (F001).
**Implementierer:** (nicht anwesend)

## Befunde

Finding:
  ID: F001
  Severity: HIGH
  Category: regression
  Code reference: core/hooks/secrets_guard.py:164-166
  Description: Die Sperrmeldung fuer Bash lautet jetzt "Befehl wuerde sensible Datei ausgeben." plus SECRETS_STAGING_HINT; die alte Zeile mit dem Wort .env wurde entfernt, die neue Konstante nennt .env nirgends.
  Spec requirement: AC-5 — bestehende Secrets-Tests bleiben gruen
  Conflict: tests/test_heredoc_strip_357.py:201 (assert .env in bad.stderr) schlaegt fehl: pytest tests/test_heredoc_strip_357.py ergibt 1 failed, 83 passed; vor dem Diff gruen.
  Remediation: Meldung wieder mit .env nennen, z. B. Praefix "Fuer .env-Zugriff: " vor SECRETS_STAGING_HINT (Test 8 der Spec bleibt erfuellbar), oder den Test anpassen; danach volle Suite erneut laufen lassen.

Finding:
  ID: F002
  Severity: LOW
  Category: edge_case
  Code reference: core/hooks/hook_utils.py:1283-1297
  Description: Die volle Suite wurde von mir nicht vollstaendig geprueft (seriell, Zeitgrenze, Abbruch bei ca. 52 Prozent). Der Rest ist ungeprueft; ein Grep nach dem alten Meldungstext in tests/ fand nur die neue Testdatei.
  Spec requirement: AC-5
  Conflict: Nachweis unvollstaendig.
  Remediation: Hauptsitzung soll die volle Suite (mit xdist, -n 4) laufen lassen.

## Bestaetigungen

Confirmation:
  AC: AC-1
  Code reference: core/hooks/hook_utils.py:1300-1312
  Evidence: secrets_staging_active prueft den find_worktree_root-Marker; secrets_guard.py:142 adoptiert Payload-cwd, bash_gate.py:2461 ruft die Funktion; Reproduktion Exit 0 fuer Bash und Read, auch Prozess-CWD ausserhalb.
  Status: CONFIRMED

Confirmation:
  AC: AC-2
  Code reference: core/hooks/bash_gate.py:2461
  Evidence: Reproduktion: kein Marker, fremder Worktree-Marker, Marker nur im Unterordner, haengender Symlink: jeweils Exit 2 in beiden Gates.
  Status: CONFIRMED

Confirmation:
  AC: AC-3
  Code reference: core/hooks/secrets_guard.py:158-166
  Evidence: always-Pruefung steht vor der Staging-Pruefung; pem und Zugangsdatei mit Marker Exit 2 in beiden Gates, Read pem Exit 2.
  Status: CONFIRMED

Confirmation:
  AC: AC-4
  Code reference: core/hooks/hook_utils.py:1276-1281
  Evidence: SECRETS_STAGING_HINT ohne export-Hinweis; grep in core/ leer; ausgegebene Meldungen beider Gates geprueft.
  Status: CONFIRMED

Confirmation:
  AC: AC-5
  Code reference: setup.py:86
  Evidence: Marker im Haupt-Ordner und OPENSPEC_ENV Exit 0 in beiden Gates; setup.py und die eigene Ignore-Datei tragen den Marker. Aber durch F001 ist ein bestehender Test rot, AC-5 daher nur teilweise.
  Status: DISPROVEN

## Herkunft der Vorbedingungen

kein Sprachprofil konfiguriert (`precondition_origins.default_lang`)

## Verdict (Runde 1, ueberholt)

VERDICT: BROKEN
Finding F001: neue secrets_guard-Meldung enthaelt kein .env mehr; tests/test_heredoc_strip_357.py::test_commit_message_in_subst_ohne_fehlalarm[secrets_guard.py] ist rot.
  Severity: HIGH
  Evidence: core/hooks/secrets_guard.py:164-166, tests/test_heredoc_strip_357.py:201
  Reproduction: python3 -m pytest tests/test_heredoc_strip_357.py

## Runde 2

Pruefung der Korrektur zu F001. Tests: tests/test_heredoc_strip_357.py, tests/test_secrets_staging_worktree_864.py und alle Secrets-Tests: 172 passed. Volle Suite (venv, xdist): 1 failed, 5037 passed, 1 skipped, 2 xfailed; Ausgabe test-run-output.txt.

Confirmation:
  AC: F001-Korrektur
  Code reference: core/hooks/secrets_guard.py:166
  Evidence: Meldungen Z. 166 und 177 beginnen wieder mit dem dotenv-Hinweistext vor SECRETS_STAGING_HINT; test_heredoc_strip_357 gruen.
  Status: CONFIRMED

Confirmation:
  AC: AC-4
  Code reference: core/hooks/hook_utils.py:1276
  Evidence: grep nach dem export-Befehl fuer OPENSPEC_ENV in core/ leer; SECRETS_STAGING_HINT sagt, OPENSPEC_ENV wirke nur wenn vor Sitzungsstart gesetzt.
  Status: CONFIRMED

Confirmation:
  AC: AC-5
  Code reference: core/hooks/bash_gate.py:2461
  Evidence: bash_gate nutzt secrets_staging_active() und denselben Hinweis; keine Regression in der Suite.
  Status: CONFIRMED

Confirmation:
  AC: AC-5 Ignore-Eintrag
  Code reference: setup.py:86
  Evidence: .claude/staging steht in GITIGNORE_RUNTIME_ENTRIES und in der .gitignore.
  Status: CONFIRMED

Randfaelle: secrets_staging_active faengt Ausnahmen und faellt auf OPENSPEC_ENV zurueck (hook_utils.py:1303-1310); always_blocked-Dateien bleiben im Staging gesperrt (secrets_guard.py:158-162).

test_arbeitszeit_628::test_fail_open_und_rueckfall: der Test startet sys.executable -m pytest (tests/test_arbeitszeit_628.py:759); dieser Interpreter hat kein pytest ("No module named pytest", auch mit /usr/bin/python3 reproduziert). Keine geaenderte Datei beteiligt; Umgebungsproblem, plausibel und unabhaengig vom Fix.

## Herkunft der Vorbedingungen

kein Sprachprofil konfiguriert (`precondition_origins.default_lang`)

## Verdict

VERDICT: VERIFIED

## Geprüfte Dateien

- sha256:e0aac765c8d257ed8030179e41780031ea37dd1910f062a77c42f6c306a08e84  core/hooks/bash_gate.py
- sha256:15f0064ccd98a20957ab88932cdd8f411b8ae6cfaab3b1a9bf70b55ac5df28a3  core/hooks/hook_utils.py
- sha256:263546f08f857b9f92ebc64472664b965640d5e7cca673fb20a9ecbeb6182f08  core/hooks/secrets_guard.py
- sha256:6ec418b46823ccd166607e0ed62b7ae38fd692976853539b78fd5071675624bf  setup.py

## Prüfbasis

- base: 3d79290d370f9e33dfb531c959ad316bb124779f
- blob:c4d8e4fa6b90fd2996cf037d72d5ab5d35b96e39  core/hooks/bash_gate.py
- blob:5da168c1ea9cc975cf10f8ea100cbafd6e17e696  core/hooks/hook_utils.py
- blob:abe4f3916ff62cce000eb3cc0f6ca9d7a60e550c  core/hooks/secrets_guard.py
- blob:c5a02915f69fbce54a122504d9bfcdb38dad6f51  setup.py
- fp:ab59d52135c8c1ff33501c5a96d6b42352a2bf46b1ac3676a305b3bc47165707  core/hooks/bash_gate.py
- fp:7533b23d90732a37f5df275d2327a565b7b03aeb9164622f63a15fd1bf48cd37  core/hooks/hook_utils.py
- fp:4bf9e588385580a8d7db514ed9745ae492e87dad606f03a6f7015b71bb75ed8e  core/hooks/secrets_guard.py
- fp:cc6d07cfe829b3daf0c492a2364259de022c30b60ee816019c9e0bac13026fa0  setup.py

## Geprüfte Dateien

- sha256:e0aac765c8d257ed8030179e41780031ea37dd1910f062a77c42f6c306a08e84  core/hooks/bash_gate.py
- sha256:15f0064ccd98a20957ab88932cdd8f411b8ae6cfaab3b1a9bf70b55ac5df28a3  core/hooks/hook_utils.py
- sha256:263546f08f857b9f92ebc64472664b965640d5e7cca673fb20a9ecbeb6182f08  core/hooks/secrets_guard.py
- sha256:6ec418b46823ccd166607e0ed62b7ae38fd692976853539b78fd5071675624bf  setup.py

## Prüfbasis

- base: 3d79290d370f9e33dfb531c959ad316bb124779f
- blob:c4d8e4fa6b90fd2996cf037d72d5ab5d35b96e39  core/hooks/bash_gate.py
- blob:5da168c1ea9cc975cf10f8ea100cbafd6e17e696  core/hooks/hook_utils.py
- blob:abe4f3916ff62cce000eb3cc0f6ca9d7a60e550c  core/hooks/secrets_guard.py
- blob:c5a02915f69fbce54a122504d9bfcdb38dad6f51  setup.py
- fp:ab59d52135c8c1ff33501c5a96d6b42352a2bf46b1ac3676a305b3bc47165707  core/hooks/bash_gate.py
- fp:7533b23d90732a37f5df275d2327a565b7b03aeb9164622f63a15fd1bf48cd37  core/hooks/hook_utils.py
- fp:4bf9e588385580a8d7db514ed9745ae492e87dad606f03a6f7015b71bb75ed8e  core/hooks/secrets_guard.py
- fp:cc6d07cfe829b3daf0c492a2364259de022c30b60ee816019c9e0bac13026fa0  setup.py
