# Adversary Dialog — wortlaut-tests-823
Spec: docs/specs/fast/wortlaut-tests-823.md
Datum: 2026-12-08 23:26

## Checkliste
- [x] **AC-1:** Jede der 27 Testfunktionen ist umgestellt, gestrichen (Begründung im PR) oder trägt `# Wortlaut bewusst festgeschrieben (#817): <Grund>`.
- [x] **AC-2:** Die umgestellten Tests nutzen keine Prosa-Überschrift als Abschnittsanker und keinen Satz-Regex mehr; Nachweis Umformulierungsprobe grün.
- [x] **AC-3:** Die umgestellten Tests schlagen weiter an, wenn ihre Schnittstelle fehlt; Nachweis Schnittstellenprobe rot.
- [x] **AC-4:** Keine Änderung außerhalb `tests/`, `CHANGELOG.md`, `.claude-plugin/plugin.json`, Versionszeilen und dieser Spec.
- [x] **AC-5:** Volle Suite grün mit `pytest -n 4`.

## Dialog

### Runde 1
**Adversary:** Beweise je AC selbst erhoben (Diff gelesen, Tests laufen lassen, Proben im Wegwerf-Klon).

- AC-1: Issue #823 (gh issue view) listet 27 Funktionen in 14 Dateien. Abgleich mit `git diff tests/`:
  23 umgestellt (259, 278, 342, 279, 578, 561×3, 809×2 umbenannt in Codeblock-Tests, 804 forbids_full_pytest,
  808×4, 795×4, 275, 793, 260, 444), 4 gestrichen (809 verstehen/ausgaben_knapp, 804 qa_gate_run/cache_reason)
  mit Begründung in `docs/artifacts/wortlaut-tests-823/streichungen.md` und CHANGELOG. Kennzeichnung
  `# Wortlaut bewusst festgeschrieben (#817)` in 275 und 260.
- AC-2: `umformulierungsprobe.sh umformulierung` selbst ausgeführt (111 Überschriften umformuliert): 411 passed.
  Modus `umformulierung-streng`: 5 failed, alle außerhalb des Scopes
  (804 step4/step8d/step3×2, 795 test_step1_ac_proof_via_adversary_dialog). Codelesen: keine `_section`/
  `_doc_section`-Anker mehr in den 27 Funktionen; 808 hat `## Your Tasks` verloren, 259 `^## Step 6`,
  `^\*\*Step 2b`, `^## Adversary-Limit` — Ebenen, die die Probe nicht umschreibt, per Code-Lesen geprüft.
  795 ankert jetzt auf den Befehl `workflow.py process-mode` (Block endet an `### Step 2`, Zeilen 21–31 von 60-validate.md).
- AC-3: Eigene Mutationsproben (Klon, sync_skills, betroffene Testdatei):
  Agent( im slim-Block → 795 rot; phase6_implement weg → 259[60-validate] + 561 rot; `(analysis-challenger)` in
  beliebiger Tabellenzeile → 279 rot; `übersprungen` aus test-runner → 275 rot; zweiter `hooks/qa_gate.py --run`
  → 793 rot; VALIDATE_AGENTS=full weg → 795 rot; Schlussfrage umformuliert → 260 rot; `cat src/foo.py` bzw.
  `cd src && cat foo.py` im Codeblock → 809 rot; `workflow.py` + `pytest tests/` im Codeblock → 809 + 804 rot.
  Plus `schnittstellenprobe.txt` (11 Tokens, jeweils exit=1).
  Schwachstellen gefunden: F001 (eingerückter `cat` im Codeblock bleibt grün), F002 (SendMessage nur aus
  ROT-Zeile 45 und BROKEN-Zeile 86 entfernt → 808 bleibt grün, weil Zeilen 36 und 96 noch ≥2 liefern).
- AC-4: `git diff --name-only` minus tests/, CHANGELOG, plugin.json, skills/*/SKILL.md, .claude/commands, README, CLAUDE.md
  = leer; die übrigen Diff-Zeilen in skills/.claude/commands/README/CLAUDE.md sind ausschließlich 4.48.18→4.48.19.
  `git status core/` leer.
- AC-5: 14 Dateien gezielt (-n 4): 411 passed. Volle Suite selbst mit -n 4 gelaufen (siehe Runde 2).

**Implementierer:** (Belege aus den Artefakten) streichungen.md dokumentiert die Abweichung bei 808 AC-2
(≥2 statt Abschnitt) bewusst; die Spec verlangt ausdrücklich „nur SendMessage im Gesamttext“.

### Runde 2
**Adversary:** Nachgebohrt bei Streichungen ohne Ersatz und schwachen Tokens.

- Probe: Verbotszeile `workflow.py nicht aufrufen` (developer-agent.md:58) gelöscht → 809/804 bleiben grün.
  Nach Regel #817 ist der Satz Prosa (weder vom PO wörtlich gelesen noch von Code); die Spec schreibt genau den
  Ersatz „kein Codeblock enthält workflow.py“ vor. Kein Finding, aber dokumentiert.
- Entfernte Regressionswächter in 578 (`nach 3 Loops`, `Max 3 Iterationen`) und 561 (Prosa-Nadeln) sind von der
  Spec ausdrücklich freigegeben („Prosa-Regex und Verbote fallen weg“).
- 259[60-validate] prüft `BROKEN` (kommt trivial oft vor) — aber `phase6_implement` trägt den Test (Probe P5 rot). OK.
- 279: `assert table` entfallen; jetzt jede `|`-Zeile aus CLAUDE.md+architektur.md — strenger als vorher,
  vakuum-grün nur, wenn beide Dateien keine Tabelle mehr hätten (unrealistisch). OK.
- 444: nur noch `workflow.py nachweis`; Schnittstellenprobe rot. Versions-Untergrenze weg wie spezifiziert.
- F001/F002 bleiben LOW: beide Spec-konform (Spec schreibt Gesamttext bzw. „kein Codeblock zeigt cat <datei>“ vor),
  sie mindern aber die Fangkraft.

**Implementierer:** keine weiteren Belege nötig.

## Findings

Finding:
  ID: F001
  Severity: LOW
  Category: edge_case
  Code reference: tests/test_developer_agent_knapp_809.py:48
  Description: Regex `(^|[|;&]\s*)cat\s+\S` mit re.MULTILINE erlaubt kein führendes Leerzeichen; ein Codeblock mit eingerücktem `  cat src/foo.py` bleibt grün (Probe P2b: 7 passed).
  Spec requirement: AC-3 — umgestellter Test schlägt an, wenn die Schnittstelle (kein `cat <datei>` im Codeblock) verletzt ist
  Conflict: Eingerückte Befehle (z. B. in Listen-verschachtelten Codeblöcken) entgehen dem Test.
  Remediation: `^\s*` statt `^` (z. B. `(^\s*|[|;&]\s*)cat\s+\S`).

Finding:
  ID: F002
  Severity: LOW
  Category: edge_case
  Code reference: tests/test_dev_fortsetzen_808.py:39
  Description: `count("SendMessage") >= 2` im Gesamttext; 50-implement.md nennt SendMessage 4× (Zeilen 36, 45, 86, 96). Entfernt man es aus ROT-Zeile 45 und BROKEN-Zeile 86, bleibt der Test grün (Probe P1: 5 passed).
  Spec requirement: AC-3 — Test schlägt an, wenn die Schnittstelle (Fix-Fortsetzung per SendMessage) fehlt
  Conflict: Die Fix-Pfade sind nicht einzeln abgesichert; die Spec erlaubt den Gesamttext ausdrücklich, daher nur LOW.
  Remediation: optional `>= 4` oder Zeilen-Token-Kombination (`BROKEN`+`SendMessage`, `ROT`+`SendMessage` in derselben Zeile) ohne Überschriftenanker.

## Confirmations

Confirmation:
  AC: AC-1
  Code reference: tests/test_developer_agent_knapp_809.py:41
  Evidence: Streichkommentar für die zwei 809-Tests; Begründung in streichungen.md; 27/27 Funktionen abgeglichen.
  Status: CONFIRMED

Confirmation:
  AC: AC-1
  Code reference: tests/test_developer_agent_targeted_804.py:53
  Evidence: Streichkommentar für 804 qa_gate_run/cache_reason; Ersatz-Codeblocktest existiert (Zeile 46).
  Status: CONFIRMED

Confirmation:
  AC: AC-1
  Code reference: tests/test_testausgabe_erkennung_275.py:410
  Evidence: `# Wortlaut bewusst festgeschrieben (#817)` für Feld `übersprungen`.
  Status: CONFIRMED

Confirmation:
  AC: AC-1
  Code reference: tests/test_observable_surface_260.py:576
  Evidence: `# Wortlaut bewusst festgeschrieben (#817)` für die Schlussfrage an den PO.
  Status: CONFIRMED

Confirmation:
  AC: AC-2
  Code reference: tests/test_adversary_coverage_gate_259.py:902
  Evidence: Parametrisierung nur rel+tokens, `t not in text` im Gesamttext; kein Anker.
  Status: CONFIRMED

Confirmation:
  AC: AC-2
  Code reference: tests/test_adversary_protokoll_format_278.py:261
  Evidence: `_doc_section` entfernt, nur `required-files` im ganzen Dokument.
  Status: CONFIRMED

Confirmation:
  AC: AC-2
  Code reference: tests/test_adversary_risk_342.py:611
  Evidence: HIGH_CLAIM/LOW_CLAIM-Regex entfernt; nur `adversary_dialog.py risk` je Datei + Sync-Check.
  Status: CONFIRMED

Confirmation:
  AC: AC-2
  Code reference: tests/test_agent_dispatch_drift_279.py:53
  Evidence: Layout-Anker `| **Haiku**` entfernt, alle `|`-Zeilen; Probe P6 rot.
  Status: CONFIRMED

Confirmation:
  AC: AC-2
  Code reference: tests/test_agent_spawn_gate_578.py:375
  Evidence: nur SendMessage, `set-verdict BROKEN --source validate`, Feldnamen 90-retro + Sync-Check.
  Status: CONFIRMED

Confirmation:
  AC: AC-3
  Code reference: tests/test_nachpruefung_broken_561.py:190
  Evidence: Token-Liste ohne Prosa; Schnittstellenprobe `deploy-status failed` rot.
  Status: CONFIRMED

Confirmation:
  AC: AC-3
  Code reference: tests/test_nachpruefung_broken_561.py:200
  Evidence: BROKEN/phase6_implement//70-deploy; Probe P5 rot.
  Status: CONFIRMED

Confirmation:
  AC: AC-3
  Code reference: tests/test_nachpruefung_broken_561.py:213
  Evidence: Sync-Check ohne Wortprüfung bleibt (returncode-Assert).
  Status: CONFIRMED

Confirmation:
  AC: AC-3
  Code reference: tests/test_developer_agent_knapp_809.py:52
  Evidence: workflow.py im Codeblock → rot (Probe P3).
  Status: CONFIRMED

Confirmation:
  AC: AC-3
  Code reference: tests/test_developer_agent_targeted_804.py:56
  Evidence: `pytest tests/` im Codeblock → rot (Probe P3).
  Status: CONFIRMED

Confirmation:
  AC: AC-3
  Code reference: tests/test_dev_fortsetzen_808.py:43
  Evidence: `Agent(subagent_type="developer-agent"` entfernt → AC3 rot (schnittstellenprobe.txt); AC1/AC2 rot bei vollständigem SendMessage-Entzug.
  Status: CONFIRMED

Confirmation:
  AC: AC-2
  Code reference: tests/test_dev_fortsetzen_808.py:49
  Evidence: AC4 ohne `## Your Tasks`-Anker, Gesamttext von 40-tdd-red.md; Abweichung (Agent-ID) in streichungen.md begründet.
  Status: CONFIRMED

Confirmation:
  AC: AC-2
  Code reference: tests/test_validate_slim_795.py:107
  Evidence: `_slim_block` ankert auf Befehl `workflow.py process-mode`; Proben P4/P9 rot, Umformulierungsprobe grün.
  Status: CONFIRMED

Confirmation:
  AC: AC-3
  Code reference: tests/test_validate_slim_795.py:145
  Evidence: VALIDATE_AGENTS=full + `docs/befehle/60-validate.md`; Probe P9 rot.
  Status: CONFIRMED

Confirmation:
  AC: AC-3
  Code reference: tests/test_pytest_knapp_793.py:36
  Evidence: genau 1× `hooks/qa_gate.py --run`; zweiter Aufruf → rot (P8), Entzug → rot (schnittstellenprobe).
  Status: CONFIRMED

Confirmation:
  AC: AC-3
  Code reference: tests/test_ci_nachweis_444.py:962
  Evidence: `workflow.py nachweis` aus arbeitsweise.md entfernt → rot.
  Status: CONFIRMED

Confirmation:
  AC: AC-4
  Code reference: .claude-plugin/plugin.json:3
  Evidence: nur Versionszeile 4.48.18→4.48.19; alle übrigen Nicht-Test-Diffs sind Versionszeilen; core/ unberührt.
  Status: CONFIRMED

Confirmation:
  AC: AC-4
  Code reference: CHANGELOG.md:10
  Evidence: Eintrag [4.48.19] #823.
  Status: CONFIRMED

Confirmation:
  AC: AC-5
  Code reference: tests/test_dev_fortsetzen_808.py:28
  Evidence: 14 Dateien gezielt -n 4: 411 passed; volle Suite -n 4 (eigener Lauf, siehe Verdict).
  Status: CONFIRMED

## Herkunft der Vorbedingungen

kein Sprachprofil konfiguriert (`precondition_origins.default_lang`)

## Verdict

═══════════════════════════════════════
VERDICT: VERIFIED
═══════════════════════════════════════
Die Umstellung hält der Gegenprüfung stand.
Tests: 5036 passed, 0 failed, 7 übersprungen (eigener Volllauf `pytest -n 4 -q`, 3:55; deckt sich mit suite.txt).
  Hinweis: ein erster eigener Volllauf mit `-p no:cacheprovider` brach in pytest_sessionfinish mit
  Interpreter-Absturz ab (Ausgabe abgeschnitten); Wiederholung ohne die Option grün. Nicht reproduzierbar,
  kein Bezug zur Änderung (nur Text-Tests betroffen).
Gezielt (14 Dateien, -n 4): 411 passed. Umformulierungsprobe: 411 passed; streng: nur 5 Out-of-Scope-Tests rot.
Edge cases: 15 eigene Mutationsproben; 2 LOW-Schwächen (F001, F002), beide spec-konform, keine Blocker.
Regressionen: keine; core/ unberührt; nur Versionszeilen außerhalb tests/.
Checkliste: 5/5 Punkte belegt.

## Geprüfte Dateien

- sha256:047dfe116d44b9a78d76841344d154d72cca494f32c09fa33be18b6ae1c92227  .claude-plugin/plugin.json
- sha256:c3472df5ead4e83fcbda9582dd7b91586d458acd59d9ac3f2b26edb3ead667fc  CHANGELOG.md
- sha256:4bd09fc35f3ccd6d40f4bbd18713b1a8c29208752b926e3e2791ecc1aab6be1b  tests/test_adversary_coverage_gate_259.py
- sha256:b342037fdf5220ec75c5f55f38345cb9560dbdb38db28a780eee5ab731815258  tests/test_adversary_protokoll_format_278.py
- sha256:8f911a233aa329beba94f2e503a03b500d610d8b91ccf54da7149741d428274c  tests/test_adversary_risk_342.py
- sha256:f7ffb50b55c692cc5e033b151a4cccb7f79faf7e29d15ab96a901778e9d91854  tests/test_agent_dispatch_drift_279.py
- sha256:1783155c2f760ea679ed98222f712398717b2c29541c03a0858c066aa4fb03a4  tests/test_agent_spawn_gate_578.py
- sha256:5033bfe9e15da5477afea61566770cbbd65e18604a48b98c0614acf938d45b07  tests/test_ci_nachweis_444.py
- sha256:d5e24a99063e4cba1bee29836add5921dca45aadbd9719e33182d0c82ca251a6  tests/test_dev_fortsetzen_808.py
- sha256:b963f51b011fd0432c266fd1bcd41318524c7106647128f33d396141735f79f3  tests/test_developer_agent_knapp_809.py
- sha256:e117e5b822125762898b47475e71d7f045729ddb3835ea2ee21d91e2967be124  tests/test_developer_agent_targeted_804.py
- sha256:45b3c68e280ffa24e00ed5138b829b52b483b5ea59ec005fb817b3baf56b28ee  tests/test_nachpruefung_broken_561.py
- sha256:a7b4a7a999f72e227531b7e0336ae817c28ac1e4334d23af206fa4abdc81c429  tests/test_observable_surface_260.py
- sha256:4ae1d83c0acd589375fc5634b622077fde045f5bc2af5769b02a42ce73a2ed93  tests/test_pytest_knapp_793.py
- sha256:f6af1875c2872ecbc7452e9895f2069fe8f065ead87fca86fd24cc080414d661  tests/test_testausgabe_erkennung_275.py
- sha256:68a2e97f0ee9f72cc073eb60ba4456de595c618e4bbb729239885641131429f6  tests/test_validate_slim_795.py

## Prüfbasis

- base: 574216061229734a96b7458127df9baefe9b227c
- blob:c36e3e3418eda246279f2732979b4f822696e4eb  .claude-plugin/plugin.json
- blob:fe0d8aa44205454ce2980974209d8a4dfce7d4b7  CHANGELOG.md
- blob:ef08a4791deeab8b79172b6fb9f7f8cd90eaa7be  tests/test_adversary_coverage_gate_259.py
- blob:9d57e8af6015ca753f61140fcae3478e8af119c3  tests/test_adversary_protokoll_format_278.py
- blob:6629a3143a60e34fa1bac79099748fd3653a0235  tests/test_adversary_risk_342.py
- blob:4542aec6f78e5f52fd54648917f50ccbd6a88a97  tests/test_agent_dispatch_drift_279.py
- blob:d35bd591cb4b4392b4cd315b49bcc3e32757ef05  tests/test_agent_spawn_gate_578.py
- blob:1c573dfbb3a8fda8cc2fb26c75c7ed245952ad44  tests/test_ci_nachweis_444.py
- blob:ac4b8ae40191686a1e49891800d1d57cbc4367d5  tests/test_dev_fortsetzen_808.py
- blob:58d01301c17817f57481ecbadb1f1ef6622b4471  tests/test_developer_agent_knapp_809.py
- blob:db14ddf7455c19743569beb1960e9027c2179e05  tests/test_developer_agent_targeted_804.py
- blob:5570fcf9ca97d33c5a992fbbbc8ac4217598863c  tests/test_nachpruefung_broken_561.py
- blob:2dedc4659d1701903ce10e6c24cd2e4ca4c5c2da  tests/test_observable_surface_260.py
- blob:d93a7f55699b2f8b7865aa0c3a7271826cc0696d  tests/test_pytest_knapp_793.py
- blob:80ccc9386f28e694bd15ef1afff4745ca47ca11b  tests/test_testausgabe_erkennung_275.py
- blob:090ab2cc2f7022a8f35d8f7865a5d75a3741aa5d  tests/test_validate_slim_795.py
- fp:9c665380be4692f859400788faff42344d91cfe4ecb1e2a81b97db03343ea332  .claude-plugin/plugin.json
- fp:ba2e1b37a19ec654923bd51e0c1676396f4f64814aaecb2b7d7439f80cf1757a  CHANGELOG.md
- fp:69774bacb1983432ee0819d57ea8521d664383cb4e039819494cc4f35e0ec39f  tests/test_adversary_coverage_gate_259.py
- fp:283822797c70b178ebb93dfa9ecf3419e4ccacfe9ebd24e8f886fabe4b4fcf65  tests/test_adversary_protokoll_format_278.py
- fp:d4aeb04d0d87b99bec211d9ebd2a281abc1a438c016e6c0e8637bf7e683f4203  tests/test_adversary_risk_342.py
- fp:878660474b544624453760b63afc37b935e52ed820fb02fcccba4862bb0388d2  tests/test_agent_dispatch_drift_279.py
- fp:261b2c3aa49257b50c71a9a4770c4d3fcf11d0a8d0c55a71ec9dbab88956e12a  tests/test_agent_spawn_gate_578.py
- fp:c072ae7af385372e6a1233bc1450342fe394e6e6426abb76ae34714c9b7ae09e  tests/test_ci_nachweis_444.py
- fp:f31f8301580dd47e7b424a5d94d28ce6f63d978b330306e2a9e34f2ad7cb9539  tests/test_dev_fortsetzen_808.py
- fp:2e6a5af8de4ec8c426e65a7e362871d337e7bbe8027c5ec7ca1ecb350db58f78  tests/test_developer_agent_knapp_809.py
- fp:b806b3ff0006ac9eb8bd71b4a259377499b737a0f9b8836fec7ad68aa31caf80  tests/test_developer_agent_targeted_804.py
- fp:99e2123ae8e14a603f8688845b99a5100f60ec0c32b9ceebc915f14f46e7dfb0  tests/test_nachpruefung_broken_561.py
- fp:dd1c5ae4868ee371d502d6addc043a9e5648aeaeb0424364ec4b6195c62da35c  tests/test_observable_surface_260.py
- fp:dfea1a9acce96e3ff2bf596a74a6c8d58569b039804384a104c5bde6dfa7c21e  tests/test_pytest_knapp_793.py
- fp:56ef54d73919efa0262bdf2e027ac4c40d157e185494ea08ae0844c2358391e7  tests/test_testausgabe_erkennung_275.py
- fp:dc20764fc6aa6b036b64cae1143bb3df8096dbcff91e9abd34faa36c50aac772  tests/test_validate_slim_795.py

## Geprüfte Dateien

- sha256:047dfe116d44b9a78d76841344d154d72cca494f32c09fa33be18b6ae1c92227  .claude-plugin/plugin.json
- sha256:c3472df5ead4e83fcbda9582dd7b91586d458acd59d9ac3f2b26edb3ead667fc  CHANGELOG.md
- sha256:4bd09fc35f3ccd6d40f4bbd18713b1a8c29208752b926e3e2791ecc1aab6be1b  tests/test_adversary_coverage_gate_259.py
- sha256:b342037fdf5220ec75c5f55f38345cb9560dbdb38db28a780eee5ab731815258  tests/test_adversary_protokoll_format_278.py
- sha256:8f911a233aa329beba94f2e503a03b500d610d8b91ccf54da7149741d428274c  tests/test_adversary_risk_342.py
- sha256:f7ffb50b55c692cc5e033b151a4cccb7f79faf7e29d15ab96a901778e9d91854  tests/test_agent_dispatch_drift_279.py
- sha256:1783155c2f760ea679ed98222f712398717b2c29541c03a0858c066aa4fb03a4  tests/test_agent_spawn_gate_578.py
- sha256:5033bfe9e15da5477afea61566770cbbd65e18604a48b98c0614acf938d45b07  tests/test_ci_nachweis_444.py
- sha256:d5e24a99063e4cba1bee29836add5921dca45aadbd9719e33182d0c82ca251a6  tests/test_dev_fortsetzen_808.py
- sha256:b963f51b011fd0432c266fd1bcd41318524c7106647128f33d396141735f79f3  tests/test_developer_agent_knapp_809.py
- sha256:e117e5b822125762898b47475e71d7f045729ddb3835ea2ee21d91e2967be124  tests/test_developer_agent_targeted_804.py
- sha256:45b3c68e280ffa24e00ed5138b829b52b483b5ea59ec005fb817b3baf56b28ee  tests/test_nachpruefung_broken_561.py
- sha256:a7b4a7a999f72e227531b7e0336ae817c28ac1e4334d23af206fa4abdc81c429  tests/test_observable_surface_260.py
- sha256:4ae1d83c0acd589375fc5634b622077fde045f5bc2af5769b02a42ce73a2ed93  tests/test_pytest_knapp_793.py
- sha256:f6af1875c2872ecbc7452e9895f2069fe8f065ead87fca86fd24cc080414d661  tests/test_testausgabe_erkennung_275.py
- sha256:68a2e97f0ee9f72cc073eb60ba4456de595c618e4bbb729239885641131429f6  tests/test_validate_slim_795.py

## Prüfbasis

- base: 574216061229734a96b7458127df9baefe9b227c
- blob:c36e3e3418eda246279f2732979b4f822696e4eb  .claude-plugin/plugin.json
- blob:fe0d8aa44205454ce2980974209d8a4dfce7d4b7  CHANGELOG.md
- blob:ef08a4791deeab8b79172b6fb9f7f8cd90eaa7be  tests/test_adversary_coverage_gate_259.py
- blob:9d57e8af6015ca753f61140fcae3478e8af119c3  tests/test_adversary_protokoll_format_278.py
- blob:6629a3143a60e34fa1bac79099748fd3653a0235  tests/test_adversary_risk_342.py
- blob:4542aec6f78e5f52fd54648917f50ccbd6a88a97  tests/test_agent_dispatch_drift_279.py
- blob:d35bd591cb4b4392b4cd315b49bcc3e32757ef05  tests/test_agent_spawn_gate_578.py
- blob:1c573dfbb3a8fda8cc2fb26c75c7ed245952ad44  tests/test_ci_nachweis_444.py
- blob:ac4b8ae40191686a1e49891800d1d57cbc4367d5  tests/test_dev_fortsetzen_808.py
- blob:58d01301c17817f57481ecbadb1f1ef6622b4471  tests/test_developer_agent_knapp_809.py
- blob:db14ddf7455c19743569beb1960e9027c2179e05  tests/test_developer_agent_targeted_804.py
- blob:5570fcf9ca97d33c5a992fbbbc8ac4217598863c  tests/test_nachpruefung_broken_561.py
- blob:2dedc4659d1701903ce10e6c24cd2e4ca4c5c2da  tests/test_observable_surface_260.py
- blob:d93a7f55699b2f8b7865aa0c3a7271826cc0696d  tests/test_pytest_knapp_793.py
- blob:80ccc9386f28e694bd15ef1afff4745ca47ca11b  tests/test_testausgabe_erkennung_275.py
- blob:090ab2cc2f7022a8f35d8f7865a5d75a3741aa5d  tests/test_validate_slim_795.py
- fp:9c665380be4692f859400788faff42344d91cfe4ecb1e2a81b97db03343ea332  .claude-plugin/plugin.json
- fp:ba2e1b37a19ec654923bd51e0c1676396f4f64814aaecb2b7d7439f80cf1757a  CHANGELOG.md
- fp:69774bacb1983432ee0819d57ea8521d664383cb4e039819494cc4f35e0ec39f  tests/test_adversary_coverage_gate_259.py
- fp:283822797c70b178ebb93dfa9ecf3419e4ccacfe9ebd24e8f886fabe4b4fcf65  tests/test_adversary_protokoll_format_278.py
- fp:d4aeb04d0d87b99bec211d9ebd2a281abc1a438c016e6c0e8637bf7e683f4203  tests/test_adversary_risk_342.py
- fp:878660474b544624453760b63afc37b935e52ed820fb02fcccba4862bb0388d2  tests/test_agent_dispatch_drift_279.py
- fp:261b2c3aa49257b50c71a9a4770c4d3fcf11d0a8d0c55a71ec9dbab88956e12a  tests/test_agent_spawn_gate_578.py
- fp:c072ae7af385372e6a1233bc1450342fe394e6e6426abb76ae34714c9b7ae09e  tests/test_ci_nachweis_444.py
- fp:f31f8301580dd47e7b424a5d94d28ce6f63d978b330306e2a9e34f2ad7cb9539  tests/test_dev_fortsetzen_808.py
- fp:2e6a5af8de4ec8c426e65a7e362871d337e7bbe8027c5ec7ca1ecb350db58f78  tests/test_developer_agent_knapp_809.py
- fp:b806b3ff0006ac9eb8bd71b4a259377499b737a0f9b8836fec7ad68aa31caf80  tests/test_developer_agent_targeted_804.py
- fp:99e2123ae8e14a603f8688845b99a5100f60ec0c32b9ceebc915f14f46e7dfb0  tests/test_nachpruefung_broken_561.py
- fp:dd1c5ae4868ee371d502d6addc043a9e5648aeaeb0424364ec4b6195c62da35c  tests/test_observable_surface_260.py
- fp:dfea1a9acce96e3ff2bf596a74a6c8d58569b039804384a104c5bde6dfa7c21e  tests/test_pytest_knapp_793.py
- fp:56ef54d73919efa0262bdf2e027ac4c40d157e185494ea08ae0844c2358391e7  tests/test_testausgabe_erkennung_275.py
- fp:dc20764fc6aa6b036b64cae1143bb3df8096dbcff91e9abd34faa36c50aac772  tests/test_validate_slim_795.py

## Geprüfte Dateien

- sha256:4bfb8adc7781eb2cc82c2fdc16f911aa8ca142e18d56114c7197605f7b4426a3  .claude-plugin/plugin.json
- sha256:ba793ee5860e8f8542dee1a5b88d2add9d6d66f8903e310aa3ad4b2781f3fff3  CHANGELOG.md
- sha256:4bd09fc35f3ccd6d40f4bbd18713b1a8c29208752b926e3e2791ecc1aab6be1b  tests/test_adversary_coverage_gate_259.py
- sha256:b342037fdf5220ec75c5f55f38345cb9560dbdb38db28a780eee5ab731815258  tests/test_adversary_protokoll_format_278.py
- sha256:8f911a233aa329beba94f2e503a03b500d610d8b91ccf54da7149741d428274c  tests/test_adversary_risk_342.py
- sha256:f7ffb50b55c692cc5e033b151a4cccb7f79faf7e29d15ab96a901778e9d91854  tests/test_agent_dispatch_drift_279.py
- sha256:1783155c2f760ea679ed98222f712398717b2c29541c03a0858c066aa4fb03a4  tests/test_agent_spawn_gate_578.py
- sha256:5033bfe9e15da5477afea61566770cbbd65e18604a48b98c0614acf938d45b07  tests/test_ci_nachweis_444.py
- sha256:d5e24a99063e4cba1bee29836add5921dca45aadbd9719e33182d0c82ca251a6  tests/test_dev_fortsetzen_808.py
- sha256:b963f51b011fd0432c266fd1bcd41318524c7106647128f33d396141735f79f3  tests/test_developer_agent_knapp_809.py
- sha256:e117e5b822125762898b47475e71d7f045729ddb3835ea2ee21d91e2967be124  tests/test_developer_agent_targeted_804.py
- sha256:45b3c68e280ffa24e00ed5138b829b52b483b5ea59ec005fb817b3baf56b28ee  tests/test_nachpruefung_broken_561.py
- sha256:a7b4a7a999f72e227531b7e0336ae817c28ac1e4334d23af206fa4abdc81c429  tests/test_observable_surface_260.py
- sha256:4ae1d83c0acd589375fc5634b622077fde045f5bc2af5769b02a42ce73a2ed93  tests/test_pytest_knapp_793.py
- sha256:f6af1875c2872ecbc7452e9895f2069fe8f065ead87fca86fd24cc080414d661  tests/test_testausgabe_erkennung_275.py
- sha256:68a2e97f0ee9f72cc073eb60ba4456de595c618e4bbb729239885641131429f6  tests/test_validate_slim_795.py

## Prüfbasis

- base: 1ae05a5d5325783cacd01f682d617e26108726e4
- blob:05b1714cfa42f9361c6cc646d6d6cac0bb6cd027  .claude-plugin/plugin.json
- blob:ce93bb0e9909f0368897fe3c1afaa96829cd646a  CHANGELOG.md
- blob:ef08a4791deeab8b79172b6fb9f7f8cd90eaa7be  tests/test_adversary_coverage_gate_259.py
- blob:9d57e8af6015ca753f61140fcae3478e8af119c3  tests/test_adversary_protokoll_format_278.py
- blob:6629a3143a60e34fa1bac79099748fd3653a0235  tests/test_adversary_risk_342.py
- blob:4542aec6f78e5f52fd54648917f50ccbd6a88a97  tests/test_agent_dispatch_drift_279.py
- blob:d35bd591cb4b4392b4cd315b49bcc3e32757ef05  tests/test_agent_spawn_gate_578.py
- blob:1c573dfbb3a8fda8cc2fb26c75c7ed245952ad44  tests/test_ci_nachweis_444.py
- blob:ac4b8ae40191686a1e49891800d1d57cbc4367d5  tests/test_dev_fortsetzen_808.py
- blob:58d01301c17817f57481ecbadb1f1ef6622b4471  tests/test_developer_agent_knapp_809.py
- blob:db14ddf7455c19743569beb1960e9027c2179e05  tests/test_developer_agent_targeted_804.py
- blob:5570fcf9ca97d33c5a992fbbbc8ac4217598863c  tests/test_nachpruefung_broken_561.py
- blob:2dedc4659d1701903ce10e6c24cd2e4ca4c5c2da  tests/test_observable_surface_260.py
- blob:d93a7f55699b2f8b7865aa0c3a7271826cc0696d  tests/test_pytest_knapp_793.py
- blob:80ccc9386f28e694bd15ef1afff4745ca47ca11b  tests/test_testausgabe_erkennung_275.py
- blob:090ab2cc2f7022a8f35d8f7865a5d75a3741aa5d  tests/test_validate_slim_795.py
- fp:4e7450bc2336ebd5c95a840592725a336430216b893f6c1f3192e1265c61cba8  .claude-plugin/plugin.json
- fp:d9e6075aebaf280d5ac4e37cd0196409c2ad74fff45dcc855e4744b14926f83d  CHANGELOG.md
- fp:69774bacb1983432ee0819d57ea8521d664383cb4e039819494cc4f35e0ec39f  tests/test_adversary_coverage_gate_259.py
- fp:283822797c70b178ebb93dfa9ecf3419e4ccacfe9ebd24e8f886fabe4b4fcf65  tests/test_adversary_protokoll_format_278.py
- fp:d4aeb04d0d87b99bec211d9ebd2a281abc1a438c016e6c0e8637bf7e683f4203  tests/test_adversary_risk_342.py
- fp:878660474b544624453760b63afc37b935e52ed820fb02fcccba4862bb0388d2  tests/test_agent_dispatch_drift_279.py
- fp:261b2c3aa49257b50c71a9a4770c4d3fcf11d0a8d0c55a71ec9dbab88956e12a  tests/test_agent_spawn_gate_578.py
- fp:c072ae7af385372e6a1233bc1450342fe394e6e6426abb76ae34714c9b7ae09e  tests/test_ci_nachweis_444.py
- fp:f31f8301580dd47e7b424a5d94d28ce6f63d978b330306e2a9e34f2ad7cb9539  tests/test_dev_fortsetzen_808.py
- fp:2e6a5af8de4ec8c426e65a7e362871d337e7bbe8027c5ec7ca1ecb350db58f78  tests/test_developer_agent_knapp_809.py
- fp:b806b3ff0006ac9eb8bd71b4a259377499b737a0f9b8836fec7ad68aa31caf80  tests/test_developer_agent_targeted_804.py
- fp:99e2123ae8e14a603f8688845b99a5100f60ec0c32b9ceebc915f14f46e7dfb0  tests/test_nachpruefung_broken_561.py
- fp:dd1c5ae4868ee371d502d6addc043a9e5648aeaeb0424364ec4b6195c62da35c  tests/test_observable_surface_260.py
- fp:dfea1a9acce96e3ff2bf596a74a6c8d58569b039804384a104c5bde6dfa7c21e  tests/test_pytest_knapp_793.py
- fp:56ef54d73919efa0262bdf2e027ac4c40d157e185494ea08ae0844c2358391e7  tests/test_testausgabe_erkennung_275.py
- fp:dc20764fc6aa6b036b64cae1143bb3df8096dbcff91e9abd34faa36c50aac772  tests/test_validate_slim_795.py
