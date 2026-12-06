---
entity_id: feat-766-vorgaengerin-rechner
type: feature
created: 2026-12-06
updated: 2026-12-06
status: draft
version: "1.0"
workflow: feat-766-vorgaengerin-rechner
tags: [auftrag, workflow, herdr, handoff, rechner, imac, aufraeumen, epic-734]
---

# Übergabe über Rechner: Vorgängerin auf dem Quell-Rechner schließt sich selbst (Issue #766)

## Approval

- [ ] Approved

## Purpose

Startet `workflow.py handoff --start` die Folgesitzung per `herdr --machine <m>` auf einem anderen Rechner (#585), bleibt die Vorgängerin auf dem Quell-Rechner bisher offen (endet mit ⏳), weil der Startauftrag der Nachfolgerin bewusst keinen Schließsatz enthält: Pane-Kennungen gelten nur auf dem eigenen Rechner. PO-Vorgabe 2026-12-02: Die Vorgängerin wird immer geschlossen. Neu startet die Vorgängerin nach erfolgreichem Fernstart einen abgelösten Aufräum-Runner auf ihrem eigenen Rechner, der wie `handoff-cleanup` (#694/#706/#716/#743/#756) wartet, bis sie sauber übergeben hat, die Nachfolgerin auf dem Zielrechner bestätigt und dann den eigenen Arbeitsbereich (sonst Tab, sonst Pane) schließt. Nebenbei wird F001 aus #585 behoben: Im Startauftrag bleibt nur der Hook-Pfad bei `~/` unquotiert, nicht jedes Argument.

## Source

- **File:** `core/hooks/herdr_bridge.py`, `core/hooks/workflow.py`
- **Identifier:** `herdr_bridge.start_session_remote`, `herdr_bridge.start_self_cleanup` (neu), `herdr_bridge.run_handoff_self_cleanup` (neu), CLI-Zweig `handoff-cleanup-self` (neu), `workflow._handoff_try_remote`, `workflow.cmd_handoff`, `workflow._handoff_queue_add`

## Dependencies

| Entity | Type | Purpose |
|--------|------|---------|
| `herdr_bridge.start_session_remote`, `_ssr_workspace` (#585) | function | Fernstart per `--machine`; kennt die neue Pane-Kennung schon, gibt sie künftig über `info` zurück |
| `herdr_bridge._ss_verified` / `start_session(..., info=)` (#719-1) | function | Vorbild für die `info["pane"]`-Rückgabe |
| `herdr_bridge.start_predecessor_cleanup` (#694) | function | Vorbild für den abgelösten Runner-Start (`start_new_session=True`, stumm, wirft nie) |
| `herdr_bridge._hc_lock`, `_hc_take_lock`, `_hc_settled`, `_hc_handed_over`, `_hc_marker_for`, `_hc_pane_info`, `_hc_close_workspace`, `_hc_drop_auftrag` (#694/#706/#716/#743/#756) | function | Bausteine des Aufräumens, alle lokal auf dem Quell-Rechner; `_hc_drop_auftrag` bekommt eine Variante für die eigene Auftragsdatei |
| `herdr_bridge._pp_call`, `_pp_quick`, `_pp_list`, `_pp_tokens`, `_pp_log`, `_pane`, `_binary`, `MODEL_NAME_RE` | function | fail-open-Aufrufe mit Zeitlimit, Pane-Liste, Plan-Pane-Token `owner=`, Log `.claude/herdr_plan_pane.log`, Rechnername-Prüfung |
| `workflow._handoff_try_remote`, `cmd_handoff`, `_handoff_mark(mode="herdr")` (#585, #716) | function | Fernweg; der Vermerk `handoff.pane` belegt die Vorgängerin für die ✅-Regel |
| `workflow._handoff_queue_add` (#667, #585) | function | `queue add`-Zeile im Startauftrag (F001) |
| `hook_utils.auftrag_owner_key`, `auftrag_path`, `_normalize_handoff` | function | eigene Auftragsdatei `herdr-<HERDR_WORKSPACE_ID>.json` und Prüfung des Übergabe-Vermerks |
| herdr-CLI `--machine <m> pane get`, `pane list --workspace`, `pane read`, `agent wait`, `workspace close`, `tab close`, `pane close` | tool | alle seit #585/#694/#743 im Einsatz, keine neue CLI-Fähigkeit |
| Env `HERDR_PANE_ID`, `HERDR_WORKSPACE_ID`, `HERDR_BIN_PATH` | env | eigene Pane, eigener Arbeitsbereich, Binary |
| tests/test_handoff_ort_585.py, tests/test_handoff_workspace_743.py, tests/test_handoff_tab_694.py | test | Stub-herdr-Muster; F001-Erwartung in `test_queue_add_tilde_unquoted_rest_quoted` ändert sich |
| Issue #766, #585 (AC-5, F001), Epic #734; #755 (nicht Teil) | issue | Auftrag und Abgrenzung |

## Scope

### Affected Files

| File | Change Type | Description |
|------|-------------|-------------|
| core/hooks/herdr_bridge.py | MODIFY | `start_session_remote(..., info=None)` füllt `info["pane"]`/`info["workspace"]`; neue `start_self_cleanup(machine, successor)`; neuer Runner `run_handoff_self_cleanup(argv)` mit Parser; Schließ-Logik für den eigenen Arbeitsbereich; CLI-Zweig `handoff-cleanup-self` in der Erlaubt-Liste von `main`; Doku-Kopf |
| core/hooks/workflow.py | MODIFY | `_handoff_try_remote(root, nxt, auftrag, info=None)` reicht `info` durch; `cmd_handoff` startet nach Fernstart-Erfolg den Runner und gibt `CLEANUP=self|no` aus; `_handoff_queue_add` quotiert alle Argumente außer dem Hook-Pfad |
| tests/test_handoff_self_766.py | CREATE | Tests zu AC-1 bis AC-13 mit Stub-herdr (Muster `test_handoff_ort_585.py`, `test_handoff_workspace_743.py`) |
| tests/test_handoff_ort_585.py | MODIFY | F001-Erwartung: `--note ~/x` wird quotiert, Hook-Pfad bleibt `~/'…'` |
| docs/architektur.md | MODIFY | Abschnitt Übergabe/Aufräumen: Fernweg mit Selbst-Aufräumen |
| CHANGELOG.md, .claude-plugin/plugin.json, CLAUDE.md (Versionszeile) | MODIFY | Version 4.43.1 → 4.44.0 |

Nicht geändert: `hooks/hooks.json`, `config.yaml` und jede Gate-Config, der lokale Weg (`start_session`, `start_predecessor_cleanup`, `run_handoff_cleanup`), `handoff --same`, `handoff_prompt` (kein Schließsatz im Fern-Startauftrag), Befehlstexte (kein neuer Schritt für die Sitzung).

### Estimated Changes

- Files: 2 Hooks, 1 neue und 1 geänderte Testdatei, 1 Doku, 3 Versionsdateien
- LoC: ca. +330/-10 (Code ca. 110, Tests ca. 220)
- Risk Level: MEDIUM (schließt Sitzungen; nur die eigene, abgesichert durch die bestehenden Vorbedingungen)

### Out of Scope

- #755 (veralteter Workflow-Stand auf dem Quell-Rechner, `reconcile`): eigenes Issue, betrifft nicht das Schließen
- Lösungsweg 1 (Nachfolgerin schließt per `herdr --machine <quelle>`): verworfen, siehe ADR
- Änderungen an den Vorbedingungen des Aufräumens (idle/done, Marke ⏳ bzw. ✅ mit Vermerk)

## Implementation Details

1. **Pane-Kennung aus dem Fernstart.** `start_session_remote(prompt, cwd, label, machine, model=None, info=None)`: Nur bei Erfolg (nach bestandener `pane get`-Nachprüfung) und wenn `info` ein `dict` ist, wird `info["pane"] = new` und `info["workspace"] = ws` gesetzt; bei Misserfolg bleibt `info` unverändert. Rückgabe `(ok, Grund)` wie bisher.
2. **Durchreichen.** `_handoff_try_remote(root, nxt, auftrag, info=None)` gibt `info` an `start_session_remote` weiter; sonst unverändert (nie auf macOS, wirft nie).
3. **Runner-Start in `cmd_handoff`.** Nur im Weg `herdr` und nur wenn `_handoff_try_remote` `ok=True` liefert: nach dem Vermerk `_handoff_mark(root, nxt, "herdr")` ruft `cmd_handoff` `herdr_bridge.start_self_cleanup(machine, info.get("pane"))` auf. Ausgabe direkt nach `STARTED=yes` (vor `FOOTER=`): `CLEANUP=self`, wenn der Runner gestartet wurde, sonst `CLEANUP=no`. Im lokalen Weg, bei `STARTED=no|already` und bei `--same` erscheint keine `CLEANUP=`-Zeile; die übrige Ausgabe (inklusive `FOOTER=` mit ⏳) bleibt unverändert. Der Rechnername kommt aus derselben Einstellung wie der Fernstart (`_handoff_ort_cfg()["maschine"]`).
4. **`start_self_cleanup(machine, successor) -> bool`.** Prüft `machine` gegen `MODEL_NAME_RE`, `successor` gegen ein Pane-Kennungs-Muster (`[A-Za-z0-9][A-Za-z0-9:._-]{0,63}`) und ob `_pane()` und `_binary()` vorhanden sind; sonst `False` ohne Prozessstart. Dann `subprocess.Popen([sys.executable, <herdr_bridge.py>, "handoff-cleanup-self", "--machine", machine, "--successor", successor], stdin/stdout/stderr=DEVNULL, start_new_session=True, close_fds=True, cwd=<_base_dir()>)`, Rückgabe `True`. Wirft nie (`BaseException` → `False`), schreibt nichts auf stdout/stderr.
5. **Runner `run_handoff_self_cleanup(argv) -> int`** (CLI `handoff-cleanup-self --machine <m> --successor <neu> [--timeout-ms N] [--grace S]`): Parser ohne argparse (keine Ausgabe); ungültige Argumente, ungültiger Rechnername oder ungültige Pane-Kennung → Log-Zeile `handoff-cleanup-self: ABBRUCH: …`, nichts tun. `me = _pane()`; fehlt herdr oder ist `successor == me` → Abbruch. Sperre `_hc_lock(me)` (dieselbe wie `handoff-cleanup` für diese Pane). Reihenfolge: `_hc_settled(binary, me, …)` → `_hc_handed_over(binary, me)` → Nachfolgerin bestätigen: `herdr --machine <m> pane get <successor>` mit Exit 0; sonst Log `Nachfolgerin <neu> auf <m> nicht bestätigt, nichts geschlossen` und Ende. Erst dann schließen (Punkt 6). Immer Exit 0, Ausnahmen werden gefangen und geloggt, Sperre im `finally` entfernt.
6. **Schließen der eigenen Sitzung.** `own = HERDR_WORKSPACE_ID`; `pane list --workspace <own>`; schlägt sie fehl oder fehlt die eigene Pane darin → nichts schließen, Log. Plan-Panes = Panes mit Token `owner=<me>` und ohne Agent. (a) Enthält der Arbeitsbereich ausschließlich die eigene Pane und ihre Plan-Panes → `workspace close <own>`; nur bei Erfolg wird die eigene Auftragsdatei `herdr-<own>.json` entfernt, und nur wenn sie einen gültigen Vermerk `handoff` trägt (Variante von `_hc_drop_auftrag` mit erlaubter eigener Datei). (b) Sonst: enthält der Tab der eigenen Pane nur sie und ihre Plan-Panes → `tab close <tab>`. (c) Sonst: Plan-Panes einzeln, zuletzt die eigene Pane per `pane close`. Jeder Schritt mit Log-Zeile vor dem Schließen (der Runner überlebt das Schließen der Pane dank `start_new_session`, kann danach aber nichts mehr garantieren). Fremde Panes (andere Sitzung, Shell, Plan-Panes anderer Besitzer) werden nie geschlossen.
7. **CLI.** `main` nimmt `handoff-cleanup-self` in die Liste der erlaubten Runner-Befehle auf; jeder andere Aufruf bleibt wie bisher.
8. **F001.** `_handoff_queue_add`: nur das Hook-Pfad-Argument (`cmd[1]`, `<hooks>/workflow.py`) bleibt bei Präfix `~/` als `~/'…'`; alle übrigen Teile (`--note`, `--spur`, Zahlen) werden immer per `shlex.quote` quotiert, auch wenn sie mit `~/` beginnen.
9. **Texte und Version.** Doku-Kopf von `herdr_bridge.py` und `docs/architektur.md` beschreiben den Fernweg mit Selbst-Aufräumen; Version 4.44.0 in `.claude-plugin/plugin.json`, CLAUDE.md-Versionszeile und `CHANGELOG.md`.
10. **Kein Breaking Change.** Parameter-Defaults `info=None`; lokaler Weg, `--same`, Cloud, macOS-Quelle und Weg `inline` unverändert.

## Expected Behavior

- **Input:** herdr-Umgebung auf dem Quell-Rechner (`HERDR_PANE_ID`, `HERDR_WORKSPACE_ID`, `HERDR_BIN_PATH`), Rechner-Einstellung für den Fernstart (#585), Auftrag mit nächstem Issue
- **Output:** `handoff --start` meldet wie bisher `STARTED=yes|no|already`; im Fernweg zusätzlich `CLEANUP=self|no`
- **Side effects:** abgelöster Runner `herdr_bridge.py handoff-cleanup-self` auf dem Quell-Rechner; nach sauberer Übergabe und bestätigter Nachfolgerin wird der eigene Arbeitsbereich (sonst Tab, sonst Pane) geschlossen und gegebenenfalls die eigene Auftragsdatei entfernt; Log-Zeilen in `.claude/herdr_plan_pane.log`

## Known Limitations

- Endet die Vorgängerin nicht mit ⏳ (oder ✅ mit Vermerk), etwa mit ❗, bleibt sie offen, wie beim lokalen Weg.
- Ist der Zielrechner zum Zeitpunkt der Bestätigung nicht erreichbar, bleibt die Vorgängerin offen (im Zweifel nichts schließen).
- Läuft im Arbeitsbereich der Vorgängerin noch eine andere Sitzung oder Shell, bleibt der Arbeitsbereich stehen; geschlossen werden dann nur Tab oder Pane der Vorgängerin.
- Der Echtlauf über zwei Rechner ist nur gegen das Stub-herdr belegt; die verwendeten CLI-Aufrufe sind seit #585/#743 live erprobt.

## Definition of Done

Fertig ist diese Änderung, wenn:

- [ ] Jede Acceptance Criterion unten ist durch einen automatischen Test belegt
- [ ] Nach einer Übergabe Server → iMac ist auf dem Server kein Tab und kein Arbeitsbereich der Vorgängerin mehr offen (Test mit Stub-herdr)
- [ ] Eine nicht sauber übergebene Vorgängerin oder eine nicht bestätigte Nachfolgerin führt dazu, dass nichts geschlossen wird
- [ ] Der lokale Übergabeweg und `handoff --same` verhalten sich unverändert
- [ ] Keine bestehende Funktion ist dabei kaputtgegangen (Regressionslauf `pytest tests/` grün), Version 4.44.0 veröffentlicht

## Acceptance Criteria

- **AC-1:** Given ein Stub-herdr, bei dem `--machine iMac workspace create`, `pane run` und `pane get <neu>` gelingen / When `start_session_remote(..., info=d)` mit einem leeren dict `d` läuft / Then liefert es `(True, …)` und `d["pane"]` ist die neue Pane-Kennung, `d["workspace"]` der neue Arbeitsbereich; scheitert `pane run` oder `pane get`, liefert es `(False, …)` und `d` bleibt leer; ohne `info` ist das Verhalten unverändert
  - Test: tests/test_handoff_self_766.py::test_remote_start_fills_info_only_on_success

- **AC-2:** Given Weg `herdr`, Rechner-Einstellung gesetzt und ein Stub-herdr mit erfolgreichem Fernstart / When `workflow.py handoff --start` läuft / Then wird genau ein Runner `herdr_bridge.py handoff-cleanup-self --machine <m> --successor <neue Pane>` abgelöst gestartet (`start_new_session=True`), die Ausgabe enthält `STARTED=yes`, danach `CLEANUP=self` und unverändert `FOOTER=` mit ⏳
  - Test: tests/test_handoff_self_766.py::test_handoff_remote_success_starts_self_cleanup

- **AC-3:** Given der Fernstart scheitert und der lokale Start gelingt, oder der Weg ist nicht `herdr`, oder `handoff --same --start` läuft / When `handoff` läuft / Then wird kein `handoff-cleanup-self`-Runner gestartet und die Ausgabe enthält keine `CLEANUP=`-Zeile; die übrige Ausgabe gleicht der von 4.43.1
  - Test: tests/test_handoff_self_766.py::test_no_self_cleanup_on_local_or_same

- **AC-4:** Given `start_self_cleanup` mit ungültigem Rechnernamen, ungültiger Pane-Kennung, ohne herdr oder mit einem `Popen`, das eine Ausnahme wirft / When es aufgerufen wird / Then gibt es `False` zurück, startet keinen Prozess, schreibt nichts auf stdout/stderr und wirft nicht; `cmd_handoff` gibt dann `CLEANUP=no` aus und bleibt bei `STARTED=yes`
  - Test: tests/test_handoff_self_766.py::test_start_self_cleanup_never_raises_cleanup_no

- **AC-5:** Given Runner mit eigener Pane idle, letzter Marke ⏳, Nachfolgerin per `--machine iMac pane get <neu>` mit Exit 0 und eigenem Arbeitsbereich, der nur die eigene Pane und ihre Plan-Panes (`owner=<eigene Pane>`) enthält / When `handoff-cleanup-self` läuft / Then ruft er genau einmal `workspace close <eigener Arbeitsbereich>` auf, keine einzelnen `pane close`, und endet mit Exit 0
  - Test: tests/test_handoff_self_766.py::test_self_cleanup_closes_own_workspace

- **AC-6:** Given dieselbe Lage wie AC-5 und eine eigene Auftragsdatei `herdr-<eigener Arbeitsbereich>.json` / When `workspace close` gelingt / Then wird die Datei nur entfernt, wenn sie einen gültigen Vermerk `handoff` trägt; ohne Vermerk oder bei gescheitertem `workspace close` bleibt sie unangetastet
  - Test: tests/test_handoff_self_766.py::test_own_auftrag_removed_only_with_marker_after_close

- **AC-7:** Given der eigene Arbeitsbereich enthält zusätzlich ein fremdes Pane, der Tab der eigenen Pane aber nur sie und ihre Plan-Panes / When der Runner schließt / Then ruft er `tab close <eigener Tab>` auf und kein `workspace close`; liegt auch im Tab ein fremdes Pane, werden nur die eigenen Plan-Panes und zuletzt die eigene Pane per `pane close` geschlossen; das fremde Pane wird in keinem Fall geschlossen
  - Test: tests/test_handoff_self_766.py::test_self_cleanup_tab_then_pane_never_foreign

- **AC-8:** Given die eigene Pane bleibt bis zur Frist (`--timeout-ms`, im Test verkürzt) nicht idle/done, oder ihre letzte Marke ist nicht ⏳ (z. B. ❗), oder ✅ ohne Übergabe-Vermerk / When der Runner läuft / Then wird nichts geschlossen, es steht eine Log-Zeile im Log, Exit 0; bei ✅ mit Vermerk `handoff.pane = <eigene Pane>` wird geschlossen
  - Test: tests/test_handoff_self_766.py::test_self_cleanup_preconditions

- **AC-9:** Given Vorbedingungen erfüllt, aber `--machine iMac pane get <neu>` liefert Exit ungleich 0, Zeitlimit oder Fehler / When der Runner läuft / Then wird nichts geschlossen und die Log-Zeile nennt die nicht bestätigte Nachfolgerin
  - Test: tests/test_handoff_self_766.py::test_unconfirmed_successor_closes_nothing

- **AC-10:** Given ungültige Argumente (fehlendes `--machine`/`--successor`, Rechnername oder Pane-Kennung mit Leerzeichen, Shell-Zeichen oder über 64 Zeichen, `--successor` gleich der eigenen Pane) oder kein herdr / When `herdr_bridge.py handoff-cleanup-self …` läuft / Then gibt es keinen einzigen herdr-Aufruf, eine Log-Zeile `ABBRUCH`, keine Ausgabe auf stdout/stderr und Exit 0
  - Test: tests/test_handoff_self_766.py::test_invalid_args_do_nothing_exit_zero

- **AC-11:** Given ein Stub-herdr, das bei jedem Aufruf abstürzt oder hängt, und eine schon gehaltene Sperre `herdr_handoff_cleanup_<eigene Pane>.lock` eines lebenden Prozesses / When der Runner läuft / Then endet er immer mit Exit 0, schließt nichts, und im Sperrfall macht er keinen herdr-Aufruf; eine eigene Sperre ist nach dem Lauf entfernt
  - Test: tests/test_handoff_self_766.py::test_runner_always_exit_zero_and_lock

- **AC-12:** Given `_handoff_queue_add` mit Hook-Pfad `~/.claude/plugins/x y/core/hooks` und Notiz `~/geheim x` bzw. Spur `~/s` / When die Zeile gebaut wird / Then beginnt sie mit `python3 ~/'.claude/plugins/x y/core/hooks/workflow.py' ` und Notiz sowie Spur erscheinen vollständig quotiert (`'~/geheim x'`, `'~/s'`), kein weiteres unquotiertes `~/`
  - Test: tests/test_handoff_self_766.py::test_queue_add_only_hook_path_tilde_unquoted

- **AC-13:** Given die Versionsdateien und die Doku / When gelesen / Then stehen `.claude-plugin/plugin.json`, die CLAUDE.md-Versionszeile und ein CHANGELOG-Eintrag auf 4.44.0, `docs/architektur.md` nennt `handoff-cleanup-self`, und keine Gate-Config ist geändert
  - Test: tests/test_handoff_self_766.py::test_version_4_44_0_and_docs

- **AC-14:** Given die Bestandstests zu #585, #694, #743 / When sie nach der Änderung laufen / Then bleiben sie grün; `test_queue_add_tilde_unquoted_rest_quoted` erwartet die F001-Quotierung
  - Test: tests/test_handoff_ort_585.py::test_queue_add_tilde_unquoted_rest_quoted

## Test Plan

Automatische Tests, jeweils an eine AC gebunden, ohne Netzwerk, mit tmp-Projekt (cwd=tmp_path), Subprozess-Aufruf von `workflow.py` bzw. `herdr_bridge.py` und einem Stub-herdr-Binary (Muster `tests/test_handoff_ort_585.py`, `tests/test_handoff_workspace_743.py`), das Aufrufe inklusive `--machine` protokolliert und je Testfall Antworten steuert (JSON, Exit-Code, Hängen, `pane read`-Text, `pane get`, `pane list`, `agent wait`). Der Runner-Start wird über ein protokollierendes Popen bzw. den Prozess-Mitschnitt des Stubs geprüft.

- GIVEN Fernstart gelingt bzw. scheitert WHEN `start_session_remote(info=d)` THEN `d` gefüllt bzw. leer (AC-1)
- GIVEN Fernstart erfolgreich WHEN `handoff --start` THEN Runner abgelöst gestartet, `CLEANUP=self`, FOOTER ⏳ (AC-2)
- GIVEN lokaler Weg, anderer Weg oder `--same` WHEN `handoff` THEN kein Runner, keine `CLEANUP=`-Zeile (AC-3)
- GIVEN ungültige Eingaben oder werfendes Popen WHEN `start_self_cleanup` THEN `False`, still, `CLEANUP=no` (AC-4)
- GIVEN saubere Übergabe, bestätigte Nachfolgerin, Arbeitsbereich nur eigen WHEN Runner THEN ein `workspace close` (AC-5)
- GIVEN Auftragsdatei mit bzw. ohne Vermerk WHEN `workspace close` gelingt bzw. scheitert THEN Entfernen nur mit Vermerk nach Erfolg (AC-6)
- GIVEN fremdes Pane im Arbeitsbereich bzw. im Tab WHEN Runner THEN Tab bzw. Panes einzeln, Fremdes bleibt (AC-7)
- GIVEN nicht idle, ❗, ✅ ohne bzw. mit Vermerk WHEN Runner THEN nichts bzw. geschlossen (AC-8)
- GIVEN `--machine iMac pane get` scheitert WHEN Runner THEN nichts geschlossen (AC-9)
- GIVEN ungültige Argumente oder kein herdr WHEN Runner THEN kein herdr-Aufruf, Exit 0 (AC-10)
- GIVEN abstürzendes Stub bzw. gehaltene Sperre WHEN Runner THEN Exit 0, nichts geschlossen, Sperre aufgeräumt (AC-11)
- GIVEN Notiz und Spur mit `~/` WHEN `queue add`-Zeile THEN nur Hook-Pfad unquotiert (AC-12)
- GIVEN Versions- und Doku-Dateien WHEN gelesen THEN 4.44.0 und `handoff-cleanup-self` (AC-13)
- GIVEN Bestandstests WHEN `pytest tests/test_handoff_ort_585.py tests/test_handoff_workspace_743.py tests/test_handoff_tab_694.py` THEN grün (AC-14)

Läufe:

- `pytest tests/test_handoff_self_766.py tests/test_handoff_ort_585.py tests/test_handoff_ort_770.py tests/test_handoff_workspace_743.py tests/test_handoff_tab_694.py` (RED zuerst, dann GREEN)
- Regressionslauf: `pytest tests/`
- `python3 -m py_compile core/hooks/herdr_bridge.py core/hooks/workflow.py`

## Architektur-Entscheidung (ADR)

- **ADR-Nr.:** keine
- **Rationale:** Die Änderung setzt die bestehenden Aufräum-Bausteine (#694/#706/#716/#743/#756) und den Fernstart (#585) neu zusammen, ohne neuen Hook, ohne Gate-Config und ohne neue herdr-Fähigkeit. Entscheidung Lösungsweg 2 (Vorgängerin räumt sich selbst auf): alle Prüfungen bleiben auf dem Rechner, auf dem die Pane liegt, über die Rechnergrenze geht nur ein lesendes `pane get` der Nachfolgerin, das seit #585 erprobt ist; geschlossen wird ausschließlich die eigene Sitzung. Reversibel: Default `info=None`, ohne erfolgreichen Fernstart startet kein Runner.
- **Alternative, Lösungsweg 1 (Nachfolgerin schließt per `herdr --machine <quelle> pane close`):** verworfen; setzt voraus, dass das herdr des Zielrechners den Quell-Rechner als Maschine kennt (nicht belegt), und überträgt eine rechnerlokale Pane-Kennung über die Rechnergrenze (Risiko, eine fremde Pane zu schließen); Bildschirm- und Wartezustand müssten aus der Ferne geprüft werden.

## Changelog

- 2026-12-06: Initial spec created
