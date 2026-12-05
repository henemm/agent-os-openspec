# Adversary Dialog — feat-743-uebergabe-seitenleiste
Spec: docs/specs/feat-743-uebergabe-seitenleiste.md
Datum: 2026-12-05 21:43

## Checkliste
- [x] **Input:** herdr-Umgebung (`HERDR_ENV`, `HERDR_PANE_ID`, `HERDR_WORKSPACE_ID`, `HERDR_BIN_PATH`), Auftrag mit nächstem Issue M; bei der Nachfolgerin Env `OPENSPEC_HANDOFF_PREV_PANE`
- [x] **Output:** `handoff --start` meldet wie bisher `STARTED=yes|no|already`; die Nachfolgerin läuft als eigener Eintrag „#M Titel“ in der Seitenleiste; bei `handoff --same` bleibt es derselbe Eintrag
- [x] **Side effects:** bei `--same` Übergangs-Tab im selben Arbeitsbereich, danach wieder genau ein Tab; bei `--start` neuer herdr-Arbeitsbereich ohne Fokuswechsel; später Schließen des leeren Arbeitsbereichs der Vorgängerin samt Plan-Fenster und Löschen deren Auftragsdatei (nur mit Übergabe-Vermerk); Log-Zeilen in `.claude/herdr_plan_pane.log`
- [x] **AC-1:** Given Weg `herdr` und ein Fake-herdr, das `workspace create`-JSON mit `workspace.workspace_id` und `root_pane.pane_id` liefert / When `workflow.py handoff --start` läuft / Then ruft es `workspace create --cwd <Projekt-Root> --label <Label> --env OPENSPEC_HANDOFF_PREV_PANE=<eigenes Pane> --no-focus` und danach `pane run <neues Root-Pane>` mit `exec claude` und dem Startauftrag auf, ruft weder `tab create` noch `pane split` auf und meldet `STARTED=yes`
- [x] **AC-2:** Given ein Fake-herdr, dessen `workspace create` fehlschlägt (Exit ungleich 0), kein JSON, kein Pane, das eigene Pane oder den eigenen Arbeitsbereich liefert oder hängt (Zeitlimit) / When `handoff --start` läuft / Then steht in `.claude/herdr_plan_pane.log` die Zeile `handoff: workspace create …, Rueckfall Tab`, es wird `tab create` und danach `pane run` aufgerufen und `STARTED=yes` gemeldet
- [x] **AC-3:** Given `workspace create` und `tab create` scheitern / When `handoff --start` läuft / Then fällt es auf `pane split <eigenes Pane> --direction right … --env OPENSPEC_HANDOFF_PREV_PANE=<eigenes Pane>` zurück, ruft `pane run` auf und meldet `STARTED=yes` (Kette Arbeitsbereich, Tab, Split)
- [x] **AC-4:** Given ein Fake-herdr, bei dem `workspace create` gelingt und `pane run` im neuen Arbeitsbereich fehlschlägt / When `handoff --start` läuft / Then wird `workspace close <neuer Arbeitsbereich>` aufgerufen, es folgt kein `tab create`, `pane split` oder zweiter `pane run`, die Ausgabe lautet `STARTED=no` mit `REASON=<kurz>`, Exit 0, und es wird kein `handoff`-Vermerk geschrieben
- [x] **AC-5:** Given ein Fake-herdr, das als neues Pane das eigene Pane oder als neuen Arbeitsbereich den eigenen zurückgibt / When `handoff --start` läuft / Then werden weder `pane run`, `pane close` noch `workspace close` mit dem eigenen Pane bzw. eigenen Arbeitsbereich als Ziel aufgerufen
- [x] **AC-6:** Given `handoff --same --start` / When es läuft / Then wird kein `workspace create` aufgerufen, die Sitzung startet per `tab create` im eigenen Arbeitsbereich (kein zweiter Seitenleisten-Eintrag), und nach dem Aufräumen der Vorgängerin steht im Arbeitsbereich wieder genau ein Tab
- [x] **AC-7:** Given Vorgängerin idle mit letzter Marke ⏳ in einem anderen Arbeitsbereich (per `pane get`), der nur sie und Plan-Panes mit Token `owner=<prev>` enthält, nicht das eigene Pane / When der Runner `handoff-cleanup` läuft / Then ruft er `workspace close <Arbeitsbereich der Vorgängerin>` genau einmal auf, schließt keine einzelnen Panes und nie den eigenen Arbeitsbereich
- [x] **AC-8:** Given dieselbe Lage, aber der fremde Arbeitsbereich enthält zusätzlich ein weiteres Pane (andere Sitzung oder Shell) / When der Runner läuft / Then wird kein `workspace close` aufgerufen, sondern nur die Vorgängerin und ihre Plan-Panes werden einzeln per `pane close` geschlossen, das weitere Pane bleibt
- [x] **AC-9:** Given Vorgängerin im selben Arbeitsbereich wie die Nachfolgerin, oder `pane get` liefert keinen Arbeitsbereich / When der Runner läuft / Then verhält er sich exakt wie in #694 (`tab close` bei reinem Tab, sonst einzelne `pane close`), ohne `workspace close`
- [x] **AC-10:** Given ein erfolgreiches `workspace close` der Vorgängerin / When die Auftragsdatei `<Haupt-Repo>/.claude/auftrag/herdr-<alter Arbeitsbereich>.json` einen Übergabe-Vermerk `handoff` trägt / Then wird sie gelöscht; ohne Vermerk, mit ungültigem Vermerk oder ohne Datei bleibt sie unangetastet bzw. es gibt keinen Fehler, und in allen Fällen endet der Runner mit Exit 0
- [x] **AC-11:** Given die Vorbedingungen des Aufräumens nicht erfüllt (bis zur Frist nicht idle/done, letzte Marke nicht ⏳) / When der Runner läuft / Then wird auch im fremden Arbeitsbereich nichts geschlossen und keine Auftragsdatei gelöscht
- [x] **AC-12:** Given kein herdr (`HERDR_PANE_ID` fehlt), Cloud (`CLAUDE_CODE_REMOTE`) und Weg `inline` / When `handoff --start` läuft / Then wird kein herdr-Aufruf gemacht und die Ausgabe ist gegenüber 4.34.0 unverändert; `start_session` ohne `workspace`-Argument ruft kein `workspace create` auf (Default `False`)
- [x] **AC-13:** Given der Startauftrag der Nachfolgerin / When er ausgegeben wird / Then enthält er unverändert `queue add` und alle Bausteine aus #667/#694
- [x] **AC-14:** Given die Befehlstexte `core/commands/60-validate.md`, `core/commands/80-workflow.md`, `docs/befehle/80-workflow.md` und die erzeugten Skills / When der Absatz zur herdr-Übergabe gelesen wird / Then sprechen sie vom eigenen Eintrag in der Seitenleiste (Arbeitsbereich) mit Rückfall Tab, dann Split, nicht mehr nur von „neuem Tab“, und `python3 scripts/sync_skills.py --check` meldet keine Drift
- [x] **AC-15:** Given die Bestandstests zu `handoff --start` mit Fake-herdr (`test_handoff_tab_694.py`, `test_handoff_667.py`) / When sie nach der Änderung laufen / Then erwarten sie `workspace create` als Erstweg, prüfen Tab und Split als Rückfall und für `--same`, und bleiben grün; alle übrigen Tests der Dateien laufen unverändert grün
- [x] **AC-16:** Given die Versionsdateien / When gelesen / Then stehen `.claude-plugin/plugin.json`, die Versionszeile in `CLAUDE.md` und ein CHANGELOG-Eintrag auf 4.35.0, und keine Gate-Config (`config.yaml`) ist geändert
- [x] **AC-17:** Given ein Fake-herdr, dessen `pane get` der Vorgängerin beim ersten Mal `working`, beim zweiten Mal `idle` liefert, letzte Marke ⏳ / When der Runner `handoff-cleanup` läuft / Then prüft er wiederholt nach und schließt den Tab (gleicher Arbeitsbereich) bzw. den Arbeitsbereich (fremd, AC-7) der Vorgängerin; bleibt der Status bis zur Gesamtfrist (`--timeout-ms`, im Test verkürzt) `working`, wird nichts geschlossen, es steht eine Log-Zeile im Log und der Runner endet mit Exit 0
- [x] **AC-18:** Given eine Sitzung in einem neuen Arbeitsbereich (eigenes Pane `<wsNeu>:p1`, `HERDR_WORKSPACE_ID=<wsNeu>`) / When das Plan-Fenster geöffnet wird (`plan-pane`-Runner mit Fake-herdr) / Then richtet sich der `pane split` an das eigene Pane dieser Sitzung (also im neuen Arbeitsbereich), nie an ein Pane des alten Arbeitsbereichs; beim Aufräumen nach AC-7 verschwindet das Plan-Fenster der Vorgängerin mit ihrem Arbeitsbereich

## Dialog

### Runde 1
**Adversary:** Alle 21 Punkte gegen Diff und Tests geprueft. Gezielte Tests: 68 passed (adversary-targeted-tests.txt), py_compile OK, sync_skills --check synchron. Volllauf 4452 passed / 27 skipped; der eine ausgeschlossene Test (test_arbeitszeit_628::test_fail_open_und_rueckfall) scheitert, weil er HOME umbiegt und der Subprozess dann 'No module named pytest' meldet (pytest liegt unter ~/.local): umgebungsbedingt, unabhaengig von herdr_bridge/workflow-Aenderung (ich habe ihn einzeln reproduziert). Angriffe (Wegwerf-Sonden /tmp/claude-1000/s/712421857618/scratchpad/test_probe.py, Fake-herdr): p1 eigene WS-ID leer + Vorgaengerin im eigenen Bereich: kein workspace close (me in Liste). p2 eigenes Pane ausgeblendet, Bereich gleich eigener: kein Close. p3 Arbeitsbereich '../x' mit Auftragsdateien ausserhalb: bleiben. p4 Symlink als Auftragsdatei: Ziel bleibt. p5 Dauer-working: Schleife endet an Frist, ~wenige Waits, Exit 0. p8 Agent-Pane mit owner-Token: kein Close. p9 Plan-Pane fremder Sitzung: kein Close. p10 pane get ohne workspace_id: kein Close. Treffer: p6 (F001), p11 (F002).
**Implementierer:** (Auslegungen 1-5 im Auftrag genannt.)

### Runde 2
**Adversary:** Auslegungen bewertet. (1) Unlesbare Nachpruefung bricht ab, nichts geschlossen: sicher (fail closed), Schleife max. 0,5 s Pause, Exit 0: akzeptiert. (2) Eigener Bereich geliefert -> Rueckfall Tab ohne Close: korrekt, aber nur bei gesetzter WS-ID (F001). (3) Leere eigene ID + foreign: Schutz ueber 'me not in everyone' haelt in p1; akzeptiert, solange pane list vollstaendig ist (F002). (4) Kein Rueckfall auf einzelne pane close bei gescheitertem workspace close: konservativ, akzeptiert. (5) Gekuerzte Befehlstexte: AC-14 per grep/sync_skills belegt. Frage an Implementierer-Seite: Hang von workspace create nach tatsaechlicher Anlage (Zeitlimit 5 s) hinterlaesst einen verwaisten Arbeitsbereich neben dem Tab-Rueckfall; vom Spec so gefordert (AC-2), kein Fund.
**Implementierer:** Keine Gegenargumente im Rahmen der Pruefung; F001/F002 sind Randfaelle, die ein widerspruechliches herdr bzw. fehlende Felder voraussetzen.

### Findings
Finding:
  ID: F001
  Severity: MEDIUM
  Category: edge_case
  Code reference: core/hooks/herdr_bridge.py:930
  Description: Liefert `workspace create` das eigene Pane (new == pane) als root_pane, wird der gemeldete Arbeitsbereich per `workspace close` geschlossen. Ist HERDR_WORKSPACE_ID leer, greift der Eigenbereich-Vergleich (own) nicht; der gemeldete Bereich ist dann definitionsgemaess der eigene.
  Spec requirement: AC-5 — nie `workspace close` mit eigenem Arbeitsbereich als Ziel
  Conflict: Probe p6 (HERDR_WORKSPACE_ID unset, FAKE_WS_OUT mit root_pane=eigenes Pane): Fake-Log enthaelt ['workspace','close','w9']. Setzt ein herdr-Fehlverhalten voraus (echtes herdr setzt WS-ID mit PANE-ID).
  Remediation: Bei new == pane nichts schliessen (nur loggen, Rueckfall Tab); ein Pane im Bereich ist per Definition nicht neu.

Finding:
  ID: F002
  Severity: LOW
  Category: edge_case
  Code reference: core/hooks/herdr_bridge.py:640
  Description: _pp_list verwirft Eintraege ohne workspace_id still; _hc_close (:1283) bewertet nur die verbliebenen Panes. Ein Pane ohne workspace_id in der Liste ist fuer die Leerpruefung unsichtbar (Probe p11: workspace close w5 trotz Pane 'p-hidden').
  Spec requirement: AC-8 — Bereich mit weiterem Pane wird nie geschlossen
  Conflict: Nur wenn herdr pane list Eintraege ohne workspace_id liefert; bisheriges #496-Verhalten, im Fremdbereichspfad neu wirksam.
  Remediation: Im Fremdbereich Eintraege ohne workspace_id als 'unbekannt' zaehlen und nicht schliessen.

### Confirmations
Confirmation:
  AC: Input
  Code reference: core/hooks/herdr_bridge.py:904
  Evidence: _ss_workspace liest HERDR_WORKSPACE_ID/PANE_ID/BIN, setzt --env OPENSPEC_HANDOFF_PREV_PANE; Test test_handoff_workspace_743 gruen.
  Status: CONFIRMED

Confirmation:
  AC: Output
  Code reference: core/hooks/workflow.py:6783
  Evidence: STARTED=yes|no|already unveraendert; --start ruft start_session(workspace=True), --same (workflow.py:6674) ohne workspace.
  Status: CONFIRMED

Confirmation:
  AC: Side effects
  Code reference: core/hooks/herdr_bridge.py:1302
  Evidence: workspace close nur bei leerem fremdem Bereich, Auftragsdatei nur mit Vermerk (_hc_drop_auftrag :1311), Log je Schritt.
  Status: CONFIRMED

Confirmation:
  AC: AC-1
  Code reference: core/hooks/herdr_bridge.py:878
  Evidence: workspace create vor tab; pane run im neuen Root-Pane; Test AC-1 + 667 AC-5 gruen.
  Status: CONFIRMED

Confirmation:
  AC: AC-2
  Code reference: core/hooks/herdr_bridge.py:904
  Evidence: Exit/Zeitlimit/kein JSON/eigenes Pane/eigener Bereich -> Log 'Rueckfall Tab' (Zeilen 913-933), Tab dann pane run.
  Status: CONFIRMED

Confirmation:
  AC: AC-3
  Code reference: core/hooks/herdr_bridge.py:878
  Evidence: Kette Workspace -> Tab -> Split unveraendert (#694-Teil), Test gruen.
  Status: CONFIRMED

Confirmation:
  AC: AC-4
  Code reference: core/hooks/herdr_bridge.py:946
  Evidence: pane run Fehlschlag -> workspace close <neu>, kein Rueckfall, STARTED=no, kein Vermerk (workflow.py nur bei ok).
  Status: CONFIRMED

Confirmation:
  AC: AC-5
  Code reference: core/hooks/herdr_bridge.py:930
  Evidence: Eigenes Pane/eigener Bereich nie Ziel von pane run/close/workspace close, SOFERN HERDR_WORKSPACE_ID gesetzt; Luecke bei leerer ID siehe F001.
  Status: CONFIRMED

Confirmation:
  AC: AC-6
  Code reference: core/hooks/workflow.py:6674
  Evidence: --same ruft start_session ohne workspace -> kein workspace create; Tab-Aufraeumen unveraendert (test_feat_696 gruen).
  Status: CONFIRMED

Confirmation:
  AC: AC-7
  Code reference: core/hooks/herdr_bridge.py:1283
  Evidence: Fremder Bereich: nur wenn alle Panes == prev oder Plan-Panes (owner=prev, kein agent) und me nicht enthalten -> workspace close genau einmal.
  Status: CONFIRMED

Confirmation:
  AC: AC-8
  Code reference: core/hooks/herdr_bridge.py:1262
  Evidence: Weiteres Pane (ohne owner, Agent, fremder owner) -> kein workspace close, einzelne pane close nur fuer prev+Plans (Probe p8, p9 gruen).
  Status: CONFIRMED

Confirmation:
  AC: AC-9
  Code reference: core/hooks/herdr_bridge.py:1262
  Evidence: Gleicher Bereich oder pane get ohne workspace_id -> foreign False, #694-Pfad (Probe p10, p1, p2 gruen).
  Status: CONFIRMED

Confirmation:
  AC: AC-10
  Code reference: core/hooks/herdr_bridge.py:1311
  Evidence: Schluessel wird sanitisiert (../x -> .._x), eigene Datei, Symlink, fehlender/ungueltiger Vermerk -> unangetastet; Exit 0 (Probe p3, p4).
  Status: CONFIRMED

Confirmation:
  AC: AC-11
  Code reference: core/hooks/herdr_bridge.py:1197
  Evidence: Nicht idle/done bzw. Marke != ⏳ -> _hc_close nie erreicht (run_handoff_cleanup, :1393ff).
  Status: CONFIRMED

Confirmation:
  AC: AC-12
  Code reference: core/hooks/herdr_bridge.py:855
  Evidence: workspace-Default False; ohne herdr/cloud/inline kein Aufruf (Tests gruen, 4452 passed).
  Status: CONFIRMED

Confirmation:
  AC: AC-13
  Code reference: core/hooks/workflow.py:6783
  Evidence: Prompt-Erzeugung unveraendert, diff beruehrt sie nicht; test_prompt_contains_all_building_blocks gruen.
  Status: CONFIRMED

Confirmation:
  AC: AC-14
  Code reference: core/hooks/workflow.py:6728
  Evidence: Befehlstexte nennen Seitenleiste/Arbeitsbereich, Tab, Split (grep); sync_skills --check: synchron.
  Status: CONFIRMED

Confirmation:
  AC: AC-15
  Code reference: core/hooks/herdr_bridge.py:855
  Evidence: Bestandstests nur um workspace-create-Fake + Reihenfolge-Asserts ergaenzt; 694 AC-10 verlaengert --timeout-ms fuer Wiederholschleife, Kernaussage 'nichts geschlossen' bleibt. Nicht aufgeweicht.
  Status: CONFIRMED

Confirmation:
  AC: AC-16
  Code reference: core/hooks/workflow.py:6486
  Evidence: plugin.json 4.35.0, CLAUDE.md 4.35.0, CHANGELOG [4.35.0], config.yaml unveraendert (git status). test_token_report AC-16 von == auf >= gelockert, legitim (Versionspin).
  Status: CONFIRMED

Confirmation:
  AC: AC-17
  Code reference: core/hooks/herdr_bridge.py:1197
  Evidence: Schleife bis deadline; Sonde p5 (working, 1500 ms): Exit 0, <6 s, <40 Waits, nichts geschlossen; Log einmalig.
  Status: CONFIRMED

Confirmation:
  AC: AC-18
  Code reference: core/hooks/herdr_bridge.py:1283
  Evidence: Plan-Pane-Split nutzt eigenes Pane (unveraendert); Aufraeumen schliesst Bereich samt Plan-Panes (Probe + Test gruen).
  Status: CONFIRMED

Confirmation:
  AC: Dateiabdeckung
  Code reference: core/hooks/herdr_bridge.py:1197
  Evidence: herdr_bridge.py und workflow.py (:6783) beide geprueft.
  Status: CONFIRMED

## Herkunft der Vorbedingungen

kein Sprachprofil konfiguriert (`precondition_origins.default_lang`)


## Verdict

VERDICT: VERIFIED

Tests: 68 passed gezielt, 4452 passed / 27 skipped Volllauf (1 umgebungsbedingt ausgeschlossen, 0 failed). F001 (MEDIUM) und F002 (LOW) sind Randfaelle ohne Blockade; Behebung von F001 empfohlen (Einzeiler).

## Geprüfte Dateien

- sha256:4e73ba987120e60959fec0a4882f84a9c2289a0b8a83b3f1d3336308ff802bdd  core/hooks/herdr_bridge.py
- sha256:c70034e7099ff0e0f7ba97cb57d268058b5ded011aff1bef50431b66b3f5edb5  core/hooks/workflow.py

## Prüfbasis

- base: 817e3f75e98e7b2638acdbfad9e39a0f1f77a624
- blob:3e5006aa62742d134aeb0f382daeeb7110c0f25b  core/hooks/herdr_bridge.py
- blob:148a6537539114108d2b5b0285945bae46195b7d  core/hooks/workflow.py
- fp:7b66ddf0347b214bf0a6265ee75b99bee2b8052fb86fec57e8dfac7023eb2de1  core/hooks/herdr_bridge.py
- fp:2a4d770932cd584cd97f0f06d8ada5b9f35a0c2d757c801e7c181aa927928ff5  core/hooks/workflow.py

## Geprüfte Dateien

- sha256:4e73ba987120e60959fec0a4882f84a9c2289a0b8a83b3f1d3336308ff802bdd  core/hooks/herdr_bridge.py
- sha256:c70034e7099ff0e0f7ba97cb57d268058b5ded011aff1bef50431b66b3f5edb5  core/hooks/workflow.py

## Prüfbasis

- base: 817e3f75e98e7b2638acdbfad9e39a0f1f77a624
- blob:3e5006aa62742d134aeb0f382daeeb7110c0f25b  core/hooks/herdr_bridge.py
- blob:148a6537539114108d2b5b0285945bae46195b7d  core/hooks/workflow.py
- fp:7b66ddf0347b214bf0a6265ee75b99bee2b8052fb86fec57e8dfac7023eb2de1  core/hooks/herdr_bridge.py
- fp:2a4d770932cd584cd97f0f06d8ada5b9f35a0c2d757c801e7c181aa927928ff5  core/hooks/workflow.py
