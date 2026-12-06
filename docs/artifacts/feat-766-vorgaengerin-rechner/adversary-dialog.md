# Adversary Dialog — feat-766-vorgaengerin-rechner
Spec: docs/specs/feat-766-vorgaengerin-rechner.md
Datum: 2026-12-06 19:56

## Checkliste
- [x] **Input:** herdr-Umgebung auf dem Quell-Rechner (`HERDR_PANE_ID`, `HERDR_WORKSPACE_ID`, `HERDR_BIN_PATH`), Rechner-Einstellung für den Fernstart (#585), Auftrag mit nächstem Issue
- [x] **Output:** `handoff --start` meldet wie bisher `STARTED=yes|no|already`; im Fernweg zusätzlich `CLEANUP=self|no`
- [x] **Side effects:** abgelöster Runner `herdr_bridge.py handoff-cleanup-self` auf dem Quell-Rechner; nach sauberer Übergabe und bestätigter Nachfolgerin wird der eigene Arbeitsbereich (sonst Tab, sonst Pane) geschlossen und gegebenenfalls die eigene Auftragsdatei entfernt; Log-Zeilen in `.claude/herdr_plan_pane.log`
- [x] **AC-1:** Given ein Stub-herdr, bei dem `--machine iMac workspace create`, `pane run` und `pane get <neu>` gelingen / When `start_session_remote(..., info=d)` mit einem leeren dict `d` läuft / Then liefert es `(True, …)` und `d["pane"]` ist die neue Pane-Kennung, `d["workspace"]` der neue Arbeitsbereich; scheitert `pane run` oder `pane get`, liefert es `(False, …)` und `d` bleibt leer; ohne `info` ist das Verhalten unverändert
- [x] **AC-2:** Given Weg `herdr`, Rechner-Einstellung gesetzt und ein Stub-herdr mit erfolgreichem Fernstart / When `workflow.py handoff --start` läuft / Then wird genau ein Runner `herdr_bridge.py handoff-cleanup-self --machine <m> --successor <neue Pane>` abgelöst gestartet (`start_new_session=True`), die Ausgabe enthält `STARTED=yes`, danach `CLEANUP=self` und unverändert `FOOTER=` mit ⏳
- [x] **AC-3:** Given der Fernstart scheitert und der lokale Start gelingt, oder der Weg ist nicht `herdr`, oder `handoff --same --start` läuft / When `handoff` läuft / Then wird kein `handoff-cleanup-self`-Runner gestartet und die Ausgabe enthält keine `CLEANUP=`-Zeile; die übrige Ausgabe gleicht der von 4.43.1
- [x] **AC-4:** Given `start_self_cleanup` mit ungültigem Rechnernamen, ungültiger Pane-Kennung, ohne herdr oder mit einem `Popen`, das eine Ausnahme wirft / When es aufgerufen wird / Then gibt es `False` zurück, startet keinen Prozess, schreibt nichts auf stdout/stderr und wirft nicht; `cmd_handoff` gibt dann `CLEANUP=no` aus und bleibt bei `STARTED=yes`
- [x] **AC-5:** Given Runner mit eigener Pane idle, letzter Marke ⏳, Nachfolgerin per `--machine iMac pane get <neu>` mit Exit 0 und eigenem Arbeitsbereich, der nur die eigene Pane und ihre Plan-Panes (`owner=<eigene Pane>`) enthält / When `handoff-cleanup-self` läuft / Then ruft er genau einmal `workspace close <eigener Arbeitsbereich>` auf, keine einzelnen `pane close`, und endet mit Exit 0
- [x] **AC-6:** Given dieselbe Lage wie AC-5 und eine eigene Auftragsdatei `herdr-<eigener Arbeitsbereich>.json` / When `workspace close` gelingt / Then wird die Datei nur entfernt, wenn sie einen gültigen Vermerk `handoff` trägt; ohne Vermerk oder bei gescheitertem `workspace close` bleibt sie unangetastet
- [x] **AC-7:** Given der eigene Arbeitsbereich enthält zusätzlich ein fremdes Pane, der Tab der eigenen Pane aber nur sie und ihre Plan-Panes / When der Runner schließt / Then ruft er `tab close <eigener Tab>` auf und kein `workspace close`; liegt auch im Tab ein fremdes Pane, werden nur die eigenen Plan-Panes und zuletzt die eigene Pane per `pane close` geschlossen; das fremde Pane wird in keinem Fall geschlossen
- [x] **AC-8:** Given die eigene Pane bleibt bis zur Frist (`--timeout-ms`, im Test verkürzt) nicht idle/done, oder ihre letzte Marke ist nicht ⏳ (z. B. ❗), oder ✅ ohne Übergabe-Vermerk / When der Runner läuft / Then wird nichts geschlossen, es steht eine Log-Zeile im Log, Exit 0; bei ✅ mit Vermerk `handoff.pane = <eigene Pane>` wird geschlossen
- [x] **AC-9:** Given Vorbedingungen erfüllt, aber `--machine iMac pane get <neu>` liefert Exit ungleich 0, Zeitlimit oder Fehler / When der Runner läuft / Then wird nichts geschlossen und die Log-Zeile nennt die nicht bestätigte Nachfolgerin
- [x] **AC-10:** Given ungültige Argumente (fehlendes `--machine`/`--successor`, Rechnername oder Pane-Kennung mit Leerzeichen, Shell-Zeichen oder über 64 Zeichen, `--successor` gleich der eigenen Pane) oder kein herdr / When `herdr_bridge.py handoff-cleanup-self …` läuft / Then gibt es keinen einzigen herdr-Aufruf, eine Log-Zeile `ABBRUCH`, keine Ausgabe auf stdout/stderr und Exit 0
- [x] **AC-11:** Given ein Stub-herdr, das bei jedem Aufruf abstürzt oder hängt, und eine schon gehaltene Sperre `herdr_handoff_cleanup_<eigene Pane>.lock` eines lebenden Prozesses / When der Runner läuft / Then endet er immer mit Exit 0, schließt nichts, und im Sperrfall macht er keinen herdr-Aufruf; eine eigene Sperre ist nach dem Lauf entfernt
- [x] **AC-12:** Given `_handoff_queue_add` mit Hook-Pfad `~/.claude/plugins/x y/core/hooks` und Notiz `~/geheim x` bzw. Spur `~/s` / When die Zeile gebaut wird / Then beginnt sie mit `python3 ~/'.claude/plugins/x y/core/hooks/workflow.py' ` und Notiz sowie Spur erscheinen vollständig quotiert (`'~/geheim x'`, `'~/s'`), kein weiteres unquotiertes `~/`
- [x] **AC-13:** Given die Versionsdateien und die Doku / When gelesen / Then stehen `.claude-plugin/plugin.json`, die CLAUDE.md-Versionszeile und ein CHANGELOG-Eintrag auf 4.44.0, `docs/architektur.md` nennt `handoff-cleanup-self`, und keine Gate-Config ist geändert
- [x] **AC-14:** Given die Bestandstests zu #585, #694, #743 / When sie nach der Änderung laufen / Then bleiben sie grün; `test_queue_add_tilde_unquoted_rest_quoted` erwartet die F001-Quotierung

## Dialog

### Runde 1
**Adversary:** Angriff auf die Kernbehauptungen: (1) Runner schliesst nie fremde Panes, (2) nie ohne saubere Uebergabe und bestaetigte Nachfolgerin, (3) `start_self_cleanup` ist stumm und wirft nie, (4) lokaler Weg / `--same` ohne `CLEANUP=`, (5) keine Shell-Injection. Beweise: Diff gelesen, Zieltests und eigener Probe-Lauf mit Stub-herdr (scratchpad `probe/run.sh`, 17 Lagen) und Popen-Mitschnitt (`probe/ssc.py`).

**Implementierer (Beleg aus Code und Lauf):**

- `pytest tests/test_handoff_self_766.py tests/test_handoff_ort_585.py tests/test_handoff_ort_770.py tests/test_handoff_workspace_743.py tests/test_handoff_tab_694.py`: 72 passed in 83.57s; `py_compile` beider Hooks OK.

Confirmation:
  AC: AC-1
  Code reference: core/hooks/herdr_bridge.py:975
  Evidence: `info["pane"], info["workspace"] = new, ws` steht ausschliesslich im Zweig nach `pane get` Exit 0 direkt vor `return _ss_done(True, ...)`; Fehlerzweige (run/get gescheitert, Exception) fuellen nichts. Test test_remote_start_fills_info_only_on_success gruen (parametrisiert run/get-Fehler).
  Status: CONFIRMED

Confirmation:
  AC: AC-2
  Code reference: core/hooks/workflow.py:7339
  Evidence: `remote = {}` (7326) wird an `_handoff_try_remote(..., remote)` gereicht (7154 `info=info`); nur wenn `ok` und `remote` gefuellt, ruft `_handoff_self_cleanup(remote)` nach `_handoff_mark` den Runner. `CLEANUP=` wird direkt nach `STARTED=` gedruckt (7344), FOOTER danach unveraendert. Runner-argv per Popen-Mitschnitt: `[python, .../herdr_bridge.py, handoff-cleanup-self, --machine, iMac, --successor, r:1]`, `start_new_session=True`, stdio DEVNULL (herdr_bridge.py:1542). Test test_handoff_remote_success_starts_self_cleanup gruen.
  Status: CONFIRMED

Confirmation:
  AC: AC-3
  Code reference: core/hooks/workflow.py:7344
  Evidence: `print(f"CLEANUP={cleanup}")` nur bei `started == "yes" and cleanup`; `cleanup` bleibt "" ausser im Fernweg (remote leer, weil `start_session_remote` info nur bei Erfolg fuellt und der lokale `start_session` kein `info` bekommt). `--same` laeuft ueber `_cmd_handoff_same` (unveraendert, nicht im Diff). Diff zeigt keine weitere Ausgabe-Aenderung gegenueber 4.43.1. Test test_no_self_cleanup_on_local_or_same gruen (lokaler Rueckfall, inline, --same, plus Kontrollfall).
  Status: CONFIRMED

Confirmation:
  AC: AC-4
  Code reference: core/hooks/herdr_bridge.py:1544
  Evidence: `except BaseException: return False` umschliesst alles. Eigene Probe: machine None/`i;m`/65 Zeichen, successor None/int/`-x`/`a b`/65 Zeichen, ohne HERDR_ENV -> False ohne Popen; Popen wirft KeyboardInterrupt -> False; `_pane` wirft SystemExit -> False; keine Ausgabe. `_handoff_self_cleanup` (workflow.py:7159) faengt zusaetzlich und liefert "no". Test test_start_self_cleanup_never_raises_cleanup_no gruen (CLEANUP=no bei STARTED=yes).
  Status: CONFIRMED

Confirmation:
  AC: AC-5
  Code reference: core/hooks/herdr_bridge.py:1604
  Evidence: `workspace close <own>` nur, wenn alle gelisteten Panes (nach `workspace_id == own` gefiltert, `_pp_list`) in {me} ∪ eigene Plan-Panes liegen; danach `return`, kein `pane close`. Probe `only_me` ([me, Plan owner=me]): genau `["workspace","close","w9"]`, rc 0. Test test_self_cleanup_closes_own_workspace gruen.
  Status: CONFIRMED

Confirmation:
  AC: AC-6
  Code reference: core/hooks/herdr_bridge.py:1617
  Evidence: `_hcs_drop_own_auftrag` nur nach erfolgreichem `_hcs_call(workspace close)`; Symlink/keine Datei -> nichts, ungueltiger Vermerk -> bleibt, JSON-Fehler gefangen. Probe: gueltiger Vermerk -> entfernt; `{"queue":[1]}` -> bleibt; Symlink -> bleibt; kaputtes JSON -> bleibt (Log JSONDecodeError). Test test_own_auftrag_removed_only_with_marker_after_close gruen (inkl. gescheitertem workspace close).
  Status: CONFIRMED

Confirmation:
  AC: AC-7
  Code reference: core/hooks/herdr_bridge.py:1610
  Evidence: Tab nur, wenn `tab` ein nichtleerer String ist und alle Tab-Mitglieder in `ours`; sonst Schleife `for pid in plans + [me]` (1613) - `plans` enthaelt nur Panes mit `owner == me` und ohne Agent. Probe: fremdes Pane anderer Tab -> `tab close t1`; fremdes Plan-Pane (owner anderer) im selben Tab -> nur `pane close w9:p1`; Agent-Pane mit owner=me -> nicht geschlossen; Pane ohne pane_id -> kein Tab/Workspace-Close, nur eigene Pane. Test test_self_cleanup_tab_then_pane_never_foreign gruen.
  Status: CONFIRMED

Confirmation:
  AC: AC-8
  Code reference: core/hooks/herdr_bridge.py:1656
  Evidence: Kurzschluss-Reihenfolge `_hc_settled` -> `_hc_handed_over` -> `_hcs_confirmed`, erst dann `_hcs_close`. Probe: Bildschirm `⏳ … ❗` -> nichts, Log „letzte Marke '❗'“; `✅` ohne Vermerk -> nichts; `✅` mit Vermerk `handoff.pane` = andere Pane -> nichts; `✅` mit `handoff.pane = w9:p1` -> workspace close. Test test_self_cleanup_preconditions gruen (inkl. Frist).
  Status: CONFIRMED

Confirmation:
  AC: AC-9
  Code reference: core/hooks/herdr_bridge.py:1569
  Evidence: `_hcs_confirmed` verlangt `--machine <m> pane get <neu>` mit Exit 0, sonst Log „Nachfolgerin r:1 auf iMac nicht bestaetigt, nichts geschlossen“. Probe `unconfirmed` (Exit 1): kein close. Test test_unconfirmed_successor_closes_nothing gruen (Exit, Zeitlimit, Fehler).
  Status: CONFIRMED

Confirmation:
  AC: AC-10
  Code reference: core/hooks/herdr_bridge.py:1548
  Evidence: `_hcs_parse` verlangt gerade Argumentzahl, keine doppelten/unbekannten Schalter, `fullmatch` gegen MODEL_NAME_RE bzw. HCS_PANE_RE (erstes Zeichen alnum, also nie `-`-Option, kein `\n`); successor == me -> Abbruch (1648). Probe: `--successor -x`, `--machine 'iMac;rm'`, `--machine $'iMac\n'`, doppeltes `--machine`, successor = eigene Pane -> kein einziger herdr-Aufruf (Log-Datei des Stubs fehlt), Log `ABBRUCH`, stdout/stderr leer, rc 0. Test test_invalid_args_do_nothing_exit_zero gruen.
  Status: CONFIRMED

Confirmation:
  AC: AC-11
  Code reference: core/hooks/herdr_bridge.py:1637
  Evidence: `try/except BaseException/finally lock.unlink()`; Sperre `_hc_lock(me)` vor jedem herdr-Aufruf. Probe `--grace inf` -> OverflowError gefangen, rc 0, kein close, Sperre entfernt (lock=0 in allen Probes). `__main__`-Zweig (1807/1809) faengt zusaetzlich. Test test_runner_always_exit_zero_and_lock gruen (Absturz, Haengen, fremde lebende Sperre).
  Status: CONFIRMED

Confirmation:
  AC: AC-12
  Code reference: core/hooks/workflow.py:6878
  Evidence: `~/`-Sonderfall nur fuer `i == 1` (Hook-Pfad), alles andere `shlex.quote`. Test test_queue_add_only_hook_path_tilde_unquoted gruen.
  Status: CONFIRMED

Confirmation:
  AC: AC-13
  Code reference: core/hooks/herdr_bridge.py:1807
  Evidence: CLI-Zweig `handoff-cleanup-self` in `__main__`. plugin.json `"version": "4.44.0"`, CLAUDE.md `**Version**: 4.44.0`, CHANGELOG `## [4.44.0] - 2026-12-06`, docs/architektur.md nennt `handoff-cleanup-self`; `git diff --name-only` zeigt weder hooks/hooks.json noch config.yaml. Test test_version_4_44_0_and_docs gruen.
  Status: CONFIRMED

Confirmation:
  AC: AC-14
  Code reference: core/hooks/workflow.py:7135
  Evidence: `_handoff_try_remote(..., info=None)` Default haelt alte Aufrufer kompatibel. tests/test_handoff_ort_585.py (inkl. test_queue_add_tilde_unquoted_rest_quoted mit F001-Erwartung), test_handoff_workspace_743.py, test_handoff_tab_694.py, test_handoff_ort_770.py: alle gruen im Zieltestlauf (72 passed).
  Status: CONFIRMED

### Runde 2
**Adversary:** Nachbohren statt Konvergenz: (a) Kann `remote` im lokalen Rueckfall gefuellt sein und so einen Runner mit lokaler Pane als „Nachfolgerin“ starten? (b) Schliesst Weg (a) den Arbeitsbereich, obwohl herdr Panes eines anderen Arbeitsbereichs mitliefert? (c) Leerer `HERDR_WORKSPACE_ID`? (d) Eigene Pane nicht in der Liste? (e) Expected Behavior Input/Output/Side effects insgesamt.

**Implementierer (Beleg):**

- (a) Nein: `start_session_remote` schreibt `info` nur in Zeile 975 (Erfolgszweig); der lokale `start_session` bekommt in `cmd_handoff` kein `info` (workflow.py:7326-7339). Kontrolliert durch AC-3-Test (lokaler Rueckfall: `_runner_starts == []`).
- (b) Probe `wrongws_listed`: Stub liefert zusaetzlich Pane mit `workspace_id` w8; `_pp_list` filtert es, laut herdr enthaelt w9 nur die eigene Pane -> `workspace close w9` korrekt (keine fremde Pane in w9).
- (c) Probe `empty_ws`: `_pp_list` liefert None -> Log „pane list fehlgeschlagen, nichts geschlossen“.
- (d) Probe `me_absent`: Log „w9:p1 nicht im Arbeitsbereich, nichts geschlossen“.
- (e) Input: Runner liest nur `HERDR_ENV/HERDR_PANE_ID/HERDR_WORKSPACE_ID/HERDR_BIN_PATH` (`_pane`, `_binary`, `_hcs_close`), Rechnername aus `_handoff_ort_cfg()["maschine"]` (workflow.py:7159). Output: `STARTED=` unveraendert, `CLEANUP=self|no` nur im Fernweg. Side effects: abgeloester Runner, Schliessen nur eigener Arbeitsbereich/Tab/Pane, Auftragsdatei nur mit Vermerk, Log-Zeilen in `.claude/herdr_plan_pane.log` (in jeder Probe vorhanden).

Confirmation:
  AC: Expected Behavior (Input/Output/Side effects)
  Code reference: core/hooks/herdr_bridge.py:1587
  Evidence: `_hcs_close` arbeitet nur auf `HERDR_WORKSPACE_ID` und der eigenen Pane; alle Schliess-Schritte laufen ueber `_hcs_call` mit Log-Zeile vor und nach dem Aufruf; argv als Liste ohne Shell.
  Status: CONFIRMED

Beobachtungen ohne Finding (keine Spec-Verletzung):
- Log-Zeilen aus den wiederverwendeten Bausteinen `_hc_settled`/`_hc_handed_over` tragen das Praefix `handoff-cleanup:` statt `handoff-cleanup-self:` - nur kosmetisch, AC-8 verlangt lediglich eine Log-Zeile.
- Echtlauf ueber zwei Rechner nur gegen Stub belegt (in der Spec als Known Limitation genannt). Ob ein aus einem Bash-Werkzeugaufruf abgeloester Prozess in jeder Claude-Code-Umgebung ueberlebt, ist dasselbe Muster wie bestehende Starts (workflow.py setzt `start_new_session` bereits an anderen Stellen ein) und nicht Teil dieser Aenderung.
- `_hcs_drop_own_auftrag` prueft nur die Gueltigkeit des Vermerks, nicht `handoff.pane == me`; im Weg (a) enthielt der Arbeitsbereich nur die eigene Pane, die Datei `herdr-<own>.json` gehoert damit dieser Sitzung - spec-konform (Punkt 6).

Shell-Injection: kein Pfad nutzt `shell=True`; `machine`/`successor` gehen als einzelne argv-Elemente an Popen bzw. herdr und sind vorher per `re.fullmatch` auf `[A-Za-z0-9][A-Za-z0-9:._-]{0,63}` bzw. MODEL_NAME_RE begrenzt (herdr_bridge.py:1528, 1548).

Regressionslauf (Runde 2): `python3 -m pytest -q -p no:cacheprovider tests/` -> 1 failed, 4678 passed, 1 skipped in 940.15s (Ausgabe: docs/artifacts/feat-766-vorgaengerin-rechner/test-run-adversary-full.txt). Einziger Fehler: tests/test_arbeitszeit_628.py::test_fail_open_und_rueckfall mit `/usr/bin/python3: No module named pytest` (HOME umgebogen, pytest nur in ~/.local, Issue #689). Gegenprobe auf dem unveraenderten Basisstand 46d6f4a (git archive in tmp): derselbe Test schlaegt dort ebenso fehl -> vorbestehend, umgebungsbedingt, nicht durch diese Aenderung.

## Herkunft der Vorbedingungen

kein Sprachprofil konfiguriert (`precondition_origins.default_lang`)

## Verdict

Findings: keine (0 CRITICAL, 0 HIGH, 0 MEDIUM, 0 LOW). Checkliste: 17/17 Punkte belegt (Expected Behavior Input/Output/Side effects, AC-1 bis AC-14).

═══════════════════════════════════════
VERDICT: VERIFIED
═══════════════════════════════════════
The implementation withstood adversary testing.
Tests: Zieltests 72 passed, 0 failed, 0 uebersprungen; Gesamtlauf 4678 passed, 1 failed (vorbestehend #689, auch auf Basis 46d6f4a rot), 1 uebersprungen
Edge cases: fremde Panes, fremde Plan-Panes, Agent-Pane mit owner-Token, fehlende pane_id, leerer Arbeitsbereich, eigene Pane fehlt, ❗/✅ ohne Vermerk, unbestaetigte Nachfolgerin, Injektion ueber machine/successor, werfendes Popen - nichts gebrochen
Regressions: keine (lokaler Weg, --same, inline ohne CLEANUP=)
Checklist: 17/17 points proven

## Geprüfte Dateien

- sha256:05837e966b4bbb5c684887c45f2657daaf48b6cc271fb1f47d937b365cd57390  core/hooks/herdr_bridge.py
- sha256:477d048a03f6692a64afa527f668d671ac0f611b35a2acb138b9ab6c1fb4fcf1  core/hooks/workflow.py

## Prüfbasis

- base: 46d6f4a8deccbea0b057790d154066417060ff19
- blob:35d2c17c7b217e8dc466e810b83abe0ce1aa4718  core/hooks/herdr_bridge.py
- blob:894ac607583e9501f270ee0ba1c7cd8ddc46c1ef  core/hooks/workflow.py
- fp:081a9e60f76480d54672734c3d55a7399c830ddb7c2efd335728c1318c49aff8  core/hooks/herdr_bridge.py
- fp:e18af39c1ab0a5ab76ae611803b9e3df92c8098282642419e10adffdf2fc8d2b  core/hooks/workflow.py

## Geprüfte Dateien

- sha256:05837e966b4bbb5c684887c45f2657daaf48b6cc271fb1f47d937b365cd57390  core/hooks/herdr_bridge.py
- sha256:477d048a03f6692a64afa527f668d671ac0f611b35a2acb138b9ab6c1fb4fcf1  core/hooks/workflow.py

## Prüfbasis

- base: 46d6f4a8deccbea0b057790d154066417060ff19
- blob:35d2c17c7b217e8dc466e810b83abe0ce1aa4718  core/hooks/herdr_bridge.py
- blob:894ac607583e9501f270ee0ba1c7cd8ddc46c1ef  core/hooks/workflow.py
- fp:081a9e60f76480d54672734c3d55a7399c830ddb7c2efd335728c1318c49aff8  core/hooks/herdr_bridge.py
- fp:e18af39c1ab0a5ab76ae611803b9e3df92c8098282642419e10adffdf2fc8d2b  core/hooks/workflow.py
