# Adversary Dialog — fix-1072-anzeige-auto-modus
Spec: docs/specs/modules/anzeige-auto-modus-fehlschlag.md
Datum: 2026-12-17 09:37

## Checkliste
- [x] **Input:** Workflow-Stand, Autonomie, Deploy-Einstellungen, Auftrag.
- [x] **Output:** Eine Endzeile für Chat, Plan und Seitenleiste; Token `next` und `wartet`.
- [x] **Side effects:** `deploy-status` aktualisiert im autonomen Auto-Modus die Seitenleiste.
- [x] **AC-1:** Given Auto-Modus und eine Matrix aus allen Phasen, `ship_status`- und `deploy_status`-Werten, `autonomous` an und aus, Auftrag mit nächstem Issue, `/00-intake` und Rückfall / When `end_state` rechnet / Then enthält keine ❗-Zeile ein Muster `/NN-`, mit der einzigen Ausnahme `/70-deploy` ohne `autonomous` (für Claude gesperrt).
- [x] **AC-2:** Given Auto-Modus, Phase 8, `ship_status: failed` mit jeder Notiz aus der Tabelle, einer unbekannten und keiner Notiz / When `end_state` und `render_plan` rechnen / Then steht wörtlich die ⏳-Zeile aus Abschnitt 2 mit dem zugeordneten bzw. ohne Grund, ohne Rohtext, mit `cmd` `/60-validate #N`.
- [x] **AC-3:** Given Auto-Modus, `ship_status: failed` und ein Vermerk mit `waiting_at >= ship_at` / When `end_state` rechnet / Then erscheint ⏳ mit dem Vermerk (Fall „Auslieferung rot, Sitzung wartet auf Wiederholung“).
- [x] **AC-4:** Given Auto-Modus, gescheiterte Auslieferung bzw. gescheitertes Deploy und ein Vermerk ohne `waiting_at` oder älter als der Fehlschlag / When `end_state` und `build_report` rechnen / Then erscheint „Claude behebt …“, `next` trägt den Befehl, `wartet` und `wartet_bis` sind leer.
- [x] **AC-5:** Given Auto-Modus, `deploy.autonomous`, `deploy_status: failed` / When `end_state` rechnet / Then steht die ⏳-Deploy-Zeile mit `cmd` `/70-deploy #N`; ein neuerer Vermerk geht vor.
- [x] **AC-6:** Given Auto-Modus ohne `autonomous`, Deploy offen bzw. gescheitert / When `end_state` und `build_report` rechnen / Then entsprechen Zeile, Art und `cmd` dem heutigen Stand (`❗ Du: /70-deploy #N`), und `build_report` liefert `None`, sodass der Dirigent nichts anstößt.
- [x] **AC-7:** Given ausgeliefert, nicht abgeschlossen; nächstes Issue ohne Autarkie; Schritt `/00-intake` mit und ohne Nummer / When `end_state` im Auto-Modus rechnet / Then stehen wörtlich die Zeilen aus Abschnitt 2.
- [x] **AC-8:** Given Modus `manual` und dieselben Fälle wie AC-2 bis AC-7, auch mit Vermerk / When `end_state`, `build_report` und `deploy-status` laufen / Then entsprechen Zeilen, Art, `cmd` und Tokens dem heutigen Stand, und `deploy-status` meldet nichts an die Seitenleiste.
- [x] **AC-9:** Given eine ruhende Sitzung mit den Tokens aus `build_report` nach gescheiterter Auslieferung / When der Dirigent über mehrere Takte plant / Then stößt er nach fünf Minuten genau einmal `/60-validate #N` an, danach nur `melden_haenger`.
- [x] **AC-10:** Given Auto-Modus, `autonomous`, archivierter Workflow in Phase 8 / When `deploy-status failed` läuft / Then wird an die Seitenleiste gemeldet, der Stand ist `DEPLOY` mit `next` `/70-deploy #N`, `phase_schluessel` wertet ihn nicht als fertig, und der Dirigent stößt genau einmal an; `running` leert `next`, `done` räumt die Leiste; bei anderem aktiven Workflow wird nichts gemeldet.
- [x] **AC-11:** Given eine ruhende Sitzung mit gescheiterter Auslieferung und neuerem Vermerk / When der Dirigent plant / Then entsteht keine Aktion `anstossen`.
- [x] **AC-12:** Given die geänderten Befehlstexte und die Anleitungen / When sie gelesen werden / Then beschreiben `60-validate` und `70-deploy` samt Skills das Selbstbeheben, und `docs/bedienung.md` sowie `docs/dirigent.md` nennen das Verhalten im Auto-Modus.

## Dialog

### Runde 1
**Adversary:** Beweis je Punkt: gezielte Tests (996 passed, 7 skipped, adversary-test-output.txt), eigene Matrix neu gegen f0fc54a6 und Probeläufe mit erfundenen Daten.

Confirmation:
  AC: Input
  Code reference: core/hooks/workflow.py:813
  Evidence: Stand, autonomous, deploy, Queue, auto_mode gehen als Argumente ein; Matrix über alle Werte ohne Ausnahme.
  Status: CONFIRMED

Confirmation:
  AC: Output
  Code reference: core/hooks/herdr_bridge.py:294
  Evidence: Eine Zeile aus end_state; next/wartet aus derselben Rechnung (Matrix, E2E).
  Status: CONFIRMED

Confirmation:
  AC: Side effects
  Code reference: core/hooks/workflow.py:6394
  Evidence: E2E mit Attrappe: Meldung nur auto+autonomous, nicht bei anderem aktiven Workflow; kaputtes herdr: Exit 0, Stand geschrieben.
  Status: CONFIRMED

Confirmation:
  AC: AC-1
  Code reference: core/hooks/workflow.py:740
  Evidence: Eigene Matrix (Phasen x ship x deploy x Extras x Queue): 0 Du-Zeilen mit /NN- außer /70-deploy ohne autonomous.
  Status: CONFIRMED

Confirmation:
  AC: AC-2
  Code reference: core/hooks/workflow.py:537
  Evidence: Alle sechs Notizen aus scripts/ship.py treffen die Tabelle; None, Liste, AC-x ergeben keinen Grund; kein Rohtext.
  Status: CONFIRMED

Confirmation:
  AC: AC-3
  Code reference: core/hooks/workflow.py:857
  Evidence: Vermerk mit waiting_at >= ship_at geht vor, Zeitzonen (+01:00 gegen Z) korrekt verglichen.
  Status: CONFIRMED

Confirmation:
  AC: AC-4
  Code reference: core/hooks/workflow.py:554
  Evidence: Ohne, leerer, falsch typisierter oder älterer waiting_at: Claude behebt, wartet leer.
  Status: CONFIRMED

Confirmation:
  AC: AC-5
  Code reference: core/hooks/workflow.py:625
  Evidence: failed+autonomous ergibt die Deploy-Zeile mit /70-deploy; neuerer Vermerk geht vor (E2E).
  Status: CONFIRMED

Confirmation:
  AC: AC-6
  Code reference: core/hooks/herdr_bridge.py:328
  Evidence: Differenz-Matrix: auto ohne autonomous liefert in Phase 8 ohne offene Auslieferung wie bisher None.
  Status: CONFIRMED

Confirmation:
  AC: AC-7
  Code reference: core/hooks/workflow.py:725
  Evidence: Wortlaut durch Tests und Probe belegt; Direkt-Weg nach Auslieferung trägt /00-intake als cmd.
  Status: CONFIRMED

Confirmation:
  AC: AC-8
  Code reference: core/hooks/workflow.py:782
  Evidence: 152064 end_state-Vergleiche manual alt/neu: 0 Abweichungen; build_report manual: 0 Abweichungen.
  Status: CONFIRMED

Confirmation:
  AC: AC-9
  Code reference: core/hooks/herdr_bridge.py:268
  Evidence: Test und eigene Takt-Simulation: ein Anstoß je Ruhephase, dann melden_haenger.
  Status: CONFIRMED

Confirmation:
  AC: AC-10
  Code reference: core/hooks/herdr_bridge.py:314
  Evidence: E2E: DEPLOY mit next /70-deploy, running mit leerem next, done räumt, anderer Workflow aktiv: nichts.
  Status: CONFIRMED

Confirmation:
  AC: AC-11
  Code reference: core/hooks/herdr_bridge.py:294
  Evidence: waiting-Zeile ohne cmd lässt wartet stehen; _anstoss_aktion bricht bei wartet ab.
  Status: CONFIRMED

Confirmation:
  AC: AC-12
  Code reference: core/commands/60-validate.md:90
  Evidence: 60-validate, 70-deploy samt Skills, docs/bedienung.md, docs/dirigent.md nennen das Verhalten (Test grün, gelesen).
  Status: CONFIRMED

**Implementierer:** nicht beteiligt (Kontext-Isolation).

### Runde 2
**Adversary:** Angriff auf Zeitvergleich, Typen, fail-open, Dirigent-Zusammenspiel, Befehlstexte.

Finding:
  ID: F001
  Severity: LOW
  Category: edge_case
  Code reference: core/hooks/workflow.py:554
  Description: _note_is_newer vergleicht naive Ortszeit (_parse_time). Europe/Berlin, ship_at 01:10Z, waiting_at 00:40Z am 2027-10-31: der 30 Minuten ältere Vermerk gilt als neuer. Extremwert 0001-01-01+05:00 wirft OverflowError.
  Spec requirement: AC-4
  Conflict: Nur in der doppelten Stunde der Zeitumstellung verdeckt ein alter Vermerk den Fehlschlag.
  Remediation: Zeitzonenbehaftete Werte direkt bzw. per timestamp() vergleichen.

Finding:
  ID: F002
  Severity: LOW
  Category: anti_pattern
  Code reference: docs/dirigent.md:62
  Description: Die Anleitung verspricht den Anstoß nach gescheitertem Deploy. Nach Merge mit Closes #N ist das Issue geschlossen; _sitzung_aktion liefert dann schliessen (core/hooks/dirigent.py:204, Probe).
  Spec requirement: AC-12 / Known Limitations
  Conflict: Die Spec nennt die Grenze, die Anleitung nicht.
  Remediation: Einschränkung in der Anleitung ergänzen.

Finding:
  ID: F003
  Severity: LOW
  Category: anti_pattern
  Code reference: core/commands/60-validate.md:96
  Description: 'Immer menschlich bleiben ... Deploy' steht unverändert neben dem neuen Satz, dass Claude bei deploy.autonomous selbst deployt und behebt.
  Spec requirement: Abschnitt 5
  Conflict: Widersprüchliche Anweisung.
  Remediation: 'Deploy' zu 'Deploy ohne deploy.autonomous' präzisieren.

Beobachtungen (spec-konform, keine Befunde):
- Dirigent: arbeitet die Sitzung nach dem Anstoß und ruht wieder bei weiter offenem Fehlschlag, wird erneut angestoßen (3 von 3 Zyklen; Known Limitation).
- Deploy-Befund AC-N: Zeile und Anstoß nennen /70-deploy, auch wenn laut 70-deploy der BROKEN-Weg dran ist.
- Vermerk und Fehlschlag in derselben Sekunde: Vermerk zählt als neuer (spec: >=).

**Implementierer:** nicht beteiligt.

### Runde 3
**Adversary:** Nachbesserung nach rotem Volltest (Befehlstexte gekürzt, test_handoff_667, docs/dirigent.md, Generat). Die Änderungen lagen beim Prüfen unstaged im Arbeitsbaum (git diff --cached leer). Tests mit Bezug zu Befehlstexten, footer_gate und end_state: 2380 passed, 1 failed, 7 skipped (adversary-test-output.txt).

Finding:
  ID: F004
  Severity: HIGH
  Category: regression
  Code reference: core/commands/70-deploy.md:42
  Description: Beim Kürzen wurde `endstate <name>` zu `endstate <N|name>`. tests/test_nacharbeit_555.py::test_command_texts_chain_only_on_auftrag_and_skills_synced ist rot (AssertionError auf core/commands/70-deploy.md).
  Spec requirement: Definition of Done: Regressionslauf grün
  Conflict: Schnittstelle des Befehlstexts gebrochen.
  Remediation: Wortlaut `workflow.py endstate <name>` wiederherstellen (core, Skill, Alias), Budget anderswo sparen.

Finding:
  ID: F005
  Severity: MEDIUM
  Category: regression
  Code reference: core/commands/60-validate.md:88
  Description: Der Verweis '(Git-Policy der Projekt-CLAUDE.md sticht)' ist entfallen; der Befehlstext nennt den Vorrang nirgends mehr, er steht nur noch im Hintergrund (docs/befehle/60-validate.md:617, dort für AUTO_SHIP=off). Kein Test sichert ihn.
  Spec requirement: #472/#525, keine Breaking Changes
  Conflict: Bestehende Regel aus dem Pflichttext verloren.
  Remediation: Kurzform 'Projekt-Git-Policy sticht' wieder aufnehmen.

Finding:
  ID: F006
  Severity: LOW
  Category: spec_violation
  Code reference: core/commands/60-validate.md:90
  Description: Der Satz 'Die ❗-Zeile bleibt Entscheidung, Freigabe und override vorbehalten' ist gestrichen.
  Spec requirement: Abschnitt 5 nennt ihn ausdrücklich
  Conflict: Nur noch sinngemäß durch Zeile 95 gedeckt; das Verhalten erzwingt end_state.
  Remediation: Kurz ergänzen oder Abschnitt 5 anpassen.

Confirmation:
  AC: AC-7
  Code reference: tests/test_handoff_667.py:54
  Evidence: YOU_548 entspricht wörtlich Abschnitt 2 (autark False, Auto-Modus); Test grün.
  Status: CONFIRMED

Confirmation:
  AC: AC-7 footer_gate
  Code reference: core/hooks/footer_gate.py:47
  Evidence: Frage-Zeile enthält keinen Slash-Befehl, _check_du_line wird nicht aufgerufen; test_endstate_unchanged prüft Exit 0, grün.
  Status: CONFIRMED

Confirmation:
  AC: AC-12
  Code reference: core/commands/70-deploy.md:32
  Evidence: Selbstbeheben samt rollback-Vorbehalt und Deploy-Grenze weiterhin genannt; AC-12-Test und Skill-Sync grün.
  Status: CONFIRMED

Confirmation:
  AC: F002 behoben
  Code reference: docs/dirigent.md:62
  Evidence: Einschränkung für geschlossene Issues ergänzt, deckt sich mit dirigent.py.
  Status: CONFIRMED

Confirmation:
  AC: F003 behoben
  Code reference: core/commands/60-validate.md:95
  Evidence: Jetzt 'Deploy ohne deploy.autonomous'.
  Status: CONFIRMED

Sonst geprüft: gestrichen wurden Formulierungen, Footer-Beispiele und der Verweis 'Vorgehen im Hintergrund' (Kopfzeile verweist weiter auf den Hintergrund); waiting-Syntax und Deploy-Grenze stehen noch im Text. F001 ist unverändert offen (LOW).

**Implementierer:** nicht beteiligt.

### Runde 4
**Adversary:** Zusatzrunde (override des PO). Geprüft nur die Nachbesserung zu F004 bis F006 (gestaged). Volltest laut test-run-output.txt: 6650 passed, 15 failed, 13 skipped; alle 15 in tests/test_volllauf_sperre_1033.py. Eigener Lauf der betroffenen Befehlstext-Tests: 206 passed. Stichprobe auf einer Kopie von f0fc54a6 ohne die Änderung: dieselbe Datei scheitert dort ebenfalls (15 failed, 13 passed; Arbeitsbaum im selben Vergleich 16 failed, der Unterschied test_f002[int] wechselt bei Wiederholung auf beiden Ständen). Ursache: 'Volllauf-Sperre gibt es nur unter Linux', hier läuft macOS; qa_gate.py und die Testdatei sind gegenüber f0fc54a6 unverändert.

Confirmation:
  AC: F004 behoben
  Code reference: core/commands/70-deploy.md:42
  Evidence: `endstate <name>` steht wieder in Befehl, Skill und Alias; test_nacharbeit_555 grün.
  Status: CONFIRMED

Confirmation:
  AC: F005 behoben
  Code reference: core/commands/60-validate.md:89
  Evidence: 'PR und Merge macht Claude (Projekt-`CLAUDE.md` sticht)' steht wieder im Befehlstext.
  Status: CONFIRMED

Confirmation:
  AC: F006 behoben
  Code reference: core/commands/60-validate.md:91
  Evidence: '❗ nur für Entscheidung, Freigabe und `override`.'
  Status: CONFIRMED

Confirmation:
  AC: AC-12
  Code reference: core/commands/70-deploy.md:32
  Evidence: Selbstbeheben und Deploy-Grenze genannt, AC-12-Test und Skill-Sync grün.
  Status: CONFIRMED

Confirmation:
  AC: Volllauf-Fehler vorbestehend
  Code reference: tests/test_volllauf_sperre_1033.py:456
  Evidence: Fehler auch ohne die Änderung; Linux-Meldung in der Ausgabe.
  Status: CONFIRMED

Verloren gegangen: nichts Regelhaftes. Zur Budget-Einsparung steht in beiden Befehlen und Skills jetzt an einigen Stellen kurz `workflow.py handoff`/`queue` statt voller Pfad bzw. `$WF`; dieselbe Kurzform steht dort schon in den Folgezeilen (handoff --mark, handoff --start).

Finding:
  ID: F007
  Severity: LOW
  Category: edge_case
  Code reference: tests/test_volllauf_sperre_1033.py:456
  Description: Der Gesamtlauf ist auf diesem Mac nicht grün: die Tests zur Volllauf-Sperre setzen Linux voraus und überspringen sich auf macOS nicht.
  Spec requirement: Definition of Done, Regressionslauf grün
  Conflict: Vorbestehend und nicht von dieser Änderung verursacht; grün ist hier trotzdem nicht belegt (Linux-Lauf, etwa CI, steht aus).
  Remediation: CI auf Linux abwarten; Tests auf macOS überspringen (eigenes Issue).

**Implementierer:** nicht beteiligt.

## Herkunft der Vorbedingungen

kein Sprachprofil konfiguriert (`precondition_origins.default_lang`)

## Verdict

VERDICT: AMBIGUOUS
(Runde 4 ersetzt das BROKEN aus Runde 3.)
Tests: 6650 passed, 15 failed, 13 übersprungen (test-run-output.txt)
Proven points: 15/15. F004 bis F006 behoben. Offen: F007 (Gesamtlauf auf macOS vorbestehend rot), F001 (Zeitumstellung), beide LOW.
Recommendation: Die Änderung selbst hält; F007 ansehen und mit dem Linux-Lauf der CI absichern.

## Geprüfte Dateien

- sha256:dc23ade06556ac7f1b3a00145442ce52ec0deb3fbe77d8f4567c750589d16eb2  core/commands/60-validate.md
- sha256:e7295a830bf02903d6af76428de3649f476e6d2bb7d28399a15a874f0d39b69b  core/commands/70-deploy.md
- sha256:203dbad4081d89f0aa23e2fb719df8ad070ea8f4b757ad4dac56f96eed674664  core/hooks/footer_gate.py
- sha256:39693867c18eab14babeaf13c78063f059dfa80423ece8af71f6a6b36b3cf19f  core/hooks/herdr_bridge.py
- sha256:c91253fe60a6a5b4e29fbb7078429266c77738ad4380ac4adfdf9f08c05a4fbf  core/hooks/workflow.py
- sha256:e07916dfca3f295caf035816c1a3d77f3414c23438f9eafd66d7b1b8f635bfb6  docs/dirigent.md
- sha256:27d25f3ddee9c3e198039459f0ea93a26b27f012a4bbb1dff30ad36772bbec77  tests/test_handoff_667.py
- sha256:8c3151e38ac6b1981f4f89c4e1a1472957e4556c9083d9daf6080f1ba383b167  tests/test_volllauf_sperre_1033.py

## Prüfbasis

- base: f0fc54a6949b0245133f8916a95a5e675a3ac4aa
- blob:766c87ba13b88a38b50bb9ea67428672c50a18d6  core/commands/60-validate.md
- blob:83ba726004f0fbc0af0a187ebae2b5c3f6da8c58  core/commands/70-deploy.md
- blob:3c623e2e35b6171706d50a48d5f03f24050a7f1d  core/hooks/footer_gate.py
- blob:1492303e21ef0ca7406ed9a97f80cb58bcb71ef0  core/hooks/herdr_bridge.py
- blob:3335c49064385086661b8695cfcd120631ce6e53  core/hooks/workflow.py
- blob:57944dbcb949daae92d74faa80f1aa6509485a90  docs/dirigent.md
- blob:8d7038c73b4d11cb09a8862e69ebe5b292d3b924  tests/test_handoff_667.py
- blob:51d7c78131c6074bea1074d25ea309bb29b7ffe3  tests/test_volllauf_sperre_1033.py
- fp:95e28de8258ea725015d7c6a617dd4e54ad07268083884ede2a06f679c347e93  core/commands/60-validate.md
- fp:f956bb8d78ccfde803196c8e38e90dbe139860eb8ae5f30fddb201222c30a429  core/commands/70-deploy.md
- fp:e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855  core/hooks/footer_gate.py
- fp:77f6dbe3378099f3cf663af02763e6ef930b59cc252eec20e091aa6efeafe5fa  core/hooks/herdr_bridge.py
- fp:e62e217fcf14d21293ac67a9172a43bd0a83a75f752fb2d756fa5671fb74ad80  core/hooks/workflow.py
- fp:e864dafdf8b33fd797de42fe99456869880a89d626034a565f24e66a14bf09c7  docs/dirigent.md
- fp:3518392db59c1dafcb48496d297714dc2b6225463ac0b442eb16c1694fca2ca7  tests/test_handoff_667.py
- fp:e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855  tests/test_volllauf_sperre_1033.py

## Freigabe trotz AMBIGUOUS

PO-Zustimmung 2026-12-17: 15 Fehlschlaege nur in test_volllauf_sperre_1033 (nur Linux, vorbestehend); CI prueft auf Linux

(workflow.py override-ambiguous, 2026-12-17T12:29:01)

## Geprüfte Dateien

- sha256:dc23ade06556ac7f1b3a00145442ce52ec0deb3fbe77d8f4567c750589d16eb2  core/commands/60-validate.md
- sha256:e7295a830bf02903d6af76428de3649f476e6d2bb7d28399a15a874f0d39b69b  core/commands/70-deploy.md
- sha256:203dbad4081d89f0aa23e2fb719df8ad070ea8f4b757ad4dac56f96eed674664  core/hooks/footer_gate.py
- sha256:39693867c18eab14babeaf13c78063f059dfa80423ece8af71f6a6b36b3cf19f  core/hooks/herdr_bridge.py
- sha256:c91253fe60a6a5b4e29fbb7078429266c77738ad4380ac4adfdf9f08c05a4fbf  core/hooks/workflow.py
- sha256:281ce82e7321ad03f1eab3df8fd032294b2a76b68490c5be233373db70af22d5  docs/dirigent.md
- sha256:27d25f3ddee9c3e198039459f0ea93a26b27f012a4bbb1dff30ad36772bbec77  tests/test_handoff_667.py
- sha256:8c3151e38ac6b1981f4f89c4e1a1472957e4556c9083d9daf6080f1ba383b167  tests/test_volllauf_sperre_1033.py

## Prüfbasis

- base: 41268ed56b50c0f8b1a74dfce0ee9f1c37ae0bcc
- blob:766c87ba13b88a38b50bb9ea67428672c50a18d6  core/commands/60-validate.md
- blob:83ba726004f0fbc0af0a187ebae2b5c3f6da8c58  core/commands/70-deploy.md
- blob:3c623e2e35b6171706d50a48d5f03f24050a7f1d  core/hooks/footer_gate.py
- blob:1492303e21ef0ca7406ed9a97f80cb58bcb71ef0  core/hooks/herdr_bridge.py
- blob:3335c49064385086661b8695cfcd120631ce6e53  core/hooks/workflow.py
- blob:e8e6b103c6b31eaad4d5d3a28f8b2e096b36b987  docs/dirigent.md
- blob:8d7038c73b4d11cb09a8862e69ebe5b292d3b924  tests/test_handoff_667.py
- blob:51d7c78131c6074bea1074d25ea309bb29b7ffe3  tests/test_volllauf_sperre_1033.py
- fp:95e28de8258ea725015d7c6a617dd4e54ad07268083884ede2a06f679c347e93  core/commands/60-validate.md
- fp:f956bb8d78ccfde803196c8e38e90dbe139860eb8ae5f30fddb201222c30a429  core/commands/70-deploy.md
- fp:e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855  core/hooks/footer_gate.py
- fp:77f6dbe3378099f3cf663af02763e6ef930b59cc252eec20e091aa6efeafe5fa  core/hooks/herdr_bridge.py
- fp:e62e217fcf14d21293ac67a9172a43bd0a83a75f752fb2d756fa5671fb74ad80  core/hooks/workflow.py
- fp:e864dafdf8b33fd797de42fe99456869880a89d626034a565f24e66a14bf09c7  docs/dirigent.md
- fp:3518392db59c1dafcb48496d297714dc2b6225463ac0b442eb16c1694fca2ca7  tests/test_handoff_667.py
- fp:e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855  tests/test_volllauf_sperre_1033.py
