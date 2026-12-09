# Adversary Dialog — wortlaut-tests-825
Spec: docs/specs/fast/wortlaut-tests-825.md
Datum: 2026-12-09 00:52

## Checkliste
- [x] **AC-1:** Jede der 28 Testfunktionen ist umgestellt, gestrichen (Begründung im PR) oder trägt `# Wortlaut bewusst festgeschrieben (#817): <Grund>`.
- [x] **AC-2:** Die umgestellten Tests nutzen keine Prosa-Überschrift als Abschnittsanker, kein Zeichenfenster und keinen Satz-Regex mehr; Nachweis Umformulierungsprobe grün.
- [x] **AC-3:** Die umgestellten Tests schlagen weiter an, wenn ihre Schnittstelle fehlt; Nachweis Schnittstellenprobe rot.
- [x] **AC-4:** Keine Änderung außerhalb `tests/`, `CHANGELOG.md`, `.claude-plugin/plugin.json`, Versionszeilen und dieser Spec.
- [x] **AC-5:** Volle Suite grün mit `pytest -n 4`.

## Dialog

### Runde 1
**Adversary:** Runde 1 siehe `docs/artifacts/wortlaut-tests-825/adversary-dialog-runde1.md`: BROKEN mit F001 (HIGH, `_after_auto` ankerte am ersten `AUTONOMY=auto`, Archivabschnitte „(Wortlaut vor #678)“ verdeckten fehlende Tokens im Auto-Block), F002/F003 LOW spec-vorgegeben. AC-1, AC-2, AC-4, AC-5 dort belegt.
**Implementierer:** Fix: `_after_auto` (tests/test_autonomy_kette_472.py:123) schneidet jetzt ab dem ersten Befehl `workflow.py auto-ship` bis zur nächsten Markdown-Überschrift (`^#{1,6} `). F002/F003 bewusst unverändert (Spec gibt die Token-Form vor).

### Runde 2
**Adversary:** Alle Proben selbst ausgeführt, Mutationen nur in einer Wegwerf-Kopie im Scratchpad (rsync ohne .git), Worktree unverändert (`git status` danach: nur die bekannten Änderungen).

- F001 nachgeprüft. Lage in docs/befehle/60-validate.md: erstes `workflow.py auto-ship` in Zeile 550 (Zeile 447 ist nur eine Archiv-Überschrift ohne den Befehl), nächste Überschrift Zeile 620 (`### Zusammenfassung an den User`). Archivabschnitte (252 bis 535) liegen alle davor und sind damit ausgeschlossen. Ein-Vorkommen-Mutationen (genau ein Vorkommen im Auto-Block ersetzt):
  M1 `deploy.autonomous` Zeile 579 → test_validate_auto_never_deploys ROT.
  M2 symbolic-ref-Befehl Zeile 564 → test_validate_auto_push_skips_remote_default_branch ROT.
  M3 push-Befehl Zeile 568 → test_validate_auto_commit_and_push_feature_branch ROT.
  M13 `master` aus den drei Stellen 557/567/572 → beide Branch-Tests ROT.
  Baseline 30/30 grün. **F001 behoben.**
- Robustheit des Abschnittsschnitts (Ende an nächster Überschrift):
  R3 Überschrift 537 umbenannt → grün. R4 Prosa Punkt 4 umformuliert → grün. R5 neue Zwischenüberschrift VOR dem Auto-Block (vor Zeile 545) → grün.
  Umformulierungsprobe selbst gelaufen: normal 314 passed, ROT 0, GRÜN 23 Funktionen/25 Einträge, GESTRICHEN 3, kein `NULL`, Nicht-Zielfunktionen rot 0; `--streng` identisch 314 passed. Die Probe benennt alle `##`/`###`-Überschriften in docs/befehle um, also auch 537 und 620.
  Schwachstelle: R1 eine neue Unterüberschrift INNERHALB des Auto-Blocks (z. B. `#### Pushen` vor Punkt 3) → alle drei Doku-Tests ROT, obwohl alle Schnittstellen da sind. Ebenso eine Bash-Kommentarzeile in Spalte 0 hinter dem auto-ship-Aufruf im Codeblock (Regex unterscheidet nicht zwischen Überschrift und `# Kommentar` im Fence) → ROT. Eingerückter Kommentar (Listeneinrückung, wie der Codeblock dort steht) → grün. Fehlrichtung ist rot (laut, nicht stumm), keine verdeckte Lücke; aber eine Umstrukturierung ohne Schnittstellenänderung bricht die Tests (F004, LOW). Der Schnitt ist heute nicht nötig: hinter Zeile 620 kommen `deploy.autonomous`, der push-Befehl, der symbolic-ref-Befehl und `master` nicht mehr vor (grep), M1 bis M3 wären auch ohne Endschnitt rot.
  R6 Befehl als Kurzform `$WF auto-ship` in der Doku → ROT mit klarer Meldung „Befehl fehlt“; docs/befehle wird von sync_skills nicht umgeschrieben, die Kurzform kommt dort nicht vor. Kein Befund.
  Nebenbefund ohne Wirkung: `STRICT_REWRITES` in umformulierungsprobe.py (Zeile 140) zielt noch auf den alten Prosa-Anker „(nach Step 4, also“, den kein Test mehr liest; `--streng` ist damit gleichwertig zur Normalprobe und belegt nur, dass der alte Anker keine Rolle mehr spielt.
- Regressionen durch den Fix: `re` neu importiert (Zeile 17); entfernte Helfer (`HUMAN_TERMS`, `_cmd_index`, `_chain_section`, `_herdr_bullet`, `_start_line_block`, `_assert_sidebar_text`, `TRACK_HEADING`) werden nirgends importiert (grep über tests/: nur eine eigene lokale `_herdr_bullet` in test_handoff_tab_694.py). Fremdimporte aus test_handoff_667, test_handoff_workspace_743, test_naechster_vorschlag_589 betreffen unveränderte Helfer. Volle Suite selbst (`-n 4`, Wegwerf-Kopie): 5025 passed, 7 skipped, 0 failed (Worktree, `-n 4`, 254 s); zusätzlich Wegwerf-Kopie ohne .git: 5016 passed, 6 failed, 10 skipped, die 6 Fehlschläge brauchen ein Git-Repo und laufen im Worktree einzeln grün (6 passed).
- AC-1 erneut: 26 Funktionen = 28 Einträge; 3 gestrichen mit Kommentar und Verweis auf streichungen.md (472:65, wakeup:143, 120_121 Docstring Zeile 1), Kennzeichnung `# Wortlaut bewusst festgeschrieben (#817)` in clear_checkpoint:67 und 120_121:23, übrige umgestellt mit `#825`-Kommentar. Bestätigt.
- AC-4 erneut: `git diff HEAD` außerhalb tests/ und CHANGELOG.md, gefiltert um Versionszeilen 4.48.20/4.48.21: leer. `git status` für core, templates, docs/befehle, config.yaml: leer. Bestätigt.

**Implementierer:** keine weiteren Belege.

## Findings

Finding:
  ID: F001
  Severity: HIGH
  Category: spec_violation
  Code reference: tests/test_autonomy_kette_472.py:123
  Description: BEHOBEN. `_after_auto` schneidet jetzt ab `workflow.py auto-ship` (docs/befehle/60-validate.md:550) bis zur nächsten Überschrift (:620); Archivabschnitte liegen davor. Ein-Vorkommen-Mutationen M1 (:579), M2 (:564), M3 (:568), M13 (`master`) jeweils ROT.
  Spec requirement: AC-3 — Tests schlagen an, wenn ihre Schnittstelle fehlt.
  Conflict: keiner mehr.
  Remediation: erledigt.

Finding:
  ID: F002
  Severity: LOW
  Category: edge_case
  Code reference: tests/test_autonomy_kette_472.py:83
  Description: unverändert aus Runde 1: `"STOP" in _text(path)`, zweites Vorkommen `STOPs` trägt den Test, wenn der Bug-Schritt-STOP fehlt.
  Spec requirement: AC-3 — Spec gibt aber „nur Marker `STOP` in 00-intake“ ausdrücklich vor.
  Conflict: spec-konform, geringere Fangkraft; bewusst belassen.
  Remediation: optional `**STOP**` als Token.

Finding:
  ID: F003
  Severity: LOW
  Category: edge_case
  Code reference: tests/test_kontext_haushalt.py:353
  Description: unverändert aus Runde 1: `Explore` kommt in templates/agent_orchestration.md mehrfach vor; der Nachschlage-Agent selbst ist nicht einzeln gesichert.
  Spec requirement: AC-3 — Spec: „nur `Explore` als Agententyp“.
  Conflict: spec-konform; bewusst belassen.
  Remediation: optional Zählung.

Finding:
  ID: F004
  Severity: LOW
  Category: edge_case
  Code reference: tests/test_autonomy_kette_472.py:130
  Description: `re.search(r"^#{1,6} ", rest, re.MULTILINE)` beendet den Auto-Block an jeder Zeile, die mit `#` plus Leerzeichen beginnt. Probe R1: eine neue Unterüberschrift innerhalb des Auto-Blocks (vor Punkt 3) macht alle drei Doku-Tests rot, obwohl alle Schnittstellen vorhanden sind; ebenso ein Bash-Kommentar in Spalte 0 im auto-ship-Codeblock (Regex ignoriert Code-Fences). Umbenennen bestehender Überschriften (R3, Umformulierungsprobe) bleibt grün.
  Spec requirement: AC-2 — harmlose Änderungen ohne Schnittstellenbezug sollen die Tests nicht brechen.
  Conflict: Umstrukturieren (nicht Umformulieren) bricht laut; keine stumme Lücke. Der Endschnitt ist heute entbehrlich, weil hinter Zeile 620 keines der geprüften Tokens mehr vorkommt.
  Remediation: optional Endschnitt weglassen (Rest ab auto-ship bis Dateiende) oder nur `##`/`###` außerhalb von Code-Fences als Ende werten. Kein Merge-Blocker.

## Confirmations

Confirmation:
  AC: AC-1
  Code reference: tests/test_autonomy_kette_472.py:65
  Evidence: Streichung test_human_gates_named mit Kommentar und Verweis auf streichungen.md.
  Status: CONFIRMED

Confirmation:
  AC: AC-1
  Code reference: tests/test_wakeup_blocks.py:143
  Evidence: Streichung mit Kommentar; TaskList-/TaskStop-Tests bleiben (Zeile 148 ff.).
  Status: CONFIRMED

Confirmation:
  AC: AC-1
  Code reference: tests/test_session_register_docs_120_121.py:23
  Evidence: Kennzeichnung `# Wortlaut bewusst festgeschrieben (#817)` am Ausgabeblock-Anker; AC-18 gestrichen (Docstring Zeile 1).
  Status: CONFIRMED

Confirmation:
  AC: AC-1
  Code reference: tests/test_clear_checkpoint_blocks.py:67
  Evidence: Kennzeichnung `# Wortlaut bewusst festgeschrieben (#817)`, Parser #597 liest „Ausgabe“.
  Status: CONFIRMED

Confirmation:
  AC: AC-2
  Code reference: tests/test_autonomy_kette_472.py:150
  Evidence: kein Zeichenfenster, kein Prosa-Anker; Umformulierungsprobe normal und --streng je 314 passed, ROT 0; R3/R4/R5 grün.
  Status: CONFIRMED

Confirmation:
  AC: AC-2
  Code reference: tests/test_auto_chain_flat_662.py:491
  Evidence: Absatzzählung und Herdr-Prosa-Verbote weg; Umformulierungsprobe grün.
  Status: CONFIRMED

Confirmation:
  AC: AC-2
  Code reference: tests/test_handoff_667.py:525
  Evidence: Tokens im ganzen Befehlstext, kein Abschnittsschnitt; Umformulierungsprobe grün.
  Status: CONFIRMED

Confirmation:
  AC: AC-3
  Code reference: tests/test_autonomy_kette_472.py:123
  Evidence: F001-Fix; M1, M2, M3, M13 als Ein-Vorkommen-Mutation jeweils rot.
  Status: CONFIRMED

Confirmation:
  AC: AC-3
  Code reference: tests/test_handoff_668.py:161
  Evidence: nur `HANDOFF_DONE=`; Schnittstellenprobe rot (Runde 1).
  Status: CONFIRMED

Confirmation:
  AC: AC-3
  Code reference: tests/test_handoff_workspace_743.py:631
  Evidence: Flags `--start`/`--same` und Sync-Check; M12 rot (Runde 1).
  Status: CONFIRMED

Confirmation:
  AC: AC-3
  Code reference: tests/test_fix_774_handoff_doppelstart.py:331
  Evidence: `CHAIN=` und #774 im CHANGELOG; M9 rot (Runde 1).
  Status: CONFIRMED

Confirmation:
  AC: AC-3
  Code reference: tests/test_context_stop_658.py:384
  Evidence: chain-Aufruf, `` `stop` ``, ❗Du-Zeile, Verbot `CONTEXT_CUT=on`; M8 rot (Runde 1).
  Status: CONFIRMED

Confirmation:
  AC: AC-3
  Code reference: tests/test_rueckbau_autoclear_663.py:550
  Evidence: Verbotsliste nur Code-Tokens, #663 im CHANGELOG; Entzug rot (Runde 1).
  Status: CONFIRMED

Confirmation:
  AC: AC-3
  Code reference: tests/test_kontext_haushalt.py:336
  Evidence: nur `workflow.py batch`; Entzug rot (Runde 1).
  Status: CONFIRMED

Confirmation:
  AC: AC-3
  Code reference: tests/test_naechster_vorschlag_589.py:779
  Evidence: SUGGEST_*/FOOTER= in ganzer Datei, Sync-Check, #589; Entzug rot (Runde 1).
  Status: CONFIRMED

Confirmation:
  AC: AC-3
  Code reference: tests/test_session_model_759.py:225
  Evidence: `session_model`, `/20-analyse`, `/30-write-spec`; Entzug rot (Runde 1).
  Status: CONFIRMED

Confirmation:
  AC: AC-3
  Code reference: tests/test_session_register_docs_120_121.py:53
  Evidence: Claim vor Ausgabeblock-Kopf; M6 rot (Runde 1).
  Status: CONFIRMED

Confirmation:
  AC: AC-4
  Code reference: tests/test_autonomy_kette_472.py:17
  Evidence: Diff außerhalb tests/ und CHANGELOG nur Versionszeilen 4.48.21; core/, templates/, docs/befehle, config.yaml unverändert (Runde 2 erneut geprüft).
  Status: CONFIRMED

Confirmation:
  AC: AC-5
  Code reference: tests/test_autonomy_kette_472.py:134
  Evidence: volle Suite `-n 4` in Wegwerf-Kopie: 5025 passed, 7 skipped, 0 failed (Worktree, `-n 4`, 254 s); zusätzlich Wegwerf-Kopie ohne .git: 5016 passed, 6 failed, 10 skipped, die 6 Fehlschläge brauchen ein Git-Repo und laufen im Worktree einzeln grün (6 passed).
  Status: CONFIRMED

## Herkunft der Vorbedingungen

kein Sprachprofil konfiguriert (`precondition_origins.default_lang`)

## Verdict

═══════════════════════════════════════
VERDICT: VERIFIED
═══════════════════════════════════════
Die Umsetzung hat die zweite Adversary-Runde bestanden.
Tests: 5025 passed, 7 skipped, 0 failed (Worktree, `-n 4`, 254 s); zusätzlich Wegwerf-Kopie ohne .git: 5016 passed, 6 failed, 10 skipped, die 6 Fehlschläge brauchen ein Git-Repo und laufen im Worktree einzeln grün (6 passed)
F001 (HIGH) behoben: Ein-Vorkommen-Mutationen M1, M2, M3, M13 im Auto-Block jeweils rot.
Offen, nicht blockierend: F002, F003 (LOW, spec-vorgegeben), F004 (LOW, Endschnitt an jeder `#`-Zeile bricht bei neuer Unterüberschrift im Auto-Block laut rot).
Regressionen: keine gefunden
Checkliste: 5/5 Punkte belegt

## Geprüfte Dateien

- sha256:5e54f82a4650220dff297ef1d74bcf423440170885eb9cc64a08d67df9ba4d4b  tests/test_auto_chain_flat_662.py
- sha256:939c5c84233a31eab76db5e1a433bc084111ee7a19b1372ee6b3b5ecc5459c43  tests/test_autonomy_kette_472.py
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
- blob:8886c5e9e9690ee0148310dd2d3fa534256a7d89  tests/test_autonomy_kette_472.py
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
- fp:7b0f6c26638ad915b5295e6a82cd2cf66241e1ce21f73e31e29c120ef8d528a2  tests/test_autonomy_kette_472.py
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

## Geprüfte Dateien

- sha256:5e54f82a4650220dff297ef1d74bcf423440170885eb9cc64a08d67df9ba4d4b  tests/test_auto_chain_flat_662.py
- sha256:939c5c84233a31eab76db5e1a433bc084111ee7a19b1372ee6b3b5ecc5459c43  tests/test_autonomy_kette_472.py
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
- blob:8886c5e9e9690ee0148310dd2d3fa534256a7d89  tests/test_autonomy_kette_472.py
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
- fp:7b0f6c26638ad915b5295e6a82cd2cf66241e1ce21f73e31e29c120ef8d528a2  tests/test_autonomy_kette_472.py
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
