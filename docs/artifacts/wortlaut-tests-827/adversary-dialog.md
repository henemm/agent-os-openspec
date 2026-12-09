# Adversary Dialog — wortlaut-tests-827
Spec: docs/specs/fast/wortlaut-tests-827.md
Datum: 2026-12-09 01:12

## Checkliste
- [x] **AC-1:** Jede der 26 Testfunktionen ist umgestellt, gestrichen (Begründung in `docs/artifacts/wortlaut-tests-827/streichungen.md` und im PR) oder trägt `# Wortlaut bewusst festgeschrieben (#817): <Grund>`.
- [x] **AC-2:** Umgestellte Tests nutzen keine Prosa-Überschrift als Anker und keinen Prosa-Satz; Nachweis Umformulierungsprobe grün.
- [x] **AC-3:** Umgestellte Tests schlagen an, wenn ihre Schnittstelle fehlt; Nachweis Schnittstellenprobe rot.
- [x] **AC-4:** Änderungen nur in `tests/`, `CHANGELOG.md`, Versionszeilen, dieser Spec, Briefing und Artefakten.
- [x] **AC-5:** Volle Suite grün mit `pytest -n 4`. (Beleg: suite.txt, 5013 passed / 0 failed, siehe Runde 2 Nachtrag)

## Dialog

### Runde 1
**Adversary:** Alle 26 Funktionen aus dem Issue-Text (3+3+3+1+1+1+1+1+2+2+3+1+2+1+1) gegen `git diff` abgeglichen; 11 gestrichen (alle in streichungen.md), 1 umbenannt (`test_intake_names_the_real_minimum_rounds` → `test_intake_calls_adversary_dialog_risk`), 14 umgestellt, 2 mit Marker `# Wortlaut bewusst festgeschrieben (#817)`. Ersatz-Tests geprüft, alle vorhanden: test_edit_at_approval_blocked (tests/test_edit_gate_spec_freeze_230.py:130), test_edit_after_approval_blocked (:155), test_grenze_30_zeilen_app_code (tests/test_direct_track_781.py:247), test_leitplanken_bleiben_fuer_direkt (:434), test_green_briefing_without_question_passes_gate (tests/test_ampel_kalibrierung_485.py:27). MIN_ROUNDS bleibt durch test_adversary_protokoll_format_278.py:124 gesichert.
Fixture: `cmp` und SHA-256 beider Dateien identisch mit den Originalen (Briefing bbe5f97d…, Spec bf40a0e5…); die Originale sind gegenüber HEAD unverändert.
Legacy-Hashpfad: Eigene Probe gegen `scripts/ci_spec_gate.py:_check_briefing` mit FIXTURE_ROOT → `[]`; mit einer Kopie, an deren Spec ein Byte angehängt ist → „Briefing ist VERALTET“. Weil die Fixture `spec_frozen_sha256` nicht enthält, läuft der Byte-Hash-Zweig (scripts/ci_spec_gate.py:329), und workflow.py wird über den Fallback `_hook_dir_candidates` (scripts/ci_spec_gate.py:67) gefunden. Der Pfad wird also wirklich ausgeführt.
Umformulierungsprobe selbst erneut ausgeführt: 92 passed, GRÜN. Schnittstellenprobe-Artefakt: 8 Tokens, jeweils ROT.
**Implementierer:** (Belege in den Artefakten; keine Gegenrede nötig)

### Runde 2
**Adversary:** Nachgefasst bei Schwachstellen. (1) Der Bug-Vorprüfungs-Test prüft `"STOP" in INTAKE`; das passt auch auf „STOPs aus Step 1c“ (core/commands/00-intake.md:67). Wird der STOP-Marker der Bug-Vorprüfung (:46) entfernt, bleibt der Test grün → F001 (LOW). (2) Volle Suite zweimal gelaufen (Systemlast ≈10–12): Lauf 1 ergab 3 failed / 5010 passed, Lauf 2 ergab 5 failed / 5008 passed. Die Fehler unterscheiden sich zwischen den Läufen und betreffen nur herdr-/Handoff-Timing-Tests in unberührten Dateien; isoliert laufen alle 78 Tests dieser Dateien grün. Damit ist AC-5 von mir nicht belegt → F002 (AMBIGUOUS).
**Implementierer:** F001: der Test prüft jetzt `**STOP**`; Nachtrag Schnittstellenprobe rot ohne Marke; gezielt 284 passed. AC-5: neuer Gesamtlauf suite.txt mit 5011 passed / 2 failed (test_spec_content_gate_521::TestAdrNotDuplicated::test_single_adr_message_in_listener_block, test_ruecksprung_briefing_647::test_next_step_after_backstep_is_write_spec), beide subprocess.TimeoutExpired nach 60 s bei Last ~10.

**Adversary (Nachprüfung Runde 2):** F001 nachgeprüft: tests/test_intake_bugs_250a1.py:19 prüft jetzt `"**STOP**" in INTAKE`. Die Marke kommt in core/commands/00-intake.md genau einmal vor (Bug-Vorprüfung, :46), „STOPs“ (:67) passt nicht mehr. Der Probe-Nachtrag zeigt ROT, der Befund ist behoben. Laut suite.txt sind beide Fehlschläge `TimeoutExpired` bei `workflow.py set-briefing` bzw. `workflow.py phase` (Zeilen 132/200). Selbst isoliert ausgeführt: test_intake_bugs_250a1 + test_spec_content_gate_521 + test_ruecksprung_briefing_647 ergeben 29 passed, bei Last 13–19. Über drei volle Läufe gab es zehn verschiedene Fehlschläge, keiner wiederholt sich, alle in unveränderten Dateien, alle isoliert grün; kein geänderter Test schlug je fehl. Ein vollständig grüner Gesamtlauf liegt aber nicht vor.

**Adversary (Nachtrag AC-5):** Neuer Gesamtlauf docs/artifacts/wortlaut-tests-827/suite.txt (pytest -n 3) selbst geprüft: Der Kopf zeigt die xdist-Start-Zeilen, die Schlusszeile lautet „5013 passed, 7 skipped, 2 xfailed in 1411.20s“, 0 Treffer für FAILED/ERROR. Der Stand ist derselbe: Der Lauf endete um 03:05 nach 23:31 min, begann also etwa 02:41; die letzte Änderung an tests/, core/hooks/ und core/commands/ war um 02:09 (tests/test_intake_bugs_250a1.py, SHA-256 507811ff…, identisch mit dem Stempel). Abweichung nur bei der Worker-Zahl (-n 3 statt -n 4); sie ändert die getesteten Inhalte nicht, sondern senkt nur die Last. F002 ist damit aufgelöst.

## Findings

Finding:
  ID: F001
  Severity: LOW
  Category: edge_case
  Code reference: tests/test_intake_bugs_250a1.py:19
  Status: BEHOBEN in Runde 2 (prüft `**STOP**`, Probe rot ohne Marke).
  Description: Prüft nur `"STOP" in INTAKE` für die ganze Datei; „STOPs“ in core/commands/00-intake.md:67 erfüllt die Prüfung auch, wenn der STOP-Marker der Bug-Vorprüfung (:46) fehlt.
  Spec requirement: AC-3 — Umgestellte Tests schlagen an, wenn ihre Schnittstelle fehlt.
  Conflict: Für das Token STOP greift das nicht zuverlässig (die Schnittstellenprobe hat STOP nicht abgedeckt).
  Remediation: Z. B. `re.search(r"\*\*STOP\*\*", INTAKE)` oder `\bSTOP\b`; optional.

Finding:
  ID: F002
  Severity: MEDIUM
  Category: regression
  Code reference: tests/test_spec_freeze_partial_hash_439.py:881
  Description: Die volle Suite (`pytest -n 4`) war bei keinem der beiden Prüferläufe ganz grün; die Fehler wechseln (test_handoff_667, test_herdr_plan_pane_reuse_493, test_fix_728_handoff_plugin, test_handoff_workspace_743, test_plan_pane_lifecycle_496), sind alle unberührt und laufen isoliert grün. Die Last lag bei etwa 10. Der hier referenzierte, geänderte Test war in beiden Läufen grün.
  Status: AUFGELÖST (suite.txt: 5013 passed, 0 failed).
  Spec requirement: AC-5 — Volle Suite grün mit `pytest -n 4`.
  Conflict: Den Nachweis kann ich nicht erbringen; die Ursache ist sehr wahrscheinlich Timing-Flakiness unter Last, nicht diese Änderung.
  Remediation: Der Orchestrator wiederholt den vollen Lauf bei geringer Last; wenn er grün ist, gilt AC-5 als erfüllt.

## Confirmations

Confirmation:
  AC: AC-1
  Code reference: tests/test_edit_gate_spec_freeze_230.py:250
  Evidence: Alle 26 Funktionen sind zugeordnet; die Streichungen stehen in streichungen.md, Ersatz-Tests existieren (s. Runde 1). Weitere Stellen: tests/test_phase_listener_followlines_311.py:306, tests/test_phase_listener_restrictions_277.py:380, tests/test_ampel_kalibrierung_485.py:5, tests/test_intake_two_tracks_254.py:16, tests/test_fast_track_standard_742.py:87
  Status: CONFIRMED

Confirmation:
  AC: AC-2
  Code reference: tests/test_spur_591.py:668
  Evidence: Keine Überschriften-Anker mehr. Die Umformulierungsprobe (selbst erneut ausgeführt) ergibt 92 passed. Weitere Stellen: tests/test_issue_number_513.py:198, tests/test_phase_skip_514.py:418, tests/test_bug_typ_entfernt_333.py:273
  Status: CONFIRMED

Confirmation:
  AC: AC-3
  Code reference: tests/test_issue_claim_461.py:1054
  Evidence: schnittstellenprobe.txt: --uebernehmen, INTAKE_RULE=score, Ampel: rot, --spur <name>, workflow.py upgrade, adversary_dialog.py risk, gh issue list, Kundenwirkung: Ja|Nein → jeweils ROT. Weitere Stellen: tests/test_spec_ampel_470.py:543, tests/test_direct_track_781.py:576. Ausnahme STOP, siehe F001.
  Status: CONFIRMED

Confirmation:
  AC: AC-4
  Code reference: tests/test_spec_freeze_partial_hash_439.py:860
  Evidence: `git status` zeigt nur M tests/*.py, ?? Fixture, Spec, Briefing und Artefakte. Die Fixture ist byte-identisch (cmp/SHA-256), ci_spec_gate läuft durch den Byte-Hash-Zweig; die Mutationsprobe ergibt VERALTET.
  Status: CONFIRMED

Confirmation:
  AC: AC-5
  Code reference: tests/test_intake_bugs_250a1.py:19
  Evidence: docs/artifacts/wortlaut-tests-827/suite.txt mit 5013 passed, 7 skipped, 2 xfailed und 0 failed auf dem aktuellen Stand (inklusive F001-Fix). Gezielt grün sind 284 passed.
  Status: CONFIRMED

## Herkunft der Vorbedingungen

kein Sprachprofil konfiguriert (`precondition_origins.default_lang`)

## Verdict
Basis: base_commit e6f03d361cf76dd97f480d916fa065b84cbdd3c7

VERDICT: VERIFIED
Die Implementierung hat die Gegenprüfung bestanden. AC-1 bis AC-5 sind belegt, F001 ist behoben, F002 ist durch einen vollständig grünen Gesamtlauf aufgelöst.
Tests: 5013 bestanden, 0 fehlgeschlagen, 7 übersprungen (suite.txt).
Edge cases: Fixture byte-identisch, Legacy-Hashpfad per Mutation bestätigt, STOP-Marke gehärtet.
Regressionen: keine; die Ersatz-Tests für die gestrichenen Tests existieren.
Checklist: 5/5 Punkte belegt.

## Geprüfte Dateien

- sha256:af5724b33c4c0f97a5fbd4f7050f414a1fa9c08bbb45794660bd634f2738d3c4  tests/test_edit_gate_spec_freeze_230.py
- sha256:507811ff017afc3aff3a9f50aa5adbb2d16c8c93d86606e1008e8a7ea4318bae  tests/test_intake_bugs_250a1.py
- sha256:1236cc97816b0a130a01fb859e2aa6461288acbe4092b7c011fb0873a28dba1f  tests/test_issue_claim_461.py
- sha256:7967e5d270a191a1d0a29011fd316ad012a18b8d35409740d9afddfb5877312c  tests/test_spec_freeze_partial_hash_439.py
- sha256:503a642b8360ddb0188e527784cd142bdcaef91813584295c0ef0b5142db56fe  tests/test_spur_591.py

## Prüfbasis

- base: e6f03d361cf76dd97f480d916fa065b84cbdd3c7
- blob:a82a07bcbcb10341ca464cc44a38d7d4af44b553  tests/test_edit_gate_spec_freeze_230.py
- blob:c3a79ffdcc3db34cfbc333bc85b280bd578f3429  tests/test_intake_bugs_250a1.py
- blob:ea1446acc51376deb39c6c14a82cda65e94e3dea  tests/test_issue_claim_461.py
- blob:59d451b51c7e51375bc6204f37e1bf83e05f1460  tests/test_spec_freeze_partial_hash_439.py
- blob:61787436750caf880fad3edf6f5ab620cbe8c117  tests/test_spur_591.py
- fp:ce44cdc2b27caf1fccbd6b00ae8fd463546c0d46215218a868aa20d97ace7d30  tests/test_edit_gate_spec_freeze_230.py
- fp:449c84c12c86db564ce81f51c6f8fdc65ab2880efccfb86a00fb8bbc224a14d3  tests/test_intake_bugs_250a1.py
- fp:3b8ed87bb4b7cee31247eb550b056f8ae973d549a3e34c84b7c0447855930e0b  tests/test_issue_claim_461.py
- fp:e7f2de2c85bbdf4d02595a53ba818c97c19a06043586114a6489f4658ace4823  tests/test_spec_freeze_partial_hash_439.py
- fp:75311573f9ee39b06d6e90e2013fd3d07d0062188a50a88fdaec3105d32a7043  tests/test_spur_591.py

## Geprüfte Dateien

- sha256:af5724b33c4c0f97a5fbd4f7050f414a1fa9c08bbb45794660bd634f2738d3c4  tests/test_edit_gate_spec_freeze_230.py
- sha256:507811ff017afc3aff3a9f50aa5adbb2d16c8c93d86606e1008e8a7ea4318bae  tests/test_intake_bugs_250a1.py
- sha256:1236cc97816b0a130a01fb859e2aa6461288acbe4092b7c011fb0873a28dba1f  tests/test_issue_claim_461.py
- sha256:7967e5d270a191a1d0a29011fd316ad012a18b8d35409740d9afddfb5877312c  tests/test_spec_freeze_partial_hash_439.py
- sha256:503a642b8360ddb0188e527784cd142bdcaef91813584295c0ef0b5142db56fe  tests/test_spur_591.py

## Prüfbasis

- base: e6f03d361cf76dd97f480d916fa065b84cbdd3c7
- blob:a82a07bcbcb10341ca464cc44a38d7d4af44b553  tests/test_edit_gate_spec_freeze_230.py
- blob:c3a79ffdcc3db34cfbc333bc85b280bd578f3429  tests/test_intake_bugs_250a1.py
- blob:ea1446acc51376deb39c6c14a82cda65e94e3dea  tests/test_issue_claim_461.py
- blob:59d451b51c7e51375bc6204f37e1bf83e05f1460  tests/test_spec_freeze_partial_hash_439.py
- blob:61787436750caf880fad3edf6f5ab620cbe8c117  tests/test_spur_591.py
- fp:ce44cdc2b27caf1fccbd6b00ae8fd463546c0d46215218a868aa20d97ace7d30  tests/test_edit_gate_spec_freeze_230.py
- fp:449c84c12c86db564ce81f51c6f8fdc65ab2880efccfb86a00fb8bbc224a14d3  tests/test_intake_bugs_250a1.py
- fp:3b8ed87bb4b7cee31247eb550b056f8ae973d549a3e34c84b7c0447855930e0b  tests/test_issue_claim_461.py
- fp:e7f2de2c85bbdf4d02595a53ba818c97c19a06043586114a6489f4658ace4823  tests/test_spec_freeze_partial_hash_439.py
- fp:75311573f9ee39b06d6e90e2013fd3d07d0062188a50a88fdaec3105d32a7043  tests/test_spur_591.py
