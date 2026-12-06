# Adversary Dialog — feat-739-uebergabe-datei
Spec: docs/specs/feat-739-uebergabe-datei.md
Datum: 2026-12-06 06:56

## Checkliste
- [x] **Input:** Phasenwechsel eines Workflows (Kommando oder Freigabe-Stichwort), `workflow.py resume`/`note`, `workflow.py context` an einer Phasengrenze, `workflow.py handoff --same --start` in herdr
- [x] **Output:** Übergabe-Datei `.claude/workflows/_handoff/<workflow>.md`; Ausgaben `HANDOFF_FILE=<pfad>`, `CONTEXT_HANDOFF=on|off`, `STARTED=yes|no|already`, `FOOTER=⏳ …`
- [x] **Side effects:** je Grenze eine frische Sitzung im selben Arbeitsbereich, die Vorgängerin wird geschlossen; die Datei verschwindet bei `complete`
- [x] **AC-1:** Given ein aktiver Workflow mit `issue_brief`, Spec, Kontext-Datei und `affected_files` / When `workflow.py phase <nächste Phase>` läuft / Then liegt `.claude/workflows/_handoff/<workflow>.md` mit den Abschnitten Ziel, Stand (Phase, Freigabe), nächster Schritt und Dateien (repo-relativ)
- [x] **AC-2:** Given der Phasenwechsel läuft über das Freigabe-Stichwort (`phase_listener`) oder `phase-skip` bzw. Spec-Freigabe / When er abgeschlossen ist / Then liegt die Übergabe-Datei ebenfalls aktuell vor
- [x] **AC-3:** Given sehr viele Notizen und lange Dateilisten / When die Datei geschrieben wird / Then hat sie höchstens 60 Zeilen und 4000 Bytes, und die ältesten Notizen sind zuerst weggefallen
- [x] **AC-4:** Given das Zielverzeichnis ist nicht beschreibbar oder `write_handoff` wirft einen Fehler / When ein Phasenwechsel läuft / Then wechselt die Phase trotzdem, Exit 0, mit einer Warnung auf stderr
- [x] **AC-5:** Given unveränderter Inhalt / When `write_handoff` erneut läuft / Then bleibt die Datei unverändert (Änderungszeit gleich), und beim Schreiben bleibt nie eine halbe Datei zurück (atomar über temporäre Datei)
- [x] **AC-6:** Given eine vorhandene Übergabe-Datei / When `workflow.py complete` läuft / Then ist die Datei entfernt, und `.claude/workflows/` ist weiterhin von Git ignoriert
- [x] **AC-7:** Given ein aktiver Workflow / When `workflow.py note "Entscheidung X"`, `note "Frage Y" --offen` und `note "Z" --datei core/hooks/workflow.py:10-20` laufen / Then stehen sie in der Datei unter Entscheidungen, offene Punkte bzw. Dateien (mit Zeilenbereich); ohne aktiven Workflow Fehlermeldung und Exit 1
- [x] **AC-8:** Given zwei Workflows, einer davon mit Issue #739 / When `workflow.py resume 739` läuft / Then wird dieser Workflow aktiv gesetzt, der Status ausgegeben und der Inhalt der Übergabe-Datei; bei mehreren Treffern der erste, bei keinem die Zeile `KEIN laufender Workflow` mit Exit 0
- [x] **AC-9:** Given ein aktiver Workflow mit Übergabe-Datei / When `session_banner` mit Quelle `startup`, `clear` und `compact` läuft / Then enthält `additionalContext` den (gekürzten) Inhalt der Datei; ohne aktiven Workflow bleibt die Ausgabe wie bisher
- [x] **AC-10:** Given `workflow.py handoff --same --start` mit Fake-herdr / When der Startauftrag der Nachfolgerin ausgegeben wird / Then verweist er auf `workflow.py resume <Workflow>` statt auf eine eigene Stand-Abfrage; der Cloud-Startauftrag nennt den Kerninhalt (Ziel, Phase, nächster Schritt) selbst
- [x] **AC-11:** Given ein Phasenwechsel / When `workflow.py phase` ausgibt / Then enthält die Ausgabe die Zeile `HANDOFF_FILE=<pfad>` auf die vorhandene Datei
- [x] **AC-12:** Given Auto-Modus, herdr (Fake), eigene Messung mit Verlaufswachstum von mindestens 20000 Token, Kontext unter der alten Schwelle / When `workflow.py context` an einer der Grenzen 10 nach 20 bis 50 nach 60 läuft / Then lautet die Ausgabe `CONTEXT_HANDOFF=on`
- [x] **AC-13:** Given dieselbe Lage, aber Wachstum unter `autonomy.handoff_min_growth_tokens` (Default 20000; mit gesetztem Wert prüfbar) / When `workflow.py context` läuft / Then bleibt `CONTEXT_HANDOFF` aus
- [x] **AC-14:** Given `autonomy.handoff_each_phase: false` im Projekt-YAML (nur das Literal `false`; `"false"`, `0`, leer schalten nicht ab) / When `workflow.py context` läuft / Then gilt das alte Schwellen-Verhalten (Ergebnis wie 4.35.0 für dieselben Eingaben)
- [x] **AC-15:** Given keine eigene Messung vorhanden / When `workflow.py context` läuft / Then gilt das alte Schwellen-Verhalten
- [x] **AC-16:** Given kein herdr (`HERDR_PANE_ID` fehlt) oder Cloud (`CLAUDE_CODE_REMOTE`) / When `workflow.py context` läuft / Then ist die Ausgabe gegenüber 4.35.0 unverändert, kein herdr-Aufruf; im Modus manual nennt der Kontext-Hinweis die Übergabe-Datei und `/clear`
- [x] **AC-17:** (#701) Given `handoff --same` aus einem Worktree / When der Startauftrag ausgegeben wird / Then zeigt der Hook-Pfad auf die Hooks relativ zur Worktree-Wurzel (im Plugin-Betrieb absolut) und existiert dort; der Pfad zum Haupt-Repo kommt nicht mehr vor
- [x] **AC-18:** (#706 Fehler 2) Given ein Vermerk `handoff_same` mit Pane P1 / When `handoff --same --start` aus P1 erneut läuft Then `STARTED=already`; aus einer anderen Pane P2 läuft ein neuer Start; ein Vermerk ohne Pane zählt wie bisher als `already`; es erfolgt dabei kein herdr-Aufruf zur Lebendprüfung
- [x] **AC-19:** (#719 Fehler 1) Given Fake-herdr, dessen `pane run` Erfolg meldet, die neue Pane aber nicht (mehr) existiert / When `handoff --same --start` läuft / Then lautet die Ausgabe `STARTED=no` mit `REASON=<kurz>` und es wird kein Vermerk geschrieben; existiert die Pane, `STARTED=yes`
- [x] **AC-20:** (#719 Fehler 2) Given beide Startaufträge (`handoff_prompt`, `handoff_same_prompt`) / When sie ausgegeben werden / Then enthalten sie den Satz, dass die Nachfolgerin die Vorgängerin schließt, samt Rückfallbefehl `handoff-cleanup <pane>` und ohne `herdr tab close`
- [x] **AC-21:** (#716) Given Vorgängerin idle, letzte Marke ✅ und Übergabe-Vermerk mit ihrer Pane / When der Runner `handoff-cleanup` läuft / Then schließt er sie; ohne belegenden Vermerk oder bei letzter Marke ❗ bzw. ‼️ schließt er nichts; `workflow.py handoff` gibt die Endzeile als `FOOTER=⏳ …` aus
- [x] **AC-22:** Given die Bestandstests (siehe Abschnitt Bestandstests) / When sie laufen / Then sind sie auf das neue Verhalten angepasst und grün, ohne `skip`; `test_clear_checkpoint_blocks.py` und `test_marker_slim_679.py` unverändert grün
- [x] **AC-23:** Given die Befehlstexte 10-99 / When ihre Größe gemessen wird / Then bleibt die Summe unter dem Grenzwert (84250 Bytes), die Checkpoint-Blöcke sind strukturell unverändert und der Wiedereinstieg nennt `workflow.py resume`
- [x] **AC-24:** Given nach der Änderung der Befehlstexte / When `python3 scripts/sync_skills.py --check` und `python3 scripts/sync_cloud_agents.py --check` laufen / Then melden sie keine Drift
- [x] **AC-25:** Given die Versionsdateien und `config.yaml` / When gelesen / Then stehen `.claude-plugin/plugin.json`, `CLAUDE.md`, `README.md` und ein CHANGELOG-Eintrag auf 4.36.0, und die wirksame Gate-Config ist unverändert (in `config.yaml` höchstens auskommentierte Beispielzeilen)

## Dialog

### Runde 1
**Adversary:** Alle 28 Punkte (Input/Output/Side effects + AC-1 bis AC-25) belegt. Gezielte Läufe: 257 passed in 129 s (adversary-targeted-tests.txt: test_feat_739, die Bestandstests aus dem Test Plan, test_handoff_workspace_743, test_plugin_refresh_746), `sync_skills.py --check` und `sync_cloud_agents.py --check` ohne Drift, `py_compile` aller sechs Hooks sauber. Der Gesamtlauf (4508 passed, 27 skipped) liegt in test-run-output.txt und wurde nicht wiederholt. Befehlstexte 83066 von 84250 Bytes; Version 4.37.0 in plugin.json, CLAUDE.md, README.md und CHANGELOG (bewusste Abweichung von 4.36.0, kein Befund); config.yaml nur zwei auskommentierte Beispielzeilen; `.claude/workflows/` bleibt per `git check-ignore` ignoriert. Bestandstests: git diff tests/ gelesen; angepasst wurden nur Erwartungen (Wachstum unter 20000, `resume` statt find/switch/status, neuer Test für note/resume im Gate); kein skip, test_clear_checkpoint_blocks und test_marker_slim_679 unverändert.

**Implementierer:** Vorab festgelegte Abweichungen (4.37.0, Zeile zum Stand bleibt, Pane-Nachprüfung per `pane get`, `handed_over_panes`, FOOTER nur bei STARTED=yes, kein Phasenfilter in context) gelten.

### Runde 2
**Adversary:** Gezieltes Nachbohren mit Wegwerf-Projekten und Fake-herdr (Ausgaben: adversary-probe1.txt, -probe3 bis -probe10.txt).
(a) Phasenwechsel bei Übergabe-Fehlern: `_handoff` ist eine Datei, ein Symlink oder schreibgeschützt: Phase wechselt, Exit 0, Warnung auf stderr (probe1), nichts hinter den Symlink geschrieben. Brief als String, Liste, None, Zahl, Steuerzeichen, 5000 Umlaute, 3000 Emoji, 200 Dateien, 3000-Zeichen-Pfad: Exit 0, Datei stets höchstens 60 Zeilen und 4000 Bytes (probe3). Kaputter State scheitert schon beim Lesen (vorher genauso, kein Übergabe-Pfad). Kaputtes `test_artifacts` (int) bricht in `_validate_transition` (workflow.py:3234, nicht neu).
(b) 80 Notizen à 200 Umlaute: 3719 Bytes, 38 Zeilen, älteste Notizen zuerst weg, neueste bleibt (probe3). Hard-Cut schneidet nur an Zeilengrenzen, Multibyte nie mitten im Zeichen.
(c) already/Doppelstart (probe5): gleiche Pane gibt already ohne herdr-Aufruf; andere Pane startet neu; Altvermerk ohne Pane und leere Pane gelten als already; anderer Phasenstand startet neu. `pane run` Exit 1 und verschwundene Pane (FAKE_GONE) gleichen STARTED=no, Vermerk und handed_over_panes bleiben leer, neuer Tab wird geschlossen. handed_over_panes überlebt den Phasenwechsel, Vermerk fällt weg (#700), Deckel 20 greift.
(d) Aufräumer: ✅ nur mit belegendem Vermerk, nie bei ❗/‼️, keine fremde Pane (test_cleanup... und `_hc_marker_for` gelesen: Symlink-States werden übersprungen, Fehler schließen nie).
(e) Ohne herdr, Cloud, manual: Ausgabe von `context` identisch zu HEAD-Hooks in 7 von 8 Lagen, kein herdr-Aufruf (probe6); einzige Abweichung ist die gewollte Lage herdr plus Wachstum.
(f) Schalter (probe4): `false`/`False` schalten ab; `"false"`, `0`, leer, null, `~`, `true` nicht. Mindestwachstum: Text, negativ, bool, Gleitkomma fallen auf Default zurück. YAML-Bool-Schreibweisen `no`/`off` schalten ebenfalls ab (F002).
(g) Bestandstests nicht entschärft; einzige echte Lockerung ist test_plugin_refresh_746 (F003, vom Tech Lead festgelegt).
(h) session_banner (probe7): fehlende Datei, ungültiges UTF-8, nicht lesbar, Verzeichnis, Symlink auf /etc/passwd: Ausgabe leer, kein Leck; 3-MB-Datei wird auf unter 4200 Zeichen gekürzt.
#701: Worktree-Lauf gibt `python3 .claude/hooks/...` aus, Haupt-Repo-Pfad fehlt; Plugin-Betrieb absolut (probe8). resume: kein Treffer gibt `KEIN laufender Workflow`, Exit 0, Pfad-Traversal läuft als kein Treffer, fehlende Datei wird erzeugt (probe7).
Befunde: F001 (abandon lässt Datei liegen), F002 (YAML `no`/`off`), F003 (746-Test dauerhaft wirkungslos), alle LOW, kein Defekt im kritischen Pfad.

**Implementierer:** Keine Gegenargumente; F001 bis F003 sind Schönheitsfehler außerhalb der ACs.

### Findings
Finding:
  ID: F001
  Severity: LOW
  Category: edge_case
  Code reference: core/hooks/workflow.py:5065
  Description: `cmd_abandon` archiviert und löscht den State (wf_file.unlink()), ruft aber `handoff_file.remove_handoff` nicht auf. Die Übergabe-Datei eines abgebrochenen Workflows bleibt in `.claude/workflows/_handoff/` liegen (Probe adversary-probe10.txt: nach `abandon` existiert die Datei noch).
  Spec requirement: AC-6 — Datei verschwindet bei `complete` (abandon nicht gefordert)
  Conflict: Kein Verstoß gegen den Wortlaut; die Datei ist unversioniert, wird nur für aktive Workflows gelesen und ist harmlos, bleibt aber als Waise liegen.
  Remediation: In `cmd_abandon` nach dem Löschen des States `handoff_file.remove_handoff(name)` aufrufen (wie in `_finalize_archive`, workflow.py:5015).

Finding:
  ID: F002
  Severity: LOW
  Category: edge_case
  Code reference: core/hooks/workflow.py:6294
  Description: `section.get("handoff_each_phase") is False` prüft den geparsten YAML-Wert. PyYAML liest `no`, `off`, `False` ebenfalls als Boolean False (Probe adversary-probe4.txt: `no` und `off` ergeben CONTEXT_HANDOFF=off). Das Literal `false` im engen Wortsinn der Spec ist es nicht.
  Spec requirement: AC-14 — nur das Literal `false`; `"false"`, `0`, leer schalten nicht ab
  Conflict: Die in der Spec genannten Gegenbeispiele (`"false"`, `0`, leer) schalten korrekt nicht ab; nur die YAML-1.1-Synonyme tun es zusätzlich, wie bei `auto_ship_enabled`.
  Remediation: Keine nötig; ggf. in docs/befehle/80-workflow.md "YAML-Boolean false" statt "Literal false" schreiben.

Finding:
  ID: F003
  Severity: LOW
  Category: anti_pattern
  Code reference: tests/test_plugin_refresh_746.py:1229
  Description: `assert shipped or diff.stdout.strip() == ""`: Enthält die Basis `plugin_refresh.py` (jetzt dauerhaft der Fall, da #746 gemergt ist), ist die Prüfung "workflow.py/herdr_bridge.py unverändert" immer wahr, also wirkungslos. Der Rest des Tests (stdlib-only, Modul vorhanden) bleibt aktiv.
  Spec requirement: AC-22 — Bestandstests angepasst, ohne Entschärfung durch skip
  Conflict: Kein skip, und die Anpassung ist vom Tech Lead festgelegt und im Test begründet; die Zusage galt nur für die Änderung #746 selbst und hätte jede spätere Änderung blockiert.
  Remediation: Keine; Hinweis, dass die Prüfung nach dem Merge von #746 absichtlich leerläuft.

### Confirmations
Confirmation:
  AC: Input
  Code reference: core/hooks/workflow.py:7335
  Evidence: `resume` und `note` sind in COMMANDS eingetragen; `phase` (Zeile 4152), phase_listener (core/hooks/phase_listener.py:367), `context` (workflow.py:6332) und `handoff --same --start` (workflow.py:6905) bedienen die übrigen Eingaben; Tests grün.
  Status: CONFIRMED

Confirmation:
  AC: Output
  Code reference: core/hooks/workflow.py:4156
  Evidence: `HANDOFF_FILE=` (4156 und resume 5675), `CONTEXT_HANDOFF=on|off` (6332 ff.), `STARTED=yes|no|already` (6851 ff.), `FOOTER=⏳` (6935, 7019) vorhanden und in Probe 5 bzw. 6 beobachtet.
  Status: CONFIRMED

Confirmation:
  AC: Side effects
  Code reference: core/hooks/herdr_bridge.py:1282
  Evidence: Vorgängerin wird nur bei ⏳ oder (✅ plus Vermerk, `_hc_marker_for` :1296) geschlossen; die Datei entfernt `_finalize_archive` über `remove_handoff` (workflow.py:5015, handoff_file.py:226).
  Status: CONFIRMED

Confirmation:
  AC: AC-1
  Code reference: core/hooks/handoff_file.py:171
  Evidence: `build_handoff` rendert Ziel, Stand, Entscheidungen, offene Punkte, nächster Schritt, Dateien aus dem State; `_save_active` (workflow.py:2307) ruft `_write_handoff_file` (2315). test_phase_writes_handoff_file_with_sections grün, Pfade repo-relativ.
  Status: CONFIRMED

Confirmation:
  AC: AC-2
  Code reference: core/hooks/phase_listener.py:367
  Evidence: Freigabe-Stichwort schreibt über `write_handoff` nach dem eigenen State-Schreiben; phase-skip und auto-approve laufen über `_save_active`. test_all_transition_paths_write_handoff_file grün.
  Status: CONFIRMED

Confirmation:
  AC: AC-3
  Code reference: core/hooks/handoff_file.py:171
  Evidence: Erst älteste Notizen weg, dann Dateiliste, zuletzt `_hard_cut` (handoff_file.py:160) mit MAX_BYTES 4000 und 60 Zeilen; Probe 3: 3719 Bytes und 38 Zeilen bei 80 Notizen, Grenzen auch bei Emoji und 200 Dateien eingehalten.
  Status: CONFIRMED

Confirmation:
  AC: AC-4
  Code reference: core/hooks/workflow.py:2315
  Evidence: `_write_handoff_file` fängt BaseException, `write_handoff` (handoff_file.py:195) ebenfalls; Probe 1: Datei statt Ordner, Symlink, schreibgeschützt: Phase gewechselt, Exit 0, Warnung auf stderr.
  Status: CONFIRMED

Confirmation:
  AC: AC-5
  Code reference: core/hooks/handoff_file.py:195
  Evidence: Vorab-Vergleich der Bytes (unverändert gibt Pfad zurück ohne Schreiben), sonst `atomic_write_text` (hook_utils.py:1846, Temp-Datei plus os.replace); test_write_only_on_change_and_atomic grün.
  Status: CONFIRMED

Confirmation:
  AC: AC-6
  Code reference: core/hooks/handoff_file.py:226
  Evidence: `remove_handoff` aus `_finalize_archive` (workflow.py:5015); `git check-ignore -v` zeigt `.gitignore:38 .claude/workflows/`. Randfall abandon: F001.
  Status: CONFIRMED

Confirmation:
  AC: AC-7
  Code reference: core/hooks/workflow.py:5724
  Evidence: `cmd_note` mit --offen und --datei, Exit 1 ohne aktiven Workflow, Usage-Fehler bei leerem Text; Probe 3 zeigt die Abschnitte und Exit-Codes.
  Status: CONFIRMED

Confirmation:
  AC: AC-8
  Code reference: core/hooks/workflow.py:5675
  Evidence: `cmd_resume`: find, switch, status, Dateiinhalt; kein Treffer gibt `KEIN laufender Workflow` mit Exit 0 (Probe 7), Pfad-Traversal ohne Wirkung, fehlende Datei wird nachgezogen.
  Status: CONFIRMED

Confirmation:
  AC: AC-9
  Code reference: core/hooks/session_banner.py:509
  Evidence: `handoff_context` in `build_output` (Zeile 590) für jede Quelle, max. 4000 Bytes, fail-open (Probe 7: kaputte, fehlende, verlinkte Datei gibt leere Ausgabe).
  Status: CONFIRMED

Confirmation:
  AC: AC-10
  Code reference: core/hooks/workflow.py:6682
  Evidence: `handoff_same_prompt` nennt `workflow.py resume <name>`; `_handoff_cloud_core` nennt Ziel, Phase und nächsten Schritt im Cloud-Auftrag.
  Status: CONFIRMED

Confirmation:
  AC: AC-11
  Code reference: core/hooks/workflow.py:4152
  Evidence: `cmd_phase` ruft `_print_handoff_file(name)` und gibt `HANDOFF_FILE=<Pfad>` nur bei vorhandener Datei aus (Probe 3, 5).
  Status: CONFIRMED

Confirmation:
  AC: AC-12
  Code reference: core/hooks/workflow.py:6340
  Evidence: `grown` aus eigener Messung (own, baseline) und `_handoff_growth_reached`; Probe 6: herdr plus Wachstum 30000 gibt CONTEXT_HANDOFF=on.
  Status: CONFIRMED

Confirmation:
  AC: AC-13
  Code reference: core/hooks/workflow.py:6286
  Evidence: Default 20000, konfigurierbar; Probe 4: Wachstum 10000 mit Grenze 5000 on, mit 50000 off; ungültige Werte fallen auf den Default zurück.
  Status: CONFIRMED

Confirmation:
  AC: AC-14
  Code reference: core/hooks/workflow.py:6294
  Evidence: Nur boolesches False schaltet ab (Probe 4); `"false"`, `0`, leer unwirksam; Synonyme `no`/`off` siehe F002.
  Status: CONFIRMED

Confirmation:
  AC: AC-15
  Code reference: core/hooks/workflow.py:6340
  Evidence: `grown` verlangt `own` und int-Baseline; ohne eigene Messung altes Schwellenverhalten (test_no_own_measurement_keeps_old_behaviour grün).
  Status: CONFIRMED

Confirmation:
  AC: AC-16
  Code reference: core/hooks/hook_utils.py:2980
  Evidence: Hinweis im Modus manual nennt die Übergabe-Datei und `/clear`; ohne herdr, Cloud und manual ist die `context`-Ausgabe identisch zu den HEAD-Hooks und es gibt keinen herdr-Aufruf (Probe 6).
  Status: CONFIRMED

Confirmation:
  AC: AC-17
  Code reference: core/hooks/workflow.py:6630
  Evidence: `_handoff_same_hooks`: Worktree liefert `.claude/hooks`, Plugin-Betrieb absolut, Haupt-Repo-Pfad fehlt (Probe 8).
  Status: CONFIRMED

Confirmation:
  AC: AC-18
  Code reference: core/hooks/workflow.py:6868
  Evidence: already nur ohne Vermerkpane oder bei gleicher Pane, kein herdr-Aufruf (Probe 5, calls=[]); andere Pane startet neu.
  Status: CONFIRMED

Confirmation:
  AC: AC-19
  Code reference: core/hooks/herdr_bridge.py:916
  Evidence: `_ss_verified` prüft `pane get <neu>`, schließt bei Fehlen den neuen Eintrag; Probe 5: FAKE_GONE gibt STARTED=no, kein Vermerk, kein handed_over_panes.
  Status: CONFIRMED

Confirmation:
  AC: AC-20
  Code reference: core/hooks/workflow.py:6647
  Evidence: `_handoff_close_line` in `handoff_prompt` (Weg herdr) und `handoff_same_prompt` mit `handoff-cleanup <pane>`, ohne `tab close` (Probe 8, Ausgabe gelesen).
  Status: CONFIRMED

Confirmation:
  AC: AC-21
  Code reference: core/hooks/herdr_bridge.py:1296
  Evidence: ✅ nur mit Vermerk (handoff_same.pane, handed_over_panes, Auftrag handoff.pane via workflow.py:6747 und hook_utils.py:3270), ❗/‼️ nie; `FOOTER=⏳` bei STARTED=yes (workflow.py:6935).
  Status: CONFIRMED

Confirmation:
  AC: AC-22
  Code reference: tests/test_feat_696_handoff_same.py:157
  Evidence: Bestandstests sind angepasst, nicht übersprungen (git diff tests/ gelesen); Lauf grün. Lockerung in test_plugin_refresh_746: F003.
  Status: CONFIRMED

Confirmation:
  AC: AC-23
  Code reference: core/commands/50-implement.md:30
  Evidence: `workflow.py resume 42` ersetzt find/switch/status in 12 Befehlen; Summe 83066 von 84250 Bytes.
  Status: CONFIRMED

Confirmation:
  AC: AC-24
  Code reference: tests/test_skills_sync.py:289
  Evidence: `sync_skills.py --check` (Skills synchron, 15) und `sync_cloud_agents.py --check` (14 Agenten) ohne Drift.
  Status: CONFIRMED

Confirmation:
  AC: AC-25
  Code reference: .claude-plugin/plugin.json:3
  Evidence: 4.37.0 in plugin.json, CLAUDE.md, README.md und CHANGELOG (bewusste Abweichung); config.yaml nur auskommentierte Beispiele (git diff config.yaml).
  Status: CONFIRMED

## Herkunft der Vorbedingungen

kein Sprachprofil konfiguriert (`precondition_origins.default_lang`); keine Tabelle angehängt, keine verdächtigen Zeilen zu füllen. Der Weg der neuen Felder (`handoff_same.pane`, `handed_over_panes`, `handoff.pane`) wurde dennoch geprüft: Bedingung davor ist ein gesetztes `HERDR_PANE_ID` und ein erfolgreicher `pane get`; Tests dafür: test_already_only_for_same_pane_legacy_marker_counts, test_started_yes_only_after_pane_exists, test_cleanup_closes_on_done_mark_with_marker_never_on_alarm_marks.

## Verdict

═══════════════════════════════════════
VERDICT: VERIFIED
═══════════════════════════════════════
Die Umsetzung hält der Gegenprüfung stand (zwei Runden).
Tests: 257 passed (gezielt, 0 failed), Gesamtlauf 4508 passed, 0 failed, 27 übersprungen (Bestand, nicht in diesen Dateien)
Edge cases: geprüft, kein kritischer Pfad gebrochen; drei LOW-Schönheitsfehler (F001 bis F003)
Regressions: keine gefunden (context-Ausgabe ohne herdr, Cloud und manual identisch zu HEAD)
Checklist: 28/28 Punkte belegt

## Geprüfte Dateien

- sha256:eb09097a473ce695b50f3e015201a160e30b039aea465ecc1ceb3cee59a318d9  .claude-plugin/plugin.json
- sha256:ca4bad37d65bb8bc42b8dcbe3c8952770662fdbb95258a00b0e8528c7c1ce8b9  core/commands/50-implement.md
- sha256:196965fa1c9d54b6218c791e2497348a1bd0e5d86b1036cf151389811f994a51  core/hooks/handoff_file.py
- sha256:db4258147d69d2234e39a7ca565b7c8df9f70affc46d438aceba57e4a0f8dd7f  core/hooks/herdr_bridge.py
- sha256:5bc7da5ced880a632ea142b34645aeacbf8d08bf27e9edb2592860b086991745  core/hooks/hook_utils.py
- sha256:4ddb469608998ab3d1075d69170c5983019a159b0bc34268c0dd97aa03dc2f66  core/hooks/phase_listener.py
- sha256:21fe9094de082abe49871b3aaa6a32a14b117ec5f68ae93ea5ce1d1fa88c4f13  core/hooks/session_banner.py
- sha256:5668b5fc1b99a94803261d4d422908017fd3ba3242730c987f1b710acac18dfe  core/hooks/workflow.py
- sha256:d9dd674947cf39669d87d39d2f3f72adc8802c9e53e7b438b11b2263f660721d  tests/test_feat_696_handoff_same.py
- sha256:6796b16b17685d202e2602b51e2c2fad227785488b5544e084a1d95c79a4d9b2  tests/test_plugin_refresh_746.py
- sha256:8bd21ba82736b7080ce4d01b17538f622a4b097436d26a196e9f02666294c861  tests/test_skills_sync.py

## Prüfbasis

- base: 77735b0886c1a76879c8c0cb79053adf1e5f3e4e
- blob:c6f264757440531eee26ded8be8da0a3b3a23e76  .claude-plugin/plugin.json
- blob:eb18e4038252084a8f952f8607dfb729ef450e30  core/commands/50-implement.md
- blob:426d82b0c4af84948aaea966d7ff2f7b9ae39c10  core/hooks/handoff_file.py
- blob:ea9782ebfdecf9fabf85e6cb5899a40b47df42f6  core/hooks/herdr_bridge.py
- blob:119a48c1f144967cc8a4a38c11a9edbebfedcb3c  core/hooks/hook_utils.py
- blob:84a0c96186a77db38fa57af40f11ebe40aa296b1  core/hooks/phase_listener.py
- blob:828780740066f9f50c8982610c8a2e793ac75166  core/hooks/session_banner.py
- blob:d6f08ceca35a762269371ec4332503f5413f7f04  core/hooks/workflow.py
- blob:11bc4eb9627ee96d6c9c014f6ca583ca4cd10c27  tests/test_feat_696_handoff_same.py
- blob:51a218152663cb7995eb2ba98bad1ea7eba7fee5  tests/test_plugin_refresh_746.py
- blob:c00ebe39d45a27c2c44afeeb30bb4c1829b08f66  tests/test_skills_sync.py
- fp:f9ce241b670c850251e56f8562311d563da42e700c57d2108023055ae05f3aea  .claude-plugin/plugin.json
- fp:59b9513f6c4cb29cd30126773b17df613e8990fe2f47b13c0f8e299cc9bbca41  core/commands/50-implement.md
- fp:737eeb8061cc341f6aab2cecad91284c9fa328cddb7511f90689f4a678541131  core/hooks/handoff_file.py
- fp:ca67509e34508877607a733e6da48adcc6f5462acb07829483de6203696590f9  core/hooks/herdr_bridge.py
- fp:f6c29ab148c65559dcd6166820c58aefdd2c55a92be635630aff0871cd6d763a  core/hooks/hook_utils.py
- fp:e38c9042b7588ccef0b4b54c179511f48de34c5b94460e4841a5886fce9e4223  core/hooks/phase_listener.py
- fp:a08b56ea66bd9f2ad2f57fcbb42cc72c2176c48966abf2aad099c64c11a7c445  core/hooks/session_banner.py
- fp:f132948a4634a746c76619bb16e2f56bd8adccaab19001002dd044b8ab4ce026  core/hooks/workflow.py
- fp:72f6e85db71eca7ab0f6db6316f49f62d72d84cf9093bdf5d358dbc696d0cf5f  tests/test_feat_696_handoff_same.py
- fp:6a290b3033d207020fc6ff1d3d10780d7e0d31b83c54d76d65ed9f5072ef6f80  tests/test_plugin_refresh_746.py
- fp:7e23e25ad7e11ceb5acef999a3fbe8dd314366d25a504f951634d6d2771b2963  tests/test_skills_sync.py

## Geprüfte Dateien

- sha256:eb09097a473ce695b50f3e015201a160e30b039aea465ecc1ceb3cee59a318d9  .claude-plugin/plugin.json
- sha256:ca4bad37d65bb8bc42b8dcbe3c8952770662fdbb95258a00b0e8528c7c1ce8b9  core/commands/50-implement.md
- sha256:196965fa1c9d54b6218c791e2497348a1bd0e5d86b1036cf151389811f994a51  core/hooks/handoff_file.py
- sha256:db4258147d69d2234e39a7ca565b7c8df9f70affc46d438aceba57e4a0f8dd7f  core/hooks/herdr_bridge.py
- sha256:5bc7da5ced880a632ea142b34645aeacbf8d08bf27e9edb2592860b086991745  core/hooks/hook_utils.py
- sha256:4ddb469608998ab3d1075d69170c5983019a159b0bc34268c0dd97aa03dc2f66  core/hooks/phase_listener.py
- sha256:21fe9094de082abe49871b3aaa6a32a14b117ec5f68ae93ea5ce1d1fa88c4f13  core/hooks/session_banner.py
- sha256:5668b5fc1b99a94803261d4d422908017fd3ba3242730c987f1b710acac18dfe  core/hooks/workflow.py
- sha256:d9dd674947cf39669d87d39d2f3f72adc8802c9e53e7b438b11b2263f660721d  tests/test_feat_696_handoff_same.py
- sha256:6796b16b17685d202e2602b51e2c2fad227785488b5544e084a1d95c79a4d9b2  tests/test_plugin_refresh_746.py
- sha256:8bd21ba82736b7080ce4d01b17538f622a4b097436d26a196e9f02666294c861  tests/test_skills_sync.py

## Prüfbasis

- base: 77735b0886c1a76879c8c0cb79053adf1e5f3e4e
- blob:c6f264757440531eee26ded8be8da0a3b3a23e76  .claude-plugin/plugin.json
- blob:eb18e4038252084a8f952f8607dfb729ef450e30  core/commands/50-implement.md
- blob:426d82b0c4af84948aaea966d7ff2f7b9ae39c10  core/hooks/handoff_file.py
- blob:ea9782ebfdecf9fabf85e6cb5899a40b47df42f6  core/hooks/herdr_bridge.py
- blob:119a48c1f144967cc8a4a38c11a9edbebfedcb3c  core/hooks/hook_utils.py
- blob:84a0c96186a77db38fa57af40f11ebe40aa296b1  core/hooks/phase_listener.py
- blob:828780740066f9f50c8982610c8a2e793ac75166  core/hooks/session_banner.py
- blob:d6f08ceca35a762269371ec4332503f5413f7f04  core/hooks/workflow.py
- blob:11bc4eb9627ee96d6c9c014f6ca583ca4cd10c27  tests/test_feat_696_handoff_same.py
- blob:51a218152663cb7995eb2ba98bad1ea7eba7fee5  tests/test_plugin_refresh_746.py
- blob:c00ebe39d45a27c2c44afeeb30bb4c1829b08f66  tests/test_skills_sync.py
- fp:f9ce241b670c850251e56f8562311d563da42e700c57d2108023055ae05f3aea  .claude-plugin/plugin.json
- fp:59b9513f6c4cb29cd30126773b17df613e8990fe2f47b13c0f8e299cc9bbca41  core/commands/50-implement.md
- fp:737eeb8061cc341f6aab2cecad91284c9fa328cddb7511f90689f4a678541131  core/hooks/handoff_file.py
- fp:ca67509e34508877607a733e6da48adcc6f5462acb07829483de6203696590f9  core/hooks/herdr_bridge.py
- fp:f6c29ab148c65559dcd6166820c58aefdd2c55a92be635630aff0871cd6d763a  core/hooks/hook_utils.py
- fp:e38c9042b7588ccef0b4b54c179511f48de34c5b94460e4841a5886fce9e4223  core/hooks/phase_listener.py
- fp:a08b56ea66bd9f2ad2f57fcbb42cc72c2176c48966abf2aad099c64c11a7c445  core/hooks/session_banner.py
- fp:f132948a4634a746c76619bb16e2f56bd8adccaab19001002dd044b8ab4ce026  core/hooks/workflow.py
- fp:72f6e85db71eca7ab0f6db6316f49f62d72d84cf9093bdf5d358dbc696d0cf5f  tests/test_feat_696_handoff_same.py
- fp:6a290b3033d207020fc6ff1d3d10780d7e0d31b83c54d76d65ed9f5072ef6f80  tests/test_plugin_refresh_746.py
- fp:7e23e25ad7e11ceb5acef999a3fbe8dd314366d25a504f951634d6d2771b2963  tests/test_skills_sync.py
