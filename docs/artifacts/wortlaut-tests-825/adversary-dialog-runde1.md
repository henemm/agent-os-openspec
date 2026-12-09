# Adversary Dialog — wortlaut-tests-825
Spec: docs/specs/fast/wortlaut-tests-825.md
Datum: 2026-12-09 00:30

## Checkliste
- [x] **AC-1:** Jede der 28 Testfunktionen ist umgestellt, gestrichen (Begründung im PR) oder trägt `# Wortlaut bewusst festgeschrieben (#817): <Grund>`.
- [x] **AC-2:** Die umgestellten Tests nutzen keine Prosa-Überschrift als Abschnittsanker, kein Zeichenfenster und keinen Satz-Regex mehr; Nachweis Umformulierungsprobe grün.
- [ ] **AC-3:** Die umgestellten Tests schlagen weiter an, wenn ihre Schnittstelle fehlt; Nachweis Schnittstellenprobe rot.
- [x] **AC-4:** Keine Änderung außerhalb `tests/`, `CHANGELOG.md`, `.claude-plugin/plugin.json`, Versionszeilen und dieser Spec.
- [x] **AC-5:** Volle Suite grün mit `pytest -n 4`.

## Dialog

### Runde 1
**Adversary:** Beweise je AC selbst erhoben (Diff gegen HEAD gelesen, Proben selbst ausgeführt, eigene Mutationen in Wegwerf-Klonen im Scratchpad, nie im Worktree).

- AC-1: Abgleich Spec-Liste mit `git diff HEAD -- tests/`: 26 Funktionen = 28 Einträge (774 und 589 doppelt).
  23 umgestellt, 3 gestrichen (472 `test_human_gates_named`, wakeup `test_replacement_paragraph_mentions_automatic_recall`,
  120_121 `test_feat_106_ac11_marked_superseded`) mit Begründung in `streichungen.md`, Kommentar im Test und CHANGELOG.
  Kennzeichnung `# Wortlaut bewusst festgeschrieben (#817)` in test_clear_checkpoint_blocks.py:67 und
  test_session_register_docs_120_121.py:23. Für clear_checkpoint geprüft, dass der Parser aus #597 die Überschrift
  wirklich liest: `OUTPUT_HEADING_RE = re.compile(r"Ausgabe|an den User")` (test_vorlagen_klartext_597.py:31), Spec-Bedingung erfüllt.
- AC-2: `umformulierungsprobe.py` selbst gelaufen: normal 314 passed (304 Überschriften + 25 Prosa-Rewrites, alle `OK`, kein `NULL`),
  `--streng` 314 passed; ROT 0, GESTRICHEN 3, Nicht-Zielfunktionen rot 0. Codelesen: alle Abschnitts-Helfer (667, 743),
  `_cmd_index`, `TRACK_HEADING`, Überschriftsanker 589, alle `[idx:idx+N]`-Fenster und `erste[nr]? Zeile`-Regex entfernt.
  Verbleibende offene Slices (`text[call.start():]`, `_after_auto`) sind keine Fenster.
  Der Absatzschnitt in test_kontext_haushalt.py:330 bleibt, von der Spec ausdrücklich so vorgegeben („Rest bleibt“), Anker dort der chain-Aufruf.
- AC-3: `schnittstellenprobe.sh` selbst gelaufen: 26 ROT-OK, 0 FEHLT. Die Probe entfernt aber jeweils ALLE Vorkommen
  eines Tokens (`text.replace(token, "")`, umformulierungsprobe.py:219) und verdeckt damit Anker-Schwächen. Eigene Mutationen
  (genau ein Vorkommen, sync_skills, betroffener Test):
  M6 Claim aus 00-intake: 120_121 rot; M7 zweiter `workflow.py chain 40-tdd-red` in 30-write-spec: 662 rot;
  M8 ❗Du-Zeile 20-analyse: 472/658/kontext rot; M9 `CHAIN=` aus 40-tdd-red: 774 rot; M10 `/00-intake #M` aus 70-deploy: 667 rot;
  M12 Flag `--same` aus 80-workflow: 743 rot.
  **Grün geblieben:** M1 `deploy.autonomous`-Satz (Punkt 4), M2 `git symbolic-ref …` (Punkt 3), M3 `git push -u origin` (Punkt 3)
  jeweils nur im Auto-Modus-Block von docs/befehle/60-validate.md entfernt: die drei 472-Doku-Tests bleiben grün.
  Gegenprobe mit dem HEAD-Stand von test_autonomy_kette_472.py im selben Mutationsklon: M1, M2, M3 jeweils ROT, Baseline grün.
  Also Verlust an Fangkraft gegenüber vorher (F001).
  Weitere grün gebliebene Mutationen, aber spec-konform: M4 Bug-Schritt `**STOP**` aus 00-intake (zweites `STOPs` in der
  AUTONOMY-Zeile trägt), M5 `subagent_type="Explore"` nur im Nachschlage-Agent entfernt (3 weitere Vorkommen),
  M11 erstes `FOOTER=` aus 60-validate entfernt (Spec: „in der ganzen Datei“).
- AC-4: `git diff --name-only HEAD`: nur tests/, CHANGELOG.md, plugin.json, CLAUDE.md/README.md/skills/*/SKILL.md/.claude/commands
  (ausschließlich Versionszeilen 4.48.20 auf 4.48.21, gefiltert per `grep -v 4.48.2[01]` = leer). `git status core templates docs/befehle config.yaml` leer.
  Untracked: Spec, Artefakte, Briefing (wie bei #823 mitgeliefert).
- AC-5: Volle Suite selbst mit `-n 4`: 5025 passed, 7 skipped in 392 s (deckt sich mit test-run-full.txt: 5025 passed, 7 skipped).

**Implementierer:** (aus den Artefakten) Abweichungen (a) 120_121 Anker `## Intake-Bewertung:`, (b) 662 `` `stop` `` statt `CHAIN=stop`,
(c) 667 zusätzlich `/00-intake #M`; Schnittstellenprobe 26/26 rot.

### Runde 2
**Adversary:** Abweichungen bewertet und bei F001 nachgebohrt.

- (a) 120_121: 00-intake.md Zeile 9 `workflow.py process-mode`, Zeile 30 Claim, Zeile 51 `## Intake-Bewertung:` (im Codeblock).
  Die Spec-Reihenfolge „Claim vor process-mode“ ist ohne Textänderung unerfüllbar (process-mode steht davor, Skill analog 25/46/67).
  Der neue Anker ist ein Ausgabeblock-Kopf an den PO, in einem Fence (die Umformulierungsprobe lässt ihn deshalb stehen),
  korrekt gekennzeichnet. M6 rot. **Abweichung berechtigt.**
- (b) 662: `grep -rn 'CHAIN=stop' core/commands skills` leer; die Phasenende-Zeilen nennen `CHAIN=call` … `` `stop` ``. Jede Datei
  enthält `` `stop` `` genau einmal (10/20/30/40/50), Schnittstellenprobe rot; 658 nutzt nach Spec denselben Token. **Berechtigt.**
- (c) 667: `/00-intake #M` ist ein Befehlsaufruf (Spec-Kategorie Schnittstelle), stand schon vorher in der Nadelliste; nur „inline“
  (Prosa) entfiel. M10 rot. **Berechtigt, eher Stärkung.**
- F001 nachgebohrt: `_after_auto` (test_autonomy_kette_472.py:122) schneidet ab dem ERSTEN `AUTONOMY=auto` (Zeile 220 von 703).
  Danach liegen Archivabschnitte „(Wortlaut vor #678)“ mit denselben Tokens: `deploy.autonomous` 394/470/515, `git push` 418,
  `git symbolic-ref` 503, alle vor dem eigentlichen Auto-Block (545 bis 580). Der Anker ist damit wirkungslos; die Tests sichern das Archiv,
  nicht die geltende Auslieferungsregel. Vorschlag geprüft: Anker `workflow.py auto-ship` (Zeile 550, erstes Vorkommen, Befehl = Schnittstelle);
  danach je Token genau ein Vorkommen (564, 568, 579; `master` ab 557), Mutationen M1 bis M3 würden rot.
- Nebenbefund: test_analyse_open_questions_still_stop ist nach dem Umbau inhaltsgleich mit test_context_analyse_chain_self_invokes[20-analyse]
  (beide nur `chain 30-write-spec`); Spec schreibt genau das vor, kein Finding.

**Implementierer:** keine weiteren Belege.

## Findings

Finding:
  ID: F001
  Severity: HIGH
  Category: spec_violation
  Code reference: tests/test_autonomy_kette_472.py:122
  Description: `_after_auto` liefert `text[text.index("AUTONOMY=auto"):]`, also ab dem ersten Vorkommen (docs/befehle/60-validate.md:220). Die Tests test_validate_auto_commit_and_push_feature_branch (:128), test_validate_auto_push_skips_remote_default_branch (:135) und test_validate_auto_never_deploys (:142) finden `git push`, `git symbolic-ref --short refs/remotes/origin/HEAD` und `deploy.autonomous` bereits in den Archivabschnitten „(Wortlaut vor #678)“ (Zeilen 394 bis 515). Mutationen M1/M2/M3 (Token nur im Auto-Modus-Block 545 bis 580 entfernt) bleiben grün; der HEAD-Stand der Tests wird bei denselben Mutationen rot.
  Spec requirement: AC-3 — die umgestellten Tests schlagen weiter an, wenn ihre Schnittstelle fehlt; Spec-Vorgabe „Anker Marker `AUTONOMY=auto`“.
  Conflict: Der Anker grenzt nichts ab; fehlt die Schnittstelle in der geltenden Auto-Modus-Regel, bleiben die Tests grün. Die Schnittstellenprobe verdeckt das, weil sie alle Vorkommen entfernt.
  Remediation: Anker auf den Befehl `workflow.py auto-ship` setzen (`text[text.index("workflow.py auto-ship"):]`, erstes Vorkommen Zeile 550, Beginn des Auto-Blocks) oder auf das letzte `AUTONOMY=auto` vor diesem Befehl; Schnittstellenprobe um Einzelvorkommen-Mutation im Auto-Block ergänzen (M1 bis M3 müssen rot werden).

Finding:
  ID: F002
  Severity: LOW
  Category: edge_case
  Code reference: tests/test_autonomy_kette_472.py:80
  Description: `"STOP" in _text(path)`; 00-intake enthält `STOP` zweimal (Bug-Schritt Zeile 46 und `STOPs` in der AUTONOMY-Zeile 67). Mutation M4 (Bug-Schritt `**STOP**` entfernt) bleibt grün.
  Spec requirement: AC-3 — Spec schreibt aber ausdrücklich „nur Marker `STOP` in 00-intake“ vor.
  Conflict: Spec-konform, mindert aber die Fangkraft.
  Remediation: optional `text.count("STOP") >= 2` oder `**STOP**` als Token.

Finding:
  ID: F003
  Severity: LOW
  Category: edge_case
  Code reference: tests/test_kontext_haushalt.py:354
  Description: `subagent_type="Explore"` kommt in templates/agent_orchestration.md viermal vor (125, 138 bis 140); entfernt man es nur im Nachschlage-Agenten (M5), bleibt der Test grün.
  Spec requirement: AC-3 — Spec: „nur `Explore` als Agententyp in `templates/agent_orchestration.md`“.
  Conflict: Spec-konform; der Nachschlage-Agent selbst ist nicht mehr einzeln gesichert.
  Remediation: optional Zählung >= 4 oder belassen.

## Confirmations

Confirmation:
  AC: AC-1
  Code reference: tests/test_autonomy_kette_472.py:64
  Evidence: Streichkommentar test_human_gates_named mit Verweis auf streichungen.md; Zeile „Immer menschlich“ ist Anweisung an Claude, kein Ausgabeblock.
  Status: CONFIRMED

Confirmation:
  AC: AC-1
  Code reference: tests/test_wakeup_blocks.py:143
  Evidence: Streichkommentar; TaskList-Ersatztest wird bei Entzug rot (Schnittstellenprobe).
  Status: CONFIRMED

Confirmation:
  AC: AC-1
  Code reference: tests/test_session_register_docs_120_121.py:32
  Evidence: AC-18 gestrichen mit Begründung; Docstring angepasst (Zeile 1).
  Status: CONFIRMED

Confirmation:
  AC: AC-1
  Code reference: tests/test_clear_checkpoint_blocks.py:67
  Evidence: Kennzeichnung `# Wortlaut bewusst festgeschrieben (#817)`; Parser #597 liest „Ausgabe“ (test_vorlagen_klartext_597.py:31).
  Status: CONFIRMED

Confirmation:
  AC: AC-2
  Code reference: tests/test_session_register_docs_120_121.py:23
  Evidence: Anker `## Intake-Bewertung:` (Ausgabeblock im Fence, gekennzeichnet) statt Prosa-Überschrift `### 2. Score präsentieren`; Abweichung (a) berechtigt, M6 rot.
  Status: CONFIRMED

Confirmation:
  AC: AC-2
  Code reference: tests/test_auto_chain_flat_662.py:492
  Evidence: Absatzzählung und Herdr-Verbote weg; genau ein `chain NN-`-Aufruf + `` `stop` ``; Abweichung (b) berechtigt (`CHAIN=stop` existiert nicht wörtlich); M7 rot.
  Status: CONFIRMED

Confirmation:
  AC: AC-2
  Code reference: tests/test_handoff_667.py:527
  Evidence: Abschnitts-Helfer weg, Tokens im Gesamttext, „inline“ entfernt, `/00-intake #M` als Befehlsaufruf behalten (Abweichung (c) berechtigt); M10 rot.
  Status: CONFIRMED

Confirmation:
  AC: AC-3
  Code reference: tests/test_handoff_668.py:161
  Evidence: nur `HANDOFF_DONE=`; Schnittstellenprobe rot.
  Status: CONFIRMED

Confirmation:
  AC: AC-3
  Code reference: tests/test_handoff_workspace_743.py:631
  Evidence: Flags `--start`/`--same` + Sync-Check; M12 rot.
  Status: CONFIRMED

Confirmation:
  AC: AC-3
  Code reference: tests/test_fix_774_handoff_doppelstart.py:331
  Evidence: `CHAIN=` in chain-Zeilen von Befehl und Skill, #774 im CHANGELOG; M9 und `#774`-Entzug rot.
  Status: CONFIRMED

Confirmation:
  AC: AC-3
  Code reference: tests/test_context_stop_658.py:384
  Evidence: chain-Aufruf, `` `stop` `` danach, ❗Du-Zeile, Verbot `CONTEXT_CUT=on`; M8 rot.
  Status: CONFIRMED

Confirmation:
  AC: AC-3
  Code reference: tests/test_rueckbau_autoclear_663.py:545
  Evidence: Verbotsliste nur Code-Tokens, `assert_changelog_mentions(663, …)`; `#663`-Entzug rot.
  Status: CONFIRMED

Confirmation:
  AC: AC-3
  Code reference: tests/test_kontext_haushalt.py:336
  Evidence: nur `workflow.py batch`; Entzug rot.
  Status: CONFIRMED

Confirmation:
  AC: AC-3
  Code reference: tests/test_naechster_vorschlag_589.py:780
  Evidence: SUGGEST_*/FOOTER= in ganzer Datei, Sync-Check, #589 im CHANGELOG; Entzug rot.
  Status: CONFIRMED

Confirmation:
  AC: AC-3
  Code reference: tests/test_session_model_759.py:227
  Evidence: `session_model`, `/20-analyse`, `/30-write-spec`; Entzug rot.
  Status: CONFIRMED

Confirmation:
  AC: AC-4
  Code reference: tests/test_autonomy_kette_472.py:108
  Evidence: Diff außerhalb tests/ nur CHANGELOG, plugin.json und Versionszeilen 4.48.21; core/, templates/, docs/befehle unverändert.
  Status: CONFIRMED

Confirmation:
  AC: AC-5
  Code reference: tests/test_autonomy_kette_472.py:147
  Evidence: volle Suite selbst mit -n 4: 5025 passed, 7 skipped, 0 failed.
  Status: CONFIRMED

## Herkunft der Vorbedingungen

kein Sprachprofil konfiguriert (`precondition_origins.default_lang`)

## Verdict

═══════════════════════════════════════
VERDICT: BROKEN
═══════════════════════════════════════
Finding F001: Auto-Modus-Dokutests (472) ankern am ersten `AUTONOMY=auto` und finden ihre Tokens im Archivteil
  Severity: HIGH
  Evidence: tests/test_autonomy_kette_472.py:122
  Reproduction: im Wegwerf-Klon in docs/befehle/60-validate.md nur im Auto-Block (Zeilen 564/568/579) `git symbolic-ref …`, `git push -u origin` bzw. `deploy.autonomous` entfernen: die drei Tests bleiben grün (HEAD-Stand der Tests: rot).
Finding F002 (LOW, spec-konform): `STOP` trivial durch zweites Vorkommen gedeckt.
Finding F003 (LOW, spec-konform): `subagent_type="Explore"` vierfach vorhanden.

Tests: 5025 passed, 0 failed, 7 übersprungen
Umformulierungsprobe: normal und --streng je 314 passed
Schnittstellenprobe: 26/26 rot; eigene Einzelvorkommen-Mutationen: 6 rot, 6 grün (3 davon F001)
Checklist: 4/5 points proven (AC-3 disproven durch F001)

## Geprüfte Dateien

- sha256:5e54f82a4650220dff297ef1d74bcf423440170885eb9cc64a08d67df9ba4d4b  tests/test_auto_chain_flat_662.py
- sha256:bcb3f0ab7a7cba157f0b22af1a1bc9326700e64a8228fd8fd1c3b0103f41a43e  tests/test_autonomy_kette_472.py
- sha256:c3d9e99bca3a2f529b79c78b19a7d1c2a01aeadebdcd53332aec0ea84e7da3e0  tests/test_clear_checkpoint_blocks.py
- sha256:5f0d9374e0595bced184da33d445ae3a28a52e60efb5ae73a569c25a14137ede  tests/test_context_stop_658.py
- sha256:97c71dacc614d6acc7934c3c175acc53e09b46fae52af8b716c32688cf03a00c  tests/test_fix_774_handoff_doppelstart.py
- sha256:ae5242ede6ad6a9579d0fc9464bbb6dfb0cc0fa80af9761a315a7ed4b46d1145  tests/test_handoff_667.py
- sha256:501a3d4984a2729ee80dc8779e6279b1393e72272ed939d90eba41a9f79555c5  tests/test_handoff_668.py
- sha256:82769cdea91ada62698d26d0875b6c33051d3e1cf88133f95b39580bfa3a13c1  tests/test_handoff_workspace_743.py
- sha256:dbb5f03cb3f25285d7166847b33b8993f7e981dd518c3e980801bc90f40bdffd  tests/test_kontext_haushalt.py
- sha256:820f9e24f2bcba04d151f8460d8a7f282013c2a7247b5fffa0ac57f6f6f38813  tests/test_naechster_vorschlag_589.py
- sha256:ee4e7b25635882d712952fc6f92451efacf6e1ae156805976498a398a64b0f02  tests/test_rueckbau_autoclear_663.py
- sha256:0e604ff48226a8305f20d7327c596f6f786b8d7895fe269999e8e0cb8a10e4a2  tests/test_session_model_759.py
- sha256:14c992d9f45acade416346f36e4e7dd0f0964978f66634babc53ba1da1537a67  tests/test_session_register_docs_120_121.py
- sha256:1c35e08928fac3641add5d8ffefddde1d9ae44f1bc1d5a87483668893d33c934  tests/test_wakeup_blocks.py

## Prüfbasis

- base: 2a6e2fdfd9434d6ebb2bd87946af097ab2b29fb8
- blob:a4850bef0ed67be802d504236717405b65be277f  tests/test_auto_chain_flat_662.py
- blob:45777160d02a57f9ff876f9dce0f49487b61bdd2  tests/test_autonomy_kette_472.py
- blob:cebc2b41cc6d3a4b06ca092b585cbaeb91313dcb  tests/test_clear_checkpoint_blocks.py
- blob:d9c9d09dcd9b9afc753d9eebf1ff16f8625a3d5f  tests/test_context_stop_658.py
- blob:1dd04975c435e96557b113e595c2e3db4974608c  tests/test_fix_774_handoff_doppelstart.py
- blob:90e5ef08a04ff4e0e18fe9f4aeb293924f5b5e3f  tests/test_handoff_667.py
- blob:add25608d140214386a11e8849d5e22682343adc  tests/test_handoff_668.py
- blob:c3bb1f2f36afd91a45b16cc661a157b2619d8664  tests/test_handoff_workspace_743.py
- blob:3fe753e8cc24eab1236239c91bdd7e0d72acaa22  tests/test_kontext_haushalt.py
- blob:6ed92705f752ea6dd4e2aee025ac84d2439b7d26  tests/test_naechster_vorschlag_589.py
- blob:b8a75fa312783f5f6db6cdea9814689f414597c7  tests/test_rueckbau_autoclear_663.py
- blob:476c516b85eda916676ebb0934f5ccde2ae51aa4  tests/test_session_model_759.py
- blob:06a3fb3c9b5cc91f9ba1e54fb6bf937e83856b70  tests/test_session_register_docs_120_121.py
- blob:7aebc828f83399d6aafe967a206f2f4a265f4211  tests/test_wakeup_blocks.py
- fp:66767c5b399f83d98709c2b038e94869c16c13309bc434e66c771e700f2894fd  tests/test_auto_chain_flat_662.py
- fp:c1c106f83192e1225a0b38a200a195a4095519b359247688c3dd4b863a3ef976  tests/test_autonomy_kette_472.py
- fp:dcf4b0dcbd48e594bcaee35db282d5c86637e6793c97bad6ff2fcb67ef47f141  tests/test_clear_checkpoint_blocks.py
- fp:2ec14e05657e85d39f614fc24800618fc8760cdd86845d810e18e38f5fa3e0d7  tests/test_context_stop_658.py
- fp:5ea90225924d867ca77cca299901df4719bf22d4eafc56c0cb1041b0ca8dfb99  tests/test_fix_774_handoff_doppelstart.py
- fp:72921f5e43de64853c9e5abb231e18e5fba30c7182e54b3659eea1a4556c7894  tests/test_handoff_667.py
- fp:f88b23102374856aa660e9d037beac0213d0caa43c6d6629192f87c7aafc6ad1  tests/test_handoff_668.py
- fp:afb644ca4b38e208927cde9136d1f29f28c60f682a04b0b4fc47fe4bfb506881  tests/test_handoff_workspace_743.py
- fp:da9e5c853c7608b079725738cfdb787ad87db7ec3c10ed9de547f76350c915f3  tests/test_kontext_haushalt.py
- fp:22bb7aa587975b7a7b93c010ff42a91a00679d678d04cad5fd81ac262f671172  tests/test_naechster_vorschlag_589.py
- fp:8d87842b4dfadfea606adb23fb9dd0478cff2b466e597c8f495a47f35af3e251  tests/test_rueckbau_autoclear_663.py
- fp:bcd93f02f982ae4ace3ad948ddb883d556dcf6c9e4416668b6d83541d1136120  tests/test_session_model_759.py
- fp:4cf06fab210a9a2080b6e7c47134eeea1bb97a0f25f316a70ae8a00044ec4fe1  tests/test_session_register_docs_120_121.py
- fp:b9af98af029b3bcf7a60a3c5b6624e0bc700c2ee9668d7b09b3f36c69031eaea  tests/test_wakeup_blocks.py
