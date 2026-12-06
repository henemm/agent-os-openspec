# Adversary Dialog — feat-740-texte-kuerzen
Spec: docs/specs/feat-740-texte-kuerzen.md
Datum: 2026-12-06 08:52

## Checkliste
- [x] **Input:** Aufruf eines Befehls; jeder Prompt einer Sitzung
- [x] **Output:** gleicher Ablauf aus kürzerem Text; Folge-Prompts mit höchstens 200 Zeichen Einblendung; Phasenende über `CHAIN=…`
- [x] **Side effects:** Marker im Workflow-State; geringerer Kontextverbrauch je Phase und Prompt
- [x] **AC-1:** Given alle `core/commands/*.md` / When ihre Summe gemessen wird / Then beträgt sie höchstens 50 000 Bytes
- [x] **AC-2:** Given jeder einzelne Befehlstext / When seine Größe gemessen wird / Then ist er höchstens 8 000 Bytes groß und hält sein Budget aus der Tabelle ein
- [x] **AC-3:** Given jeder Befehl mit ausgelagertem Text / When Befehl und `docs/befehle/<name>.md` geprüft werden / Then nennt der Befehl den Hintergrund-Verweis, die Doku existiert und enthält den ausgelagerten Text wörtlich
- [x] **AC-4:** Given 10/20/30/40/50 / When nach Checkpoint-Gerüst, Positiv-/Negativ-Block und „/clear ist jetzt gefahrlos“ gesucht wird / Then kommen sie nicht mehr vor, die fachliche Zusammenfassung an den PO bleibt
- [x] **AC-5:** Given die gekürzten Befehle / When `sync_skills.py --check` und der Alias-Abgleich laufen / Then melden beide keine Abweichung
- [x] **AC-6:** Given der Hook-Report auf dem Stand nach der Änderung / When erster Prompt und Folge-Prompt je Phase gemessen werden / Then sind es höchstens 800 bzw. 200 Zeichen (ohne Auftragssatz)
- [x] **AC-7:** Given der Vorher-Wert von rund 795 Zeichen je Prompt / When CHANGELOG 4.38.0 und `hook_report.py` geprüft werden / Then ist der Vorher-Wert dokumentiert und das Werkzeug liefert Tabelle und JSON
- [x] **AC-8:** Given ein zweiter Prompt mit gleicher Sitzung, Workflow, Phase und gleichem nächsten Schritt / When `status_note` gebildet wird / Then enthält er nur die Kopfzeile (plus Auftragssatz); bei neuer Phase oder neuem Schritt wieder volle Regeln
- [x] **AC-9:** Given kein `session_id` bzw. ein SessionStart mit clear, compact oder resume / When `status_note` gebildet wird / Then sind die Regelzeilen vollständig vorhanden, und die Kopfzeile steht in allen Fällen
- [x] **AC-10:** Given die Sperr-Meldungen der Gates und der SessionStart-Banner / When ihr Inhalt verglichen wird / Then sind sie außer dem Marker-Reset unverändert
- [x] **AC-11:** Given `workflow.py chain <skill>` in den Zuständen Auto, Handoff, Stopp und Warten / When es läuft / Then druckt es genau eine Zeile `CHAIN=call|stop|handoff|wait` samt bisherigen Feldern
- [x] **AC-12:** Given die alten Unterkommandos `autonomy`, `context`, `handoff` / When sie aufgerufen werden / Then arbeiten sie unverändert (keine Breaking Change)
- [x] **AC-13:** Given die Baseline `tests/fixtures/ablauf_740.json` / When die Ablaufschritte der neuen Befehle extrahiert werden / Then sind sie je Befehl eine Obermenge, außer den Ausnahmen der begründeten Liste
- [x] **AC-14:** Given die Ausnahmeliste / When sie geprüft wird / Then hat jeder Eintrag eine Begründung und verweist auf einen vorhandenen Ersatz (z. B. `chain`)
- [x] **AC-15:** Given die angepassten Größenwächter und Wortlaut-Tests / When die Gesamtsuite läuft / Then ist sie grün ohne `skip`/`xfail`, und die Helfer-Regel (bleibt / Befehl+Doku / entfällt) ist je Test umgesetzt
- [x] **AC-16:** Given `.claude-plugin/plugin.json`, CLAUDE.md und CHANGELOG / When die Version gelesen wird / Then lautet sie überall 4.38.0

## Dialog

### Runde 1
**Adversary:** Behauptung: Befehle gekuerzt ohne Ablaufverlust, Einblendung entprellt. Ich pruefe gegen Basis ceb34a3 (alter Befehlstext in scratchpad/old extrahiert) und fuehre die Hooks real aus.
- Tests: Gezielt 20 Tests (740er + slim_674) gruen; Gesamtsuite siehe unten (`adversary-suite-run.txt`).
- AC-1/2: `wc -c core/commands/*.md` = 47 322 Byte gesamt, groesste Datei 60-validate 7 885 (Budget 7 900, 15 Byte Reserve), 50-implement 7 666 (7 700).
- Parität: Baseline `tests/fixtures/ablauf_740.json` ist identisch mit der Extraktion der ALTEN Befehle (`extract_all(old) == baseline`: True), also nicht nachtraeglich geschoent. Zusaetzlich eigene Token-Differenz (Flags, KEY=, Skripte) alt gegen neu: verloren sind nur Context-/Handoff-Tokens (-> chain), Checkpoint-Gerüst-Woerter und ScheduleWakeup in 30/50.
- Auffaelligkeit 1 (CHAIN je Befehl): 10/20: `call` nur bei AUTONOMY=auto, `wait` = PO; 30/40/50: `call` oder `wait` -> Selbstaufruf. Alt: 30/40/50 Selbstaufruf in jedem Modus (30: nach approved/AUTO_APPROVE=done, 40: "jeder Autonomie-Modus #472", 50: "VERIFIED und go sind Voraussetzung"), 10/20 nur AUTONOMY=auto. stop (CONTEXT_STOP=on) und handoff (STARTED=yes/already) sind in `cmd_chain` mit gleicher Vorrangordnung (handoff vor stop vor call) wie im alten Text (erst context/handoff, dann Selbstaufruf). Offene-Frage-Halt in 20 steht weiter (20-analyse.md:49). -> verhaltensgleich.
- Auffaelligkeit 2 (/loop-Rueckfall): ScheduleWakeup aus 30/50 entfernt. 30: Block steht wortlich in docs/befehle/30-write-spec.md:65. 50: Block steht NIRGENDS mehr, docs/befehle/50-implement.md:31-32 verweist aber weiter auf "Rueckfall aus dem Befehlstext" -> haengender Verweis (F001, LOW). Spec Regel (c) nennt wakeup_blocks als entfallend, daher spec-konform. Weitere Verluste in 50/60 (Stichprobe Absatz fuer Absatz, nicht gefunden weder im Befehl noch in der Doku): Developer-Prompt-Schritte 1-7 verdichtet (Mindestinhalt erhalten: Spec, Dateien, Tests, Test-Command, qa_gate --run, Report, NICHT-Liste), Explore-Prompt in 60 ohne `run_in_background=true`/description, TEST-CHECK-Prompt ohne Fallback "ohne test_command: [test_command]", Auto-Fix-Prompt ohne "Scoping Limits", 50 Step 4 ohne "fehlt er, selbst starten". Alle `qa_gate.py`-, `adversary_dialog.py`-, `precondition_origins.py`-Aufrufe, Agent-Typ-Fallbackketten, Verdict-Regeln (VERIFIED/BROKEN/AMBIGUOUS, max. eine weitere Runde, agent_spawn_gate), Fusszeilen-Pflicht (endstate/FOOTER) sind im neuen Befehl vorhanden (50-implement.md:36-66, 60-validate.md:12-98). -> kein Ablaufschritt, nur Detailtext (F002, LOW).
- Auffaelligkeit 3 (hook_utils): `get_user_message` wird nur von phase_listener aufgerufen (grep: einziger Aufrufer, phase_listener.py:481). `_STDIN_PAYLOAD` wird sonst nur in edit_gate.py:398 und hook_utils.py:1207-1212 (Gate-Diagnose, tool_name/tool_input) gelesen; bei UserPromptSubmit fehlen beide Felder -> unveraendert leer. Keine Nebenwirkung. Fehlt in der Affected-Files-Tabelle der Spec (F003, LOW, Doku).
- Auffaelligkeit 4 (Entprellung, real ausgefuehrt in-memory und per Funktionsaufruf): zweiter Prompt gleicher Sitzung 418 statt 882 Zeichen (Rest = Auftragssatz dieses Repos), bei Sitzung s2 wieder voll, ohne/leere session_id immer voll (`remember_status_note` -> False), Liste auf 20 begrenzt (40 Marker -> 20), kaputter Wert (`"junk"`) wird ersetzt statt Absturz, phase8 -> None. Reset: `reset_status_note_marker` loescht nur Marker mit Praefix `<sid>|` (workflow.py:1570-1590), ohne Workflow/ohne Liste -> False, wirft nie. Schreiben: phase_listener.py:452-456 liest und schreibt den ganzen State ohne Sperre (Lost-Update-Fenster nur Millisekunden, gleiches Muster wie `_save_workflow` phase_listener.py:359; Import `workflow` kostet 6 ms) -> LOW (F004). Beobachtung: der Reconcile-Hinweis (workflow.py:1643-1649) gehoert nach dem Zeilenschnitt nicht mehr zur Kopfzeile und erscheint bei Folge-Prompts nicht; entsteht `reconcile_result` erst NACH dem ersten Prompt der Phase, bleibt er bis zum naechsten Phasen-/Schrittwechsel unsichtbar (gemessen: "reconcile after seen: False"). Spec (AC-8) sagt "nur Kopfzeile", also spec-konform (F005, LOW, Hinweis).
- Auffaelligkeit 5 (Flake): siehe Gesamtlauf unten.
- Auffaelligkeit 6 (Tests): `git diff ceb34a3 --stat -- tests/`: 23 Dateien. Stichprobe aller geaenderten Wortlaut-Tests: Regel (b) (auto_ship_525, ship_default_branch_528, default_branch_fallback_530, autonomy_kette_472) lesen jetzt Befehl+Doku (`tests/_befehl_doku.py`), Assertions inhaltlich unveraendert; Regel (c) (662/489/658/696/kontext_haushalt) pruefen stattdessen `chain`+`stop`+`❗ Du:`; geloescht nur Gerüst-Tests (clear_checkpoint_blocks). `skip` wurde entfernt (test_wakeup_blocks), kein neues skip/xfail (`git diff | grep '^+.*skip|xfail'`: nur Texttreffer "phase-skip", "skip_fast_track", Kommentar). Hinweis: die Tests der Auslieferungsregeln pruefen jetzt nur Befehl+Doku, nicht mehr die SKILL.md (die Konsumenten laden); SKILL.md = Befehl ist durch `sync_skills.py --check` ("Skills synchron (15 geprueft)") gesichert.
- Auffaelligkeit 7 (AC-3 wortlich): eigener Absatzvergleich alt gegen Doku: wortlich verschoben 50: 25, 60: 24, 30: 9, 00: 6, 40: 2, 80: 1 Absaetze. Der Test selbst (test_commands_slim_740.py:123-141) ist milde (ein Satz je Befehl genuegt), meine unabhaengige Pruefung bestaetigt trotzdem die Wortlaut-Verschiebung.
- Weitere Pruefungen: `workflow.py chain` in leerem Projekt: genau eine `CHAIN=`-Zeile, Exit 0, auch ohne/mit Fremdargumenten (Argument wird ignoriert, F006, LOW Hinweis). Version 4.38.0 in plugin.json:3, CLAUDE.md:5, CHANGELOG.md:10. `scripts/hook_report.py` Tabelle und `--json`: erster Prompt 601-606, Folge 137-142 Zeichen (Ziel 800/200). Sperr-Meldungen: `END_STATE_RULE` (geaendert) wird nur in `_status_note_base` genutzt (workflow.py:1633), kein Gate-Text; session_banner-Diff nur Marker-Reset (session_banner.py:613-618).
**Implementierer:** (Beweise vom Orchestrator: test-run-output.txt 4518 passed, Entwickler-Begruendung zu Auffaelligkeit 1-7 wie im Auftrag; keine Rueckfragen offen.)

### Runde 2
**Adversary:** Gezielte Angriffe auf die Haerten:
- Randfall `status_note`: session_id nur Leerzeichen -> wie ohne (voll); nicht-dict-State -> None; Marker mit anderem Workflow-Namen gleicher Sitzung -> voll (Marker enthaelt `name`); Phase und naechster Schritt im Marker -> Wechsel zeigt wieder volle Regeln (gemessen fuer phase0/3/4/6b/7).
- Randfall `cmd_chain`: `_captured` faengt Exception und SystemExit der Teilbefehle; fehlt `AUTONOMY=` -> `wait` (alt: manual, gleich); `handoff` nur bei STARTED=yes|already, bei `no` faellt es auf stop/call/wait zurueck wie im alten Text; PROMPT_BEGIN..END steht nach der `CHAIN=`-Zeile (genau eine CHAIN-Zeile, workflow.py:6445-6479).
- SessionStart: `source` in clear/compact/resume; startup loescht nichts (richtig, Marker leben pro Sitzung). Bei `clear` ist die session_id neu -> Reset wirkungslos aber unschaedlich (Marker der alten Sitzung altern aus der 20er-Liste).
- Zustandsgefahr: Marker-Schreiben aendert `last_updated` nicht (nur `atomic_write_json`), kein Seiteneffekt auf Seitenleiste; der Ablauf ohne Workflow (`_read_active_workflow` -> None) schreibt nichts (phase_listener.py:445-447).
- Grenzen der Paritaetspruefung: Extraktor erfasst keine Flags (`--checklist`, `--screenshot`, `--infra`) und keine Verdict-Woerter; ich habe das per Token-Differenz ersetzt (siehe Runde 1): kein Verlust ausser Dokumentiertem.
- Gegenprobe 'AC-9 Kopfzeile in allen Faellen': `note.split("
",1)[0]` liefert bei jedem Basistext (alle Zweige beginnen mit der Kopfzeile, workflow.py:1596-1637) die Kopfzeile.
**Implementierer:** keine weiteren Belege noetig; Befunde F001-F006 sind LOW/Hinweis und werden nicht als Fix-Auftrag gefordert.

## Findings und Confirmations

Finding:
  ID: F001
  Severity: LOW
  Category: edge_case
  Code reference: core/hooks/workflow.py:1558
  Description: Der /loop-Rueckfall (ScheduleWakeup) von 50-implement steht nach der Kuerzung nirgends mehr; docs/befehle/50-implement.md:31-32 verweist aber weiter auf 'den Rueckfall aus dem Befehlstext'. 30 hat ihn wortlich in docs/befehle/30-write-spec.md:65.
  Spec requirement: Expected Behavior Output — gleicher Ablauf; Regel (c) laesst wakeup_blocks entfallen
  Conflict: Spec-konform (Regel c), aber haengender Verweis in der Doku; nur im /loop-Betrieb relevant.
  Remediation: Block wortlich in docs/befehle/50-implement.md ablegen oder den Verweis streichen.

Finding:
  ID: F002
  Severity: LOW
  Category: edge_case
  Code reference: core/hooks/phase_listener.py:452
  Description: Detailverluste in Agent-Prompts von 50/60: kein Fallback 'ohne test_command' im TEST-CHECK-Prompt, Auto-Fix-Prompt ohne 'Scoping Limits', Explore-Prompt in 60 ohne run_in_background/description, 50 Step 4 ohne 'fehlt er, selbst starten'.
  Spec requirement: AC-13 — Ablaufschritte Obermenge (erfasst nur Aufrufe, Known Limitations)
  Conflict: Kein Aufruf/Unterkommando/Agententyp/Skript verloren (Paritaet + Token-Differenz), nur Prosa-Nuancen.
  Remediation: Optional: 'ohne test_command: [test_command]' im TEST-CHECK-Prompt von 60 wiederherstellen (ca. 40 Byte, Reserve 15 Byte -> Budget der Spec anpassen oder anderswo kuerzen).

Finding:
  ID: F003
  Severity: LOW
  Category: anti_pattern
  Code reference: core/hooks/hook_utils.py:1036
  Description: get_user_message legt den Payload in _STDIN_PAYLOAD ab; die Datei steht nicht in der Affected-Files-Tabelle der Spec. Einziger Aufrufer ist phase_listener.py:481; Leser von _STDIN_PAYLOAD (edit_gate.py:398, hook_utils.py:1207-1212) sehen bei UserPromptSubmit weder tool_name noch tool_input.
  Spec requirement: Affected Files (Dokumentation)
  Conflict: Keine funktionale Nebenwirkung gefunden; nur Spec-Tabelle unvollstaendig.
  Remediation: Datei in die Spec-Tabelle aufnehmen (Nachtrag in Abschlussdoku/CHANGELOG).

Finding:
  ID: F004
  Severity: LOW
  Category: edge_case
  Code reference: core/hooks/phase_listener.py:452
  Description: Marker wird per Lesen-Aendern-Schreiben des ganzen Workflow-States ohne Sperre geschrieben (atomic_write_json, Zeile 454); parallel schreibende workflow.py-Aufrufe koennten im Millisekundenfenster ueberschrieben werden. Gleiches Muster wie _save_workflow (phase_listener.py:359).
  Spec requirement: Side effects — Marker im Workflow-State
  Conflict: Praktisch vernachlaessigbar (Fenster ca. 6 ms, Import von workflow), kein neues Muster; Folge waere nur ein verlorener Vermerk.
  Remediation: Optional: nur das Feld status_note_seen unter herdr_bridge._pp_flock nachlesen/schreiben.

Finding:
  ID: F005
  Severity: LOW
  Category: edge_case
  Code reference: core/hooks/workflow.py:1643
  Description: Der Reconcile-Hinweis haengt als zweite Zeile am Vermerk und entfaellt bei Folge-Prompts; entsteht reconcile_result nach dem ersten Prompt der Phase, bleibt er bis zum naechsten Phasen- oder Schrittwechsel unsichtbar (gemessen).
  Spec requirement: AC-8 — Folge-Prompt nur Kopfzeile
  Conflict: Spec-konform, aber ein dynamischer Hinweis wird mit den statischen Regeln entprellt.
  Remediation: Optional: Reconcile-Hinweis in den Marker aufnehmen oder aus dem Schnitt ausnehmen.

Finding:
  ID: F006
  Severity: LOW
  Category: anti_pattern
  Code reference: core/hooks/workflow.py:6445
  Description: cmd_chain ignoriert sein Argument <naechster-skill> vollstaendig (keine Pruefung, keine Ausgabe); `chain` ohne Argument liefert ebenfalls CHAIN=call.
  Spec requirement: AC-11 — chain <skill>
  Conflict: Kein Verstoss (Spec verlangt nur die CHAIN-Zeile), aber Tippfehler bleiben unbemerkt.
  Remediation: Optional: Argument in die Ausgabe spiegeln (z. B. NEXT=<skill>).

Confirmation:
  AC: Input
  Code reference: core/hooks/phase_listener.py:448
  Evidence: Jeder Prompt: session_id aus dem Payload (_STDIN_PAYLOAD, hook_utils.py:1037-1039) geht an status_note; Aufruf eines Befehls: core/commands/*.md, 15 Dateien, Skills synchron.
  Status: CONFIRMED

Confirmation:
  AC: Output
  Code reference: core/hooks/workflow.py:6445
  Evidence: cmd_chain druckt genau eine CHAIN=-Zeile; Folge-Prompt 137-142 Zeichen (hook_report.py), gleicher Ablauf laut Paritaets- und Absatzvergleich.
  Status: CONFIRMED

Confirmation:
  AC: Side effects
  Code reference: core/hooks/workflow.py:1558
  Evidence: remember_status_note legt begrenzte Marker-Liste (20) in status_note_seen im Workflow-State ab; Schreiben phase_listener.py:452-456.
  Status: CONFIRMED

Confirmation:
  AC: AC-1
  Code reference: core/commands/60-validate.md:1
  Evidence: wc -c: Summe 47 322 Byte <= 50 000; test_total_within_50kb gruen.
  Status: CONFIRMED

Confirmation:
  AC: AC-2
  Code reference: core/commands/50-implement.md:1
  Evidence: Groesste Datei 60-validate 7 885 <= 7 900, 50-implement 7 666 <= 7 700, alle <= 8 000; test_each_command_within_budget gruen.
  Status: CONFIRMED

Confirmation:
  AC: AC-3
  Code reference: core/commands/60-validate.md:3
  Evidence: Hintergrund-Verweis in jedem Befehl mit Doku; unabhaengiger Absatzvergleich: 50: 25, 60: 24, 30: 9, 00: 6, 40: 2, 80: 1 Absaetze wortlich in docs/befehle/<name>.md (Test selbst nur stichprobenhaft).
  Status: CONFIRMED

Confirmation:
  AC: AC-4
  Code reference: core/commands/40-tdd-red.md:23
  Evidence: Kein Checkpoint-Geruest, kein Positiv-/Negativ-Block, kein 'gefahrlos' in 10-50; fachliche Zusammenfassung ('Ausgabe: Zusammenfassung', 30: 'Freigabe-Ausgabe') bleibt.
  Status: CONFIRMED

Confirmation:
  AC: AC-5
  Code reference: core/commands/10-context.md:27
  Evidence: sync_skills.py --check: 'Skills synchron (15 geprueft)'; test_skills_and_aliases_in_sync gruen.
  Status: CONFIRMED

Confirmation:
  AC: AC-6
  Code reference: core/hooks/workflow.py:1596
  Evidence: hook_report.py: erster Prompt 601-606, Folge 137-142 Zeichen, ohne Auftragssatz; test_prompt_budgets gruen.
  Status: CONFIRMED

Confirmation:
  AC: AC-7
  Code reference: core/hooks/phase_listener.py:433
  Evidence: CHANGELOG 4.38.0 nennt Vorher-Wert rund 795; scripts/hook_report.py liefert Tabelle und --json (selbst ausgefuehrt).
  Status: CONFIRMED

Confirmation:
  AC: AC-8
  Code reference: core/hooks/workflow.py:1516
  Evidence: Zweiter Prompt gleicher Sitzung: nur Kopfzeile (418 statt 882 Zeichen inkl. Auftragssatz); andere Sitzung/Phase/Schritt: voll.
  Status: CONFIRMED

Confirmation:
  AC: AC-9
  Code reference: core/hooks/session_banner.py:613
  Evidence: Ohne/leere session_id: immer voll (Marker None, workflow.py:1546-1555); SessionStart clear/compact/resume ruft reset_status_note_marker; Kopfzeile = erste Zeile jedes Zweigs (workflow.py:1596-1637).
  Status: CONFIRMED

Confirmation:
  AC: AC-10
  Code reference: core/hooks/session_banner.py:610
  Evidence: session_banner-Diff gegen ceb34a3 nur Marker-Reset; END_STATE_RULE nur in status_note genutzt (workflow.py:1633), kein Gate-Text.
  Status: CONFIRMED

Confirmation:
  AC: AC-11
  Code reference: core/hooks/workflow.py:6445
  Evidence: Realer Lauf in leerem Projekt: genau eine CHAIN=call-Zeile, Exit 0; stop/handoff/wait per test_chain_740.py gruen.
  Status: CONFIRMED

Confirmation:
  AC: AC-12
  Code reference: core/hooks/workflow.py:6175
  Evidence: cmd_autonomy, cmd_context, _cmd_handoff_same unveraendert (Diff enthaelt nur neue Funktionen _captured/cmd_chain und COMMANDS-Eintrag).
  Status: CONFIRMED

Confirmation:
  AC: AC-13
  Code reference: core/hooks/hook_utils.py:1036
  Evidence: Baseline == Extraktion der alten Befehle (True); test_new_is_superset_of_baseline gruen; zusaetzliche eigene Token-Differenz ohne unerklaerten Ablaufverlust.
  Status: CONFIRMED

Confirmation:
  AC: AC-14
  Code reference: core/hooks/workflow.py:7456
  Evidence: 13 Ausnahmen, jede mit Grund und Ersatz `chain`; chain in workflow.COMMANDS (workflow.py:7456); test_exceptions_justified gruen.
  Status: CONFIRMED

Confirmation:
  AC: AC-15
  Code reference: core/hooks/phase_listener.py:452
  Evidence: Gesamtsuite: 4518 passed in 233.21s (0:03:53); kein neues skip/xfail, Wortlaut-Tests nach Regel a/b/c (Diff geprueft).
  Status: CONFIRMED

Confirmation:
  AC: AC-16
  Code reference: core/hooks/session_banner.py:613
  Evidence: plugin.json:3, CLAUDE.md:5, CHANGELOG.md:10 jeweils 4.38.0.
  Status: CONFIRMED

## Herkunft der Vorbedingungen

kein Sprachprofil konfiguriert (`precondition_origins.default_lang`)

## Verdict
**VERIFIED**

Tests: 4518 passed in 233.21s (0:03:53) (Gesamtsuite, 0 uebersprungen, kein neues skip/xfail); gezielt 20 passed.
Edge cases: geprueft, keine Spec-Verletzung (F001-F006 LOW/Hinweis).
Regressions: keine (Verhalten je Befehl inkl. stop/handoff gleich dem Stand 4.37.0).
Checklist: 19/19 Punkte bewiesen (3 Expected-Behavior + AC-1..AC-16).

## Geprüfte Dateien

- sha256:0b9424a60e0708f1362b78a4f6ef08d5bd8836a2544bfd21ed8b913062133507  core/commands/10-context.md
- sha256:fe213d1c8b66ea15ae02b0d9c505ae7b2607e8516d67b7a3e1e57b5ce2e72965  core/commands/40-tdd-red.md
- sha256:8f135bf692b2ef533918e824b53c9839cba6c3195a2cfeb78ad22ab0ccbdf154  core/commands/50-implement.md
- sha256:9b2aa6ca734c61e4924715009797388b7b7d4bc94a8408d6ad79bec46070c4df  core/commands/60-validate.md
- sha256:afce2462d185452d816cfab37c0252adb554edbc4269c91d69cea503e42227a9  core/hooks/hook_utils.py
- sha256:a07f874c456bc61c337e8f8660b6cbdd14d4c9660754e38967416a1d2d23255d  core/hooks/phase_listener.py
- sha256:545a17b561d152c7c11ee40f56bb7f80b70f296cafc2128858ddcbce8ee585a6  core/hooks/session_banner.py
- sha256:c19add3e95f46c60f2710232ee94da411fb61dd1e05938805a455416fed4f9ad  core/hooks/workflow.py

## Prüfbasis

- base: ceb34a3bb9fcc86d97a6f9b74a97d49385393c23
- blob:d371acfc910bc3b665434bda3e9cd09590b2213c  core/commands/10-context.md
- blob:568d90c88aaaf6f593a0363f51e32e29a17f4d87  core/commands/40-tdd-red.md
- blob:34d91e64ad0009d89004f1a9285cd7e88e2dbfdb  core/commands/50-implement.md
- blob:3e80b0d17d0ab0c9e7b0858aced70528509210e2  core/commands/60-validate.md
- blob:021ad7e4f4eb21b6002fcb2be9daa5dfb335b6e9  core/hooks/hook_utils.py
- blob:ff12382ff7c93537613d90577108cb78f2052b9b  core/hooks/phase_listener.py
- blob:97c3735de50897c6c241e482348f88da2c9b2950  core/hooks/session_banner.py
- blob:ed3594898d3d58ee311479a2d239fb167a537146  core/hooks/workflow.py
- fp:53a4dfe11b077206831c6a8527dbbc3929e0bc1283913520e111be5724587c1d  core/commands/10-context.md
- fp:7598544f754909a7cc2794f6efa7bcea7e55273a5cbd66963953fa09e73f0e6b  core/commands/40-tdd-red.md
- fp:8be195a89e72392376a2799344a17f981db7859117f3cc6200650bf67f628c23  core/commands/50-implement.md
- fp:a2eff3e4f417168004dcbc4d1ab157fb11676c3360f297a072ae308e6fba2a6f  core/commands/60-validate.md
- fp:f7bc4782975cfa4393710b353e88db5b3af86360d3fd0d8b2178b05939be5943  core/hooks/hook_utils.py
- fp:0335ea541dabda295b2997a3df2908c3e2ea1a3db26fb2cff71b98d10d341392  core/hooks/phase_listener.py
- fp:65eba91656fb939a5d1e604d2f8304ed0dc05e2f142250823ee3436b738af627  core/hooks/session_banner.py
- fp:c02362064bbd5f46bf90b22ec81ff394b556f25b49d26ef2b7c8e004c06c49d6  core/hooks/workflow.py

## Geprüfte Dateien

- sha256:0b9424a60e0708f1362b78a4f6ef08d5bd8836a2544bfd21ed8b913062133507  core/commands/10-context.md
- sha256:fe213d1c8b66ea15ae02b0d9c505ae7b2607e8516d67b7a3e1e57b5ce2e72965  core/commands/40-tdd-red.md
- sha256:8f135bf692b2ef533918e824b53c9839cba6c3195a2cfeb78ad22ab0ccbdf154  core/commands/50-implement.md
- sha256:9b2aa6ca734c61e4924715009797388b7b7d4bc94a8408d6ad79bec46070c4df  core/commands/60-validate.md
- sha256:afce2462d185452d816cfab37c0252adb554edbc4269c91d69cea503e42227a9  core/hooks/hook_utils.py
- sha256:a07f874c456bc61c337e8f8660b6cbdd14d4c9660754e38967416a1d2d23255d  core/hooks/phase_listener.py
- sha256:545a17b561d152c7c11ee40f56bb7f80b70f296cafc2128858ddcbce8ee585a6  core/hooks/session_banner.py
- sha256:c19add3e95f46c60f2710232ee94da411fb61dd1e05938805a455416fed4f9ad  core/hooks/workflow.py

## Prüfbasis

- base: ceb34a3bb9fcc86d97a6f9b74a97d49385393c23
- blob:d371acfc910bc3b665434bda3e9cd09590b2213c  core/commands/10-context.md
- blob:568d90c88aaaf6f593a0363f51e32e29a17f4d87  core/commands/40-tdd-red.md
- blob:34d91e64ad0009d89004f1a9285cd7e88e2dbfdb  core/commands/50-implement.md
- blob:3e80b0d17d0ab0c9e7b0858aced70528509210e2  core/commands/60-validate.md
- blob:021ad7e4f4eb21b6002fcb2be9daa5dfb335b6e9  core/hooks/hook_utils.py
- blob:ff12382ff7c93537613d90577108cb78f2052b9b  core/hooks/phase_listener.py
- blob:97c3735de50897c6c241e482348f88da2c9b2950  core/hooks/session_banner.py
- blob:ed3594898d3d58ee311479a2d239fb167a537146  core/hooks/workflow.py
- fp:53a4dfe11b077206831c6a8527dbbc3929e0bc1283913520e111be5724587c1d  core/commands/10-context.md
- fp:7598544f754909a7cc2794f6efa7bcea7e55273a5cbd66963953fa09e73f0e6b  core/commands/40-tdd-red.md
- fp:8be195a89e72392376a2799344a17f981db7859117f3cc6200650bf67f628c23  core/commands/50-implement.md
- fp:a2eff3e4f417168004dcbc4d1ab157fb11676c3360f297a072ae308e6fba2a6f  core/commands/60-validate.md
- fp:f7bc4782975cfa4393710b353e88db5b3af86360d3fd0d8b2178b05939be5943  core/hooks/hook_utils.py
- fp:0335ea541dabda295b2997a3df2908c3e2ea1a3db26fb2cff71b98d10d341392  core/hooks/phase_listener.py
- fp:65eba91656fb939a5d1e604d2f8304ed0dc05e2f142250823ee3436b738af627  core/hooks/session_banner.py
- fp:c02362064bbd5f46bf90b22ec81ff394b556f25b49d26ef2b7c8e004c06c49d6  core/hooks/workflow.py
