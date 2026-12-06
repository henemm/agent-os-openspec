# Adversary Dialog — fix-745-token-report-luecken
Spec: docs/specs/fast/fix-745-token-report-luecken.md
Datum: 2026-12-06 19:02

## Checkliste

- [x] Punkt 1 (AC-1): Hinweiszeile Basiswert + Docstring „nur Sitzungen dieses Rechners; Cloud-Sitzungen fehlen“ — PROVEN
- [x] Punkt 2 (AC-2): fremdes Repo (--repo X, --repo=X, -R X) liefert weder Marke noch Rückfall — PROVEN (LOW-Hinweis F001)
- [x] Punkt 3 (AC-3): --baseline ² → Exit 2 + Meldung, kein Traceback — PROVEN
- [x] Punkt 4 (AC-4): start|switch|find nur nach workflow.py / $WF / ${WF}; --issue unverändert — PROVEN
- [x] Punkt 5 (AC-5): Feld fallback + Zeile „Davon per Rückfall (gh issue view) zugeordnet: X %“ (Text und --md) — PROVEN
- [x] Version 4.43.1 → 4.43.2 (plugin.json, CLAUDE.md, README.md, CHANGELOG, Marker-Zeilen) — PROVEN
- [x] Nicht ändern: Bestandstests grün, collect()/collect_models() unverändert, collect_issues abwärtskompatibel, nur Stdlib, kein Netz, keine Befehlstexte in der Ausgabe — PROVEN

## Dialog

### Runde 1
**Adversary:** Ich glaube die Testbehauptung nicht und prüfe selbst. pytest tests/test_token_report.py: 35 passed. Danach Direktproben gegen `_command_issues`/`_own_segments`/`_GH_VIEW` (Probeskript p1.py):
- `cp -R a b; $WF start fix-12-x` → ['#12'] (das -R im ersten Segment vergiftet das zweite nicht); `cp -R a b && $WF start fix-12-x` → ['#12']
- `gh issue view 5 --repo=foo/bar` / `-R foo/bar` / `--repo foo/bar` → keine Marke, kein Rückfall
- `"$WF" find 9`, `$WF find 9`, `${WF} switch fix-15-y`, `python3 workflow.py find 12`, `python3 /x/workflow.py start fix-12-x`, `python3 workflow.py  start   'fix-12-x'`, `$WF  find  #14` → Marke
- `systemctl start nginx-2-foo`, `find 3 -name x`, `pytest -k 'find 3'`, `$WFX start fix-12-x`, `$WF_X start fix-12-x`, `$WF find 14.5` → keine Marke
- `$WF start fix-12 --issue 12 --repo x/y` → [] ; `$WF find 9 --repo x/y` → []
- `gh pr view 3 -R x/y; gh issue view 8` → Rückfall #8 (Segmentierung korrekt)
- `$WF start fix-12-x 2>&1 | tail` → ['#12'] (Split an & in 2>&1 schadet nicht)
- `python3 workflow.py claim --issue 33` → ['#33'] (--issue ohne Präfix unverändert)
- `_parse_baseline(" 12 , #13 ")` → [12, 13]; "²", "١٢", "", ",,", "-1" → None; "12,12" → [12]
- CLI: `--baseline ²` und `--baseline ١٢` → rc=2, stderr „--baseline erwartet Issue-Nummern…“, kein Traceback; `--baseline ' 12 , #13 ' --md` auf leerem Ordner → rc=0, Hinweiszeile vorhanden, „Issues ohne Messdaten: #12, #13“.
**Implementierer:** (keine Rückmeldung nötig; jeder Punkt ist durch eigene Proben des Adversary belegt)

### Runde 2
**Adversary:** Tiefer bei Punkt 5 und bei Regressionen. Eigener Datenbestand (p2.py): S1 nur `gh issue view 7` plus Subagent-Nachricht, S2 nur `gh issue view 9 -R x/y`, S3 `cp -R a b; $WF start fix-12-x`. collect_issues → #7 fallback=200 (Subagent-Tokens mitgezählt, gleicher Session-Schlüssel), #12 fallback=0, S2 → „nicht zuordenbar“. Mit `since` +3 min: #7 fallback=100, der Filter wirkt auch auf fallback. Report Text und --md: „Davon per Rückfall (gh issue view) zugeordnet: 20,0 %“ (200/1000), in --md durch Leerzeile von der Tabelle getrennt. Gesamt-Neu-Tokens 0: `_pct` liefert „0,0 %“. Echte Daten `--md --since 2026-11-20` → 13,4 % Rückfall, 21,5 % nicht zuordenbar, kein Absturz.
Regressionen: issue_index liefert weiter dict (Wrapper um _issue_index_full); außer der Testdatei keine Aufrufer von issue_index/collect_issues/_command_issues im Repo; collect()/collect_models() nicht im Diff; Imports nur Stdlib. Volle Suite im venv: 4668 passed, 1 skipped, 0 failed. Mit System-python3 scheitert test_arbeitszeit_628::test_fail_open_und_rueckfall (HOME umgebogen, pytest aus ~/.local fehlt); im venv grün, kein Bezug zu token_report. Versionen: plugin.json/CLAUDE.md/README.md 4.43.2, CHANGELOG [4.43.2], 19 Marker-Zeilen, sync_skills --check synchron.
Gegenangriff Punkt 2: Auch das eigene Repo mit explizitem `--repo henemm/agent-os-openspec` wird verworfen (12 solche Aufrufe in echten Protokollen). Messung mit Ausnahme für das eigene Repo: identisch (13,4 % / 21,5 %). Keine Wirkung, deshalb nur LOW (F001). Die angehängte Form `-Rfoo/bar` wird nicht erkannt; nicht in der Spec, LOW.
**Implementierer:** (keine Rückmeldung nötig)

## Findings

Finding:
  ID: F001
  Severity: LOW
  Category: edge_case
  Code reference: scripts/token_report.py:190
  Description: `_FOREIGN_REPO` verwirft jedes Segment mit `--repo`/`-R`, auch wenn es auf das eigene Repo zeigt; die angehängte Kurzform `-Rfoo/bar` wird nicht erkannt.
  Spec requirement: Punkt 2 / AC-2 — „Bash-Kommandos mit fremdem Repo (`--repo X`, `--repo=X`, `-R X`) liefern weder Marken noch Rückfall-Treffer“.
  Conflict: Wörtlich trifft es auch nicht-fremde Repos. An echten Daten seit 2026-11-20 ohne Wirkung (13,4 % in beiden Varianten).
  Remediation: Optional später Ausnahme für das eigene Repo und `-R(?=\S)`. Nicht nötig für dieses Issue.

## Confirmations

Confirmation:
  AC: AC-1
  Code reference: scripts/token_report.py:319
  Evidence: Basiswert-Abschnitt schreibt in Text und --md „Hinweis: nur Sitzungen dieses Rechners; Cloud-Sitzungen fehlen.“; Docstring-Absatz „Grundgesamtheit (#745)“ in scripts/token_report.py:25. Test test_baseline_cloud_hint_745 (tests/test_token_report.py:614).
  Status: CONFIRMED

Confirmation:
  AC: AC-2
  Code reference: scripts/token_report.py:204
  Evidence: `_own_segments` trennt an ; & | und Zeilenumbruch und verwirft Segmente mit `_FOREIGN_REPO`; Marken und `_GH_VIEW`-Rückfall (Zeile 245) laufen nur über eigene Segmente. Tests tests/test_token_report.py:539 und :553.
  Status: CONFIRMED

Confirmation:
  AC: AC-3
  Code reference: scripts/token_report.py:379
  Evidence: `p.isascii() and p.isdigit()`; CLI `--baseline ²` und `١٢` → rc=2, stderr-Meldung, kein Traceback. Test tests/test_token_report.py:559.
  Status: CONFIRMED

Confirmation:
  AC: AC-4
  Code reference: scripts/token_report.py:187
  Evidence: `_WF_PREFIX` vor `_WF_NAME`/`_FIND`; `_ISSUE_FLAG` unverändert. Test tests/test_token_report.py:568.
  Status: CONFIRMED

Confirmation:
  AC: AC-5
  Code reference: scripts/token_report.py:285
  Evidence: `fallback` = Neu-Tokens der Rückfall-Sitzungen (Zeile 250), inklusive Subagenten, unter Beachtung von since/until; Zeile „Davon per Rückfall (gh issue view) zugeordnet“ (Zeile 305–306) in Text und --md. Tests tests/test_token_report.py:584 und :603.
  Status: CONFIRMED

Confirmation:
  AC: Version 4.43.2
  Code reference: .claude-plugin/plugin.json:3
  Evidence: "version": "4.43.2"; CLAUDE.md:5 und README.md:5 auf 4.43.2; CHANGELOG.md:10 „## [4.43.2] - 2026-12-06“.
  Status: CONFIRMED
Code reference: CLAUDE.md:5
Code reference: README.md:5
Code reference: CHANGELOG.md:10
Code reference: tests/test_token_report.py:539
Code reference: skills/00-intake/SKILL.md:119
Code reference: skills/01-feature/SKILL.md:44
Code reference: skills/10-context/SKILL.md:55
Code reference: skills/20-analyse/SKILL.md:79
Code reference: skills/30-write-spec/SKILL.md:81
Code reference: skills/40-tdd-red/SKILL.md:64
Code reference: skills/50-implement/SKILL.md:148
Code reference: skills/60-validate/SKILL.md:152
Code reference: skills/70-deploy/SKILL.md:74
Code reference: skills/80-workflow/SKILL.md:87
Code reference: skills/81-add-artifact/SKILL.md:48
Code reference: skills/82-test/SKILL.md:53
Code reference: skills/83-user-story/SKILL.md:43
Code reference: skills/90-retro/SKILL.md:50
Code reference: skills/99-reset/SKILL.md:42
Code reference: .claude/commands/70-deploy.md:75
Code reference: .claude/commands/80-workflow.md:88
Code reference: .claude/commands/81-add-artifact.md:49
Code reference: .claude/commands/99-reset.md:43

Confirmation:
  AC: Was darf sich nicht ändern
  Code reference: scripts/token_report.py:223
  Evidence: issue_index gibt weiter dict zurück; collect()/collect_models() nicht im Diff; fallback abwärtskompatibel; nur Stdlib, kein Netz; keine Befehlstexte in der Ausgabe. Bestandstests grün (35/35), volle Suite im venv 4668 passed / 1 skipped.
  Status: CONFIRMED

## Herkunft der Vorbedingungen

kein Sprachprofil konfiguriert (`precondition_origins.default_lang`)

## Verdict

═══════════════════════════════════════
VERDICT: VERIFIED
═══════════════════════════════════════
The implementation withstood adversary testing.
Tests: 4668 passed, 0 failed, 1 übersprungen (volle Suite im venv); tests/test_token_report.py 35 passed
Edge cases: alle geprüft, keiner gebrochen (F001 LOW, ohne gemessene Wirkung)
Regressions: keine gefunden
Checklist: 7/7 points proven

## Geprüfte Dateien

- sha256:b33464243d38de221ea8a28072539d2d4481117592112829520f2248005daa2f  .claude-plugin/plugin.json
- sha256:cf52dd62309deb9f16a9b5a1422f9ae73f1ef8cd6217d4f9b09e22164f5da087  .claude/commands/70-deploy.md
- sha256:3010735daf6bef867e6a134b166dcac2cbb5190821a10e0be34a7b8db4a32e53  .claude/commands/80-workflow.md
- sha256:d7e278fcb9b43f831284f0c18eeb589866f966cce27ca972a8a22950116cf99b  .claude/commands/81-add-artifact.md
- sha256:311dfbd05b0ad11b6e79c17a4d5a46bbf7ded44351e2818681c4b7c83da18ed2  .claude/commands/99-reset.md
- sha256:b92ca466ecc5d1f7440a7aa9518212047f9f02c7db07f739e5872896b6aa605e  CHANGELOG.md
- sha256:2c47707ff892e3a2ec67dd62c201b0bf7a494919be00f1e574fca4b9d0d3c686  CLAUDE.md
- sha256:00548798a7d7ece06ffac6f420be72cb702493757d0def0af1bb2fca1b11a914  README.md
- sha256:a247cb4cda75829c23a0dc7c9746d349aac526b51cdc18b1dbd5aed8fd3aaf5f  scripts/token_report.py
- sha256:7341d5ac74590d2ea59f4ad18029e8ea321c6f89fdf073b0ef4119ad1ad9a960  skills/00-intake/SKILL.md
- sha256:038c1136e863eccb699e6800fbc61f90a5c233a2ba52b93ed87ea2fc1fc0ce82  skills/01-feature/SKILL.md
- sha256:d85e2f95670ee9248672f0a2c8326e1b38f99b70411f30b416aa5a485b14bd41  skills/10-context/SKILL.md
- sha256:9f49ff4a2b730ae8b23bd35d85629bfdc374db914ba63d8cb9e0e7701a25f72c  skills/20-analyse/SKILL.md
- sha256:442f5a6fc8f8a09d13bc168b47931180f86fad727278eb35431a7bc283c7339c  skills/30-write-spec/SKILL.md
- sha256:22e05a8707cb97ed796e4090d356d9a847fe234f9ff36a5409a84069afe500b0  skills/40-tdd-red/SKILL.md
- sha256:ab2ed1faf73927678e9875d1e70c2a3d501e058059ff82ca9c75eb79cc296846  skills/50-implement/SKILL.md
- sha256:8788b2893d419037e5df8b3c499a1dc9b747574edd3fd7ee3fe6cf334c6c00d4  skills/60-validate/SKILL.md
- sha256:539e4fc122bfe44e94050220ddb989834d27ed2cd0ef68a168c5deb17ca7095d  skills/70-deploy/SKILL.md
- sha256:fdc3ee6c25d337610c12724d95c92e2a891fd8c311096e9a8cc0eec909556836  skills/80-workflow/SKILL.md
- sha256:39f4d58e316e486502464be68c5c8d4f541d1064324e0c816af8e33d766b1b62  skills/81-add-artifact/SKILL.md
- sha256:e152350ce57e61e57590844bef2703bf39afbe13a3bad908e1636c860f616b0b  skills/82-test/SKILL.md
- sha256:0867e24c406d2404519db056b922ef4ca2c2f13218788945134516ab5d1987d5  skills/83-user-story/SKILL.md
- sha256:60476342fc43a67fd21b1d2d0c53c576a80d75beef09a2034739b9a53bcf156e  skills/90-retro/SKILL.md
- sha256:ba7a80fdf3adc61ca091c902467541eefc80a32d7fc3574e5a3feea0cd32e1e1  skills/99-reset/SKILL.md
- sha256:8685b1fccd46305ab2c2fd6a40751ea75cb5545807ef6bd3f739f5b755d7400d  tests/test_token_report.py

## Prüfbasis

- base: 46d6f4a8deccbea0b057790d154066417060ff19
- blob:6959766ef60a188aa87f403a6d2d217d570f5d63  .claude-plugin/plugin.json
- blob:4c1a7072ae314a343e292dc9684173c08654adef  .claude/commands/70-deploy.md
- blob:1e7075639b68003456e00afd073d06560edf3a44  .claude/commands/80-workflow.md
- blob:570c48cd2b1c410e106ce560e1456a076444bd10  .claude/commands/81-add-artifact.md
- blob:db9d39f9ff37761303a2ac9ff8641d1fb94fa219  .claude/commands/99-reset.md
- blob:5acc9ebf67531ccd386a9dbe0d0fa14c1ccb6bd7  CHANGELOG.md
- blob:524b1cacf87244240e9915abf9f28a2100d8a67f  CLAUDE.md
- blob:2048a63edd007ddac03c4d3dbbfe5ea3bdc75a71  README.md
- blob:24d8766cfc96d4e943f1500a6d11453d63dbbabc  scripts/token_report.py
- blob:d95e4cee145a1aba7d2e32ed5c2130f4f6d699b7  skills/00-intake/SKILL.md
- blob:5006c06eebc7f84e28f62d27b85f430d248e9a52  skills/01-feature/SKILL.md
- blob:60be9eb307aeae21ab9488eae4c5f10b0c2f8713  skills/10-context/SKILL.md
- blob:4a2eadd28c6e490958f5801016bc189586b1df24  skills/20-analyse/SKILL.md
- blob:4b408b64f99f7a18fc6b53a782fcf28c8cad564d  skills/30-write-spec/SKILL.md
- blob:fc00bdfec604e71b475b5b8ba3ca63924b37f980  skills/40-tdd-red/SKILL.md
- blob:28e8f94a3f98f8296683e7294e4359d440048e0e  skills/50-implement/SKILL.md
- blob:864173fd2738bb44d03f867fd8717763316bc8fd  skills/60-validate/SKILL.md
- blob:adf39cf11591e95f9ad19ad34007f0af6402154c  skills/70-deploy/SKILL.md
- blob:fcdd02ab294f6d86e36baf9c3b1e702aa3945c9f  skills/80-workflow/SKILL.md
- blob:99982cea83c255c3dc538fa8bed69dc727d3e6a3  skills/81-add-artifact/SKILL.md
- blob:ab28115c92f2b5d147f21412f6d9839c8288f853  skills/82-test/SKILL.md
- blob:44590aa7ed28f2f3528656c2f76d6626a2bf78a0  skills/83-user-story/SKILL.md
- blob:0e0e354d45f20ce256721b1fefa3fb5835cfebf7  skills/90-retro/SKILL.md
- blob:e11bce7f3afa444c52dcfac00eec4db89d300c98  skills/99-reset/SKILL.md
- blob:af4b9321638927d56890f566df1ff7c5d5105376  tests/test_token_report.py
- fp:76ab241c302abc9beb72a4b17c30a55e821ec955834fe85172a3f62d44ce3b09  .claude-plugin/plugin.json
- fp:8083c83faf376bbd40092bdef8ac975f405225c16c05e75430d636ac0d4630a6  .claude/commands/70-deploy.md
- fp:06fa75fa7f151e23d345e017afcb74194456f921bc86ea980065509499241ae0  .claude/commands/80-workflow.md
- fp:d14b70755f8b8426b48296618f2eaf48ec342a0899c42b0ddddbe78f3afa27b4  .claude/commands/81-add-artifact.md
- fp:fae826913c3ca6326af7946770421e04c88a28b7acd4250ef17ccd160763599b  .claude/commands/99-reset.md
- fp:42733908b64110a6963a6701b2bffbe6ec47db7fdc69a3cad3381cf709a7f5b2  CHANGELOG.md
- fp:f25919b0a231e606abba940a7b6a5deef2dea0c9071ea8b730a39feb982a0e40  CLAUDE.md
- fp:8a9d892d04f6f8e0691453b6b4b439f22274c04b0449e1243bbca7b87b8ebba7  README.md
- fp:49f93a89a43e9160fe7950466d9517fd18fdd8f0fcbc8981620f8edbee893a65  scripts/token_report.py
- fp:7463dd630d0477ea1403c701bde9c62a764b9161a62ed460f036a5b30ad5c9bf  skills/00-intake/SKILL.md
- fp:a7b8e560d05f34c722d926540bebf3e21352c7fd4c4879c4b3b1bdaa4df81e23  skills/01-feature/SKILL.md
- fp:b0cdc669b504ad02ccd258db20b5fa447962a75555c6a86bb5e9347a5d3e3c02  skills/10-context/SKILL.md
- fp:f2db635297f1314255bdbf20042d83152cb77aeac00e85e9b3975bb8139addbb  skills/20-analyse/SKILL.md
- fp:cde133a117864ae6cc514e13259e28e53ceffcbb3358f8048391064955cbb6fb  skills/30-write-spec/SKILL.md
- fp:798c133d3975464ca3509f636c62d6284e35dffc41b2b7d9df52c09da757697e  skills/40-tdd-red/SKILL.md
- fp:f489da0113590f0800f0b5913bc92b0049ff07f44332ee63b9b97c08fc94e766  skills/50-implement/SKILL.md
- fp:6301967b1fe2012fc0ee317672461eee41b667f3016d4b55acf0a50ba3626b3a  skills/60-validate/SKILL.md
- fp:8083c83faf376bbd40092bdef8ac975f405225c16c05e75430d636ac0d4630a6  skills/70-deploy/SKILL.md
- fp:06fa75fa7f151e23d345e017afcb74194456f921bc86ea980065509499241ae0  skills/80-workflow/SKILL.md
- fp:d14b70755f8b8426b48296618f2eaf48ec342a0899c42b0ddddbe78f3afa27b4  skills/81-add-artifact/SKILL.md
- fp:d0c4af19318ffab827bc8c19810f1b0b7b29074c2548a2bade1d545fe7746461  skills/82-test/SKILL.md
- fp:7930b2b970b25334c35fbeda7198eaa14c0d6c63db1f8a125a36c8c2a513af61  skills/83-user-story/SKILL.md
- fp:935b78854c08d99139591a984614dafc350c439bcc15c227493221e860e83aaf  skills/90-retro/SKILL.md
- fp:fae826913c3ca6326af7946770421e04c88a28b7acd4250ef17ccd160763599b  skills/99-reset/SKILL.md
- fp:d015bbe318edc36f5087c5726e921f613397673f8e4e1d95a3738abecc9c0bed  tests/test_token_report.py
