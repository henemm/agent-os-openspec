# Adversary Dialog — wortlaut-tests-verhalten
Spec: docs/specs/fast/wortlaut-tests-verhalten.md
Datum: 2026-12-08 15:24

## Checkliste
- [x] **AC-1:** Kein Test unter `tests/` (außer #818-Datei) prüft mehr einen festen CHANGELOG-Versionsabschnitt, den `[Unreleased]`-Anker, einen `### Added`-Unterabschnitt oder einen `- **#NNN`-Zeilenanfang; Nachweis: `grep` auf diese Muster in `tests/` leer (außer Helfer-Selbsttest und Fixture-Daten). — PROVEN
- [x] **AC-2:** Kein Einzeltest prüft mehr eine Versions-Untergrenze oder die `**Version**:`-Zeile; das tun nur noch `tests/test_readme_version_195.py` und `scripts/release_check.py`. — PROVEN
- [x] **AC-3:** Neuer zentraler Test: oberster CHANGELOG-Abschnitt == plugin.json-Version. — PROVEN
- [x] **AC-4:** Robustheitsprobe: die umgestellten A-Tests laufen grün gegen eine CHANGELOG-Kopie mit umbenannten Versionsüberschriften und ohne `[Unreleased]`. — PROVEN
- [x] **AC-5:** Jede umgestellte Datei prüft weiter, dass ihr Issue im CHANGELOG steht (ggf. mit tragenden Stichwörtern); kein Test ohne Ersatz gelöscht. — PROVEN (mit F001/F002 als Hinweis)
- [x] **AC-6:** Bewusst behaltene Wortlaut-Tests tragen den Kommentar `# Wortlaut bewusst festgeschrieben (#817)`. — PROVEN
- [x] **AC-7:** Bestandsliste liegt im Repo; Folge-Issues für Kategorie C sind angelegt und im Epic #734 verlinkt. — PROVEN
- [x] **AC-8:** Volle Suite grün mit `pytest -n 4`. — PROVEN

## Dialog

### Runde 1
**Adversary:** Statische Prüfung. (1) Eigener, breiterer Grep als die Probe (auch escapte Regex-Formen `\[4\.`, f-Strings `## [{...}]`, `Unreleased`, `### Added`, `- **#`) über alle `tests/*.py` außer Helfer/Selbsttest/#818/release_check-Unit-Tests: nur Fixture-Literale (test_cloud_agents_577.py:287, test_release_tested_proof_633.py:519), Docstrings und #817-Kommentare. (2) Versions-Untergrenzen: `>= (4`, `minor >=`, `"4.x.y"`, `**Version**` außerhalb 195: nur Fixture-Daten (plugin_refresh, herdr-Tokens, release-Kopien). Echte plugin.json-Lesungen in Nicht-B-Dateien (328, 476, 493, 740-Banner, session_banner, skills_sync) prüfen Verhalten mit dynamischer Version, keine Untergrenze. (3) Gelöschte `def test_`: alle 8 entfernten Versions-Tests haben Ersatz (`test_changelog_mentions_*`), `test_version_is_minor_bump` (795) war reine Minor-Untergrenze `major == 4 and minor >= 47` → ersetzt durch zentrale Gleichheit in test_readme_version_195.py; `test_changelog_names_795` prüft #795 weiter. (4) Scope: `git diff --stat -- core scripts hooks modules` leer; #818-Datei und conftest.py: 0 Diff-Zeilen; `.claude/commands`/`skills` nur Versionsmarker 4.48.7→4.48.8 (Generat). (5) Inhaltsverluste: Ich habe jedes gestrichene Stichwort gegen den echten CHANGELOG mit dem Helfer geprüft. 333: `fast_track.require_tdd` steht nicht in einem Eintrag mit #333 (Überschriften-Absatz und Listenpunkte sind getrennte Einträge) → unerfüllbar mit Helfer-Semantik; Negativprüfung „bis A2 weiter“ (namensgebend) entfallen, obwohl ankerfrei möglich → F001. 409: `24` und `tests/` wären erfüllbar, fallen trotzdem weg → F002. 259 `required-files`/`base_commit`, 663 `auto-clear`, 740 `795`: unerfüllbar (nicht im #-Eintrag), Bestandsliste begründet.
**Implementierer:** (Belege aus Bestandsliste docs/tests/wortlaut-inventar-817.md Z. 10/16/44/106/139): Entscheidung „umstellen: #NNN irgendwo“ ist je Zeile dokumentiert; 333 mit Hinweis „Rezept/Rückfall ggf. als Verhalten von workflow.py testen“. AC-5 verlangt Stichwörter nur „ggf.“.

### Runde 2
**Adversary:** Dynamische Prüfung. (a) Gezielter Lauf `test_changelog_helper_817.py test_wortlaut_proben_817.py test_readme_version_195.py test_release_check_93.py -n 4`: 63 passed, keine Skips (AC-3-Test läuft, weil `[Unreleased]` leer → latest_changelog_version = 4.48.8 == plugin.json). Darin AC-4-Unterlauf grün. (b) Beweiskraft AC-4: alle 34 A-Dateien importieren den Helfer; kein A-Test liest CHANGELOG.md anders (eigener Grep nach jeder `CHANGELOG`-Nennung, nicht nur `REPO_ROOT / "CHANGELOG.md"`); Helfer liest Env zur Laufzeit (tests/_changelog.py:22) → Unterlauf beweist wirklich die Unabhängigkeit. Einzige Helfer-Nutzerin außerhalb A_FILES: test_ci_nachweis_444.py (B, prüfte nie Anker). (c) Versionsprobe selbst gefahren (Spec-Schritt 2 / Test Plan 4, im Code nur durch Grep ersetzt): `git archive HEAD` in Scratch-Kopie, plugin.json → 5.0.0, A+B-Dateien + 195: 15 failed — 4 zentrale in 195 plus 11 Skill-/Alias-Sync-Tests in Einzeldateien. Nach `sync_skills.py` noch 1 (Alias-Drift in test_commands_slim_740). Ursache: Generate tragen den Versionsmarker; ein echter Release regeneriert sie (dieser PR tut das auch). Kein Einzeltest prüft eine Versionsnummer → F003 nur LOW. (d) Helfer-Grenzfälle: `#12` vs `#123` durch `(?!\d)` sicher (Selbsttest + Probe); ohne Lookbehind träfe `fremdrepo#509` (heute kein solcher Treffer für die 34 Nummern) und #333 wird auch über den #379-Eintrag („Rezept aus #333“, eingerückter Unterpunkt) gefunden → F004 LOW, Spec erlaubt „irgendwo“. (e) AC-7: `gh issue view 734` listet #823–#828; alle sechs OPEN mit Titel „(Folge aus #817)“; Bestandsliste Z. 240–245 verlinkt dieselben. (f) AC-6: 13 Kommentare, alle exakt `# Wortlaut bewusst festgeschrieben (#817): <Grund>` (Gegen-Grep 0 Abweichungen), 12 „behalten“-Zeilen der Bestandsliste abgedeckt (195 trägt zwei). (g) Version: plugin.json, CLAUDE.md, README 4.48.8; release_check OK bei Version/README/CLAUDE.md/Skills/Cloud (FAIL nur Branch/Arbeitsbaum/Abgleich/Tests-im-System-Python, umgebungsbedingt). (h) AC-8: test-run-full.txt „4900 passed, 2 skipped“, Lauf 15:24 auf HEAD-Stand.
**Implementierer:** Keine Gegenrede nötig; F001 ist mit einer Zeile behebbar, aber durch die dokumentierte Entscheidung gedeckt.

## Findings

Finding:
  ID: F001
  Severity: MEDIUM
  Category: spec_violation
  Code reference: tests/test_bug_typ_entfernt_333.py:291
  Description: `test_changelog_replaces_a1_sentence` prüft nur noch `assert_changelog_mentions(333)`. Vorher: Rezept `set-field workflow_type feature-fast`, Rückfall `fast_track.require_tdd` und Negativprüfung „bis A2 weiter“ nicht enthalten (namensgebend).
  Spec requirement: Spec „Was ändert sich“ — fachliche Stichwörter, die die Aussage tragen (Migrationshinweis), bleiben als tokens; AC-5 „ggf. mit tragenden Stichwörtern“.
  Conflict: Testname verspricht „replaces a1 sentence“, prüft es nicht mehr; die Negativprüfung wäre ankerfrei möglich (`"bis A2 weiter" not in changelog_text()`, heute 0 Treffer). Bestandsliste Z. 44 begründet den Verzicht, daher nicht blockierend.
  Remediation: Negativprüfung über `changelog_text()` wieder aufnehmen und/oder Test umbenennen; Rezept ggf. als workflow.py-Verhalten testen (Folge-Issue).

Finding:
  ID: F002
  Severity: LOW
  Category: edge_case
  Code reference: tests/test_always_allowed_worktree_409.py:403
  Description: Behält `worktree`, `erstmals`; streicht `24` (24-h-Artefaktgrenze) und `tests/`, obwohl beide mit dem Helfer erfüllbar sind (geprüft: assert_changelog_mentions(409, "worktree","erstmals","24","tests/") grün).
  Spec requirement: AC-5 — tragende Stichwörter ggf. behalten.
  Conflict: Unnötige Ausdünnung; Bestandsliste Z. 16 entscheidet „nur #409“, Umsetzung liegt dazwischen.
  Remediation: Optional `"tests/"` wieder aufnehmen.

Finding:
  ID: F003
  Severity: LOW
  Category: spec_violation
  Code reference: tests/test_wortlaut_proben_817.py:10
  Description: Test Plan 4 (Versionsprobe-Unterlauf mit `OPENSPEC_TEST_PLUGIN_JSON` = 5.0.0) ist durch den AC-2-Grep ersetzt; `plugin_version()` (tests/_changelog.py:35) wird außer im Selbsttest nirgends genutzt. Manuell nachgefahren: bei 5.0.0 brechen neben den 4 zentralen Tests 11 Skill-/Alias-Sync-Tests in Einzeldateien, weil Generate den Versionsmarker tragen; nach Regenerieren bleibt keiner mit Versionsbezug.
  Spec requirement: Test Plan 4 / Manueller Schritt 2.
  Conflict: Abweichung ist im Modul-Docstring begründet; Verhalten ist korrekt, Wortlaut der Spec („nur zentrale Tests schlagen an“) gilt nur bei regenerierten Generaten.
  Remediation: Keine Pflicht; ggf. toten Helfer `plugin_version` entfernen.

Finding:
  ID: F004
  Severity: LOW
  Category: edge_case
  Code reference: tests/_changelog.py:66
  Description: `#{n}(?!\d)` ohne Lookbehind: `fremdrepo#509` oder eine Erwähnung in fremdem Eintrag (z. B. „Rezept aus #333“ im #379-Eintrag, CHANGELOG.md:1253) erfüllt die Prüfung.
  Spec requirement: Spec — `#<issue>` steht irgendwo im CHANGELOG.
  Conflict: Durch Spec gedeckt; heute für keine der 34 Nummern ein Fremdrepo-Treffer.
  Remediation: Optional `(?<![\w/-])` voranstellen.

## Confirmations

Confirmation:
  AC: AC-1
  Code reference: tests/test_wortlaut_proben_817.py:143
  Evidence: Statischer Grep-Test grün; zusätzlicher eigener breiter Grep (escapte Regex, f-Strings) findet nur Fixture-Literale/Docstrings.
  Status: CONFIRMED

Confirmation:
  AC: AC-2
  Code reference: tests/test_wortlaut_proben_817.py:154
  Evidence: Grep über B-Dateien grün; eigener Grep über alle tests/ findet Untergrenzen nur in Fixture-Daten; alle **Version**-Prüfungen nur in tests/test_readme_version_195.py:75/84.
  Status: CONFIRMED

Confirmation:
  AC: AC-3
  Code reference: tests/test_readme_version_195.py:150
  Evidence: Neuer Test vergleicht release_check.latest_changelog_version mit plugin.json; lief ohne Skip (4.48.8 == 4.48.8); bricht in der 5.0.0-Probe korrekt.
  Status: CONFIRMED

Confirmation:
  AC: AC-4
  Code reference: tests/test_wortlaut_proben_817.py:201
  Evidence: Unterlauf aller 34 A-Dateien gegen umbenannte Kopie grün; Helfer liest Env zur Laufzeit (tests/_changelog.py:22); kein A-Test liest CHANGELOG.md an ihm vorbei (tests/test_wortlaut_proben_817.py:163 plus eigener Grep).
  Status: CONFIRMED

Confirmation:
  AC: AC-5
  Code reference: tests/test_validate_slim_795.py:165
  Evidence: Jede der 34 A-Dateien ruft assert_changelog_mentions(<Issue>); entfernte Tests sind reine Versions-/Abschnittstests mit Ersatz (z. B. tests/test_fix_756_kette.py:774, tests/test_feat_739_uebergabe_datei.py:834 prüft #739 und die zwei config-Schlüssel); Stichwörter bleiben bei 259 (tests/test_adversary_coverage_gate_259.py:921), 663 (tests/test_rueckbau_autoclear_663.py:565), 409, 422, 425, 522, 591.
  Status: CONFIRMED

Confirmation:
  AC: AC-6
  Code reference: tests/test_endzustand_550.py:312
  Evidence: 13 Kommentare im exakten Wortlaut mit Grund, decken alle 12 „behalten“-Zeilen der Bestandsliste.
  Status: CONFIRMED

Confirmation:
  AC: AC-7
  Code reference: docs/tests/wortlaut-inventar-817.md:240
  Evidence: Bestandsliste (377 Zeilen) im Repo; #823–#828 OPEN, „(Folge aus #817)“, im Epic #734 gelistet.
  Status: CONFIRMED

Confirmation:
  AC: AC-8
  Code reference: tests/_changelog.py:64
  Evidence: docs/artifacts/wortlaut-tests-verhalten/test-run-full.txt: 4900 passed, 2 skipped, 0 failed (-n 4); eigener gezielter Lauf 63 passed.
  Status: CONFIRMED

## Herkunft der Vorbedingungen

kein Sprachprofil konfiguriert (`precondition_origins.default_lang`)

## Verdict

═══════════════════════════════════════
VERDICT: VERIFIED
═══════════════════════════════════════
The implementation withstood adversary testing.
Tests: 4900 passed, 0 failed, 2 übersprungen (volle Suite); gezielt 63 passed
Edge cases: Helfer-Grenzfälle, Robustheitsprobe, Versionsprobe 5.0.0 nachgefahren; nur MEDIUM/LOW-Hinweise (F001–F004)
Regressions: None found (kein App-/Hook-Code geändert, #818-Datei und conftest unberührt)
Checklist: 8/8 points proven

## Geprüfte Dateien

- sha256:6627a4e747bf78df50093376a5d48d6be89355d4bd8fdde0829545a910f868e3  docs/tests/wortlaut-inventar-817.md
- sha256:0b4b243e5c2e6a1a5496d951a486b7c8dd2e0285fa1ac99211f79ff7dd270b17  tests/_changelog.py
- sha256:c70468237c467c760384fc18e11679a03118722b5ee69231b034656571645ae3  tests/test_always_allowed_worktree_409.py
- sha256:cbb654ce8f97e67661f48939da6d83af06c967e2a97804f3818c052fefe84c69  tests/test_bug_typ_entfernt_333.py
- sha256:92796b6490f01ddb066f0274f68b6511fcd8e8954100d1e53ac91ff97475dfc9  tests/test_endzustand_550.py
- sha256:96c215a39eb7a30f344140324b9c5a493e6647c6fae7b5639ab3869a59bbe0da  tests/test_readme_version_195.py
- sha256:e4b83d42d1f89e2a50143c7adf917161019bc0a0fcfa334c9f4d920f625b3116  tests/test_validate_slim_795.py
- sha256:e6008301d48b477f7bf99cc1b2dea6be70af7b1929c371063794f7f238c86840  tests/test_wortlaut_proben_817.py

## Prüfbasis

- base: 58df16832721280554f0d2e0dadf99a5139dec71
- blob:39095494c8e77a05bed42a5b3b0993da4d128089  docs/tests/wortlaut-inventar-817.md
- blob:92ec9c52ed6e5b8511179134606cfe385eb21e05  tests/_changelog.py
- blob:26d7a0384eb907a4afee5f6996765bf2a831e2ff  tests/test_always_allowed_worktree_409.py
- blob:8212ae7b229a640883819eace6aed61ad74edaef  tests/test_bug_typ_entfernt_333.py
- blob:4910e94fe67f62f9f6b509953501869ab6eb7ccf  tests/test_endzustand_550.py
- blob:bb56efcb4e966b62f1bc0ab5597f479e6e7f1142  tests/test_readme_version_195.py
- blob:7e9b9f1c7875031561fda4482b729df53093a7bc  tests/test_validate_slim_795.py
- blob:ca803cf66cb624a1ada6dfce4ba2c04ecf9dde10  tests/test_wortlaut_proben_817.py
- fp:ea13268d6f53e62e46d54dc185adc113961960f09a251acdb87aa978acc14a84  docs/tests/wortlaut-inventar-817.md
- fp:9f29f15815238e539e31253b54dac59f7166abdfbac04b42a34d888d2c3c5a0b  tests/_changelog.py
- fp:8ee53ffaa30b07aae0cbed3d0510c33787e1b3bd7a0c939f13a241c4e1478ecb  tests/test_always_allowed_worktree_409.py
- fp:19c4053bc54fc5c6d6a74c88931b1974b56deab0ac6bc9a894b5e6eb62f2adb0  tests/test_bug_typ_entfernt_333.py
- fp:783f8007e5ccf00470d38a32894b627669157df3066bfa775fa77990c72637d9  tests/test_endzustand_550.py
- fp:f7821f5a9f42430dbf6e6b7e05686b5c8a5a0a8b5dda2800f337ec2b8795762d  tests/test_readme_version_195.py
- fp:2114a8e44421e81a93bdcd19cd5c31adc2d29c52fd3fd688f55e1128896b82dc  tests/test_validate_slim_795.py
- fp:220b731e8aa2cdd17cb6bd6859ea14bc90a2bd10c779f65d8f52a98d4daa1c78  tests/test_wortlaut_proben_817.py

## Geprüfte Dateien

- sha256:6627a4e747bf78df50093376a5d48d6be89355d4bd8fdde0829545a910f868e3  docs/tests/wortlaut-inventar-817.md
- sha256:0b4b243e5c2e6a1a5496d951a486b7c8dd2e0285fa1ac99211f79ff7dd270b17  tests/_changelog.py
- sha256:c70468237c467c760384fc18e11679a03118722b5ee69231b034656571645ae3  tests/test_always_allowed_worktree_409.py
- sha256:cbb654ce8f97e67661f48939da6d83af06c967e2a97804f3818c052fefe84c69  tests/test_bug_typ_entfernt_333.py
- sha256:92796b6490f01ddb066f0274f68b6511fcd8e8954100d1e53ac91ff97475dfc9  tests/test_endzustand_550.py
- sha256:96c215a39eb7a30f344140324b9c5a493e6647c6fae7b5639ab3869a59bbe0da  tests/test_readme_version_195.py
- sha256:e4b83d42d1f89e2a50143c7adf917161019bc0a0fcfa334c9f4d920f625b3116  tests/test_validate_slim_795.py
- sha256:e6008301d48b477f7bf99cc1b2dea6be70af7b1929c371063794f7f238c86840  tests/test_wortlaut_proben_817.py

## Prüfbasis

- base: 58df16832721280554f0d2e0dadf99a5139dec71
- blob:39095494c8e77a05bed42a5b3b0993da4d128089  docs/tests/wortlaut-inventar-817.md
- blob:92ec9c52ed6e5b8511179134606cfe385eb21e05  tests/_changelog.py
- blob:26d7a0384eb907a4afee5f6996765bf2a831e2ff  tests/test_always_allowed_worktree_409.py
- blob:8212ae7b229a640883819eace6aed61ad74edaef  tests/test_bug_typ_entfernt_333.py
- blob:4910e94fe67f62f9f6b509953501869ab6eb7ccf  tests/test_endzustand_550.py
- blob:bb56efcb4e966b62f1bc0ab5597f479e6e7f1142  tests/test_readme_version_195.py
- blob:7e9b9f1c7875031561fda4482b729df53093a7bc  tests/test_validate_slim_795.py
- blob:ca803cf66cb624a1ada6dfce4ba2c04ecf9dde10  tests/test_wortlaut_proben_817.py
- fp:ea13268d6f53e62e46d54dc185adc113961960f09a251acdb87aa978acc14a84  docs/tests/wortlaut-inventar-817.md
- fp:9f29f15815238e539e31253b54dac59f7166abdfbac04b42a34d888d2c3c5a0b  tests/_changelog.py
- fp:8ee53ffaa30b07aae0cbed3d0510c33787e1b3bd7a0c939f13a241c4e1478ecb  tests/test_always_allowed_worktree_409.py
- fp:19c4053bc54fc5c6d6a74c88931b1974b56deab0ac6bc9a894b5e6eb62f2adb0  tests/test_bug_typ_entfernt_333.py
- fp:783f8007e5ccf00470d38a32894b627669157df3066bfa775fa77990c72637d9  tests/test_endzustand_550.py
- fp:f7821f5a9f42430dbf6e6b7e05686b5c8a5a0a8b5dda2800f337ec2b8795762d  tests/test_readme_version_195.py
- fp:2114a8e44421e81a93bdcd19cd5c31adc2d29c52fd3fd688f55e1128896b82dc  tests/test_validate_slim_795.py
- fp:220b731e8aa2cdd17cb6bd6859ea14bc90a2bd10c779f65d8f52a98d4daa1c78  tests/test_wortlaut_proben_817.py
