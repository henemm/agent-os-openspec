---
entity_id: feat-746-plugin-aktuell
type: feature
created: 2026-12-05
updated: 2026-12-05
status: draft
version: "1.0"
workflow: feat-746-plugin-aktuell
tags: [plugin, herdr, aktualisierung, reload, ssh]
---

# Plugin-Aktualisierung aller Sitzungen (Issue #746)

## Approval

- [ ] Approved

## Purpose

Nach jeder neuen Plugin-Version sollen alle laufenden Claude-Sitzungen auf dem Server und auf den in herdr eingetragenen Rechnern (iMac) ohne Zutun den neuen Stand nutzen. Dafür aktualisiert ein neues eigenständiges Modul jede Installation des Plugins, räumt Altlasten in der Installationsliste auf und schickt in jede ruhende herdr-Sitzung mit leerer Eingabezeile genau einmal den Befehl `/reload-plugins --force`. Das ist eine vom PO vorgegebene, eng begrenzte Ausnahme von „herdr tippt nie“ (#662/#663).

## Source

- **File:** `core/hooks/plugin_refresh.py` (neu), `hooks/hooks.json`, `scripts/ship.py`, `core/hooks/config_loader.py`, `config.yaml`
- **Identifier:** `plugin_refresh.py` mit den Unterbefehlen `update`, `reload`, `run`, `hook`

## Dependencies

| Entity | Type | Purpose |
|--------|------|---------|
| `claude` CLI (`plugin marketplace update`, `plugin update --json`) | external | Plugin-Installationen aktualisieren |
| `herdr` CLI (`agent list`, `pane process-info`, `pane read`, `pane run`, `pane wait-output`, `machine list --json`) | external, optional | Sitzungen finden, prüfen, Befehl senden, weitere Rechner erfahren |
| `ssh` | external, optional | Modul auf weitere herdr-Rechner kopieren und dort starten |
| `ps -o lstart=` | external | Prozessstart einer Sitzung |
| `~/.claude/plugins/installed_plugins.json` | file | Liste der Installationen (Format `version: 2`) |
| `core/hooks/config_loader.py` (`PLUGIN_CONFIG_KEYS`) | module | Abschnitt `plugin_refresh` |
| `core/hooks/issue_claim.py` | module | Vorbild für Env-Schalter vor Config (nur Muster, kein Import) |
| `scripts/ship.py` | script | Auslöser nach dem Merge |
| docs/specs/feat-662-kette-flach.md, chore-663-rueckbau-autoclear.md, feat-667-fresh-session.md | spec | Vorarbeit „herdr tippt nie“, `pane run` nur in neue Panes |
| Issue #746 | issue | Auftrag und Leitplanken |

Nicht importiert und nicht verändert: `core/hooks/herdr_bridge.py`, `core/hooks/workflow.py` (werden parallel durch #743/#739 geändert). Das Modul nutzt nur die Standardbibliothek.

## Scope

### Affected Files

| File | Change Type | Description |
|------|-------------|-------------|
| core/hooks/plugin_refresh.py | CREATE | eigenständiges Modul (nur stdlib), Unterbefehle `update`, `reload`, `run` (mit `--local-only`), `hook` |
| hooks/hooks.json | MODIFY | `plugin_refresh.py hook` an SessionStart, UserPromptSubmit, Stop |
| scripts/ship.py | MODIFY | nach erfolgreichem Merge im Plugin-Repo `plugin_refresh.py run` losgelöst starten |
| core/hooks/config_loader.py | MODIFY | Abschnitt `plugin_refresh` in `PLUGIN_CONFIG_KEYS` und Defaults |
| config.yaml | MODIFY | dokumentierte Defaults des Abschnitts `plugin_refresh` |
| docs/architektur.md | MODIFY | Ausnahme „herdr tippt nie“ und Restrisiko dokumentieren |
| CHANGELOG.md, CLAUDE.md, .claude-plugin/plugin.json | MODIFY | Eintrag, Versionszeile, Version 4.35.0 |
| tests/test_plugin_refresh_746.py | CREATE | Tests zu allen ACs mit Fake-`claude`, Fake-`herdr`, Fake-`ssh`, Fake-HOME |

### Estimated Changes

- Files: 1 neues Modul, 1 neue Testdatei, 7 geänderte Dateien
- LoC: ca. +850/-10 (Modul ~500, Tests ~350)
- Risk Level: HIGH (tippt in fremde Sitzungen, ändert eine von Claude Code verwaltete Datei) → enge Schutzregeln, fail-open

## Implementation Details

1. **update.** Marketplace und Plugin-ID stammen aus dem Schlüssel `agent-os-openspec@<marketplace>` in `installed_plugins.json`. Zuerst `claude plugin marketplace update <marketplace>`, dann je Eintrag mit vorhandenem `projectPath` (bzw. Scope `user` ohne Pfad) `claude plugin update <id> --scope <scope> --json`, je (Projekt-Wurzel, Scope) nur einmal. Eintrag mit Worktree-Pfad meldet den Stand des Haupt-Repos; das Aktualisieren je Wurzel genügt.
2. **Aufräumen (`prune_stale`).** Einträge, deren `projectPath` nicht mehr existiert, werden entfernt. Datei erneut lesen, Hash mit dem Stand beim ersten Lesen vergleichen, nur bei Gleichheit schreiben; atomar ersetzen (temporäre Datei, `os.replace`); vorher Sicherungskopie. Eigener Schalter `prune_stale`.
3. **Zustand** in `~/.claude/openspec/plugin_refresh.json`: Zielversion N, Zeitpunkt der Ankunft von N auf diesem Rechner, erledigte Schlüssel `(pane, pid, N)`, `pending`, Zeitstempel für Drosselung. Sperrdatei gegen parallele Läufe.
4. **reload** (immer lokal auf dem jeweiligen Rechner). `herdr agent list`; je Claude-Sitzung außer der eigenen Pane (`HERDR_PANE_ID`): Neuladen ist nötig, wenn der Prozessstart (pid aus `pane process-info`, `LC_ALL=C ps -o lstart= -p <pid>`) vor Ankunft von N + 60 s liegt (unbekannt = nötig) und der Schlüssel nicht erledigt ist. Gesendet wird nur bei `agent_status` ∈ {idle, done} und bestandener Positivprüfung der Eingabebox: Die letzten zwei Linienzeilen (`─`) des sichtbaren Schirms (`pane read --source visible --format ansi`) schließen genau eine Zeile ein, die mit `❯` beginnt und danach leer ist oder nur gedimmten Text (`ESC[2m`) enthält. Status und Box werden direkt vor dem Senden erneut geprüft; dann `pane run <pane> "/reload-plugins --force"` und `pane wait-output --match Reloaded`. Erfolg: Schlüssel erledigt; sonst bleibt `pending`. Der losgelöste Lauf wiederholt alle 60 s bis `retry_minutes` (Default 30).
5. **run.** Lokal `update`, dann `reload`; danach je aktivierter Maschine aus `herdr machine list --json` das Modul per ssh nach `~/.claude/openspec/plugin_refresh.py` kopieren und dort `run --local-only` losgelöst starten (Uhr, herdr, ps und Zustand sind dort lokal). Die Binärsuche kennt zusätzlich `~/.local/bin`, `/opt/homebrew/bin`, `/usr/local/bin`, weil die nicht interaktive SSH-Shell einen kurzen PATH hat. Der ssh-Binärpfad ist überschreibbar (Env `OPENSPEC_PLUGIN_REFRESH_SSH`).
6. **hook.** SessionStart: höchstens alle `check_interval_minutes` (Default 60, 0 = aus) `run` losgelöst starten (deckt Releases aus Cloud und vom MacBook). Stop: ist `pending` gesetzt und der letzte Lauf älter als 120 s, `reload` losgelöst starten. UserPromptSubmit: Einmal-Hinweis je Sitzung und Version über `hookSpecificOutput.additionalContext`, wenn die geladene Version kleiner ist als die installierte und die Sitzung nicht in herdr läuft (#599). Der Hook liest nur Dateien und vergleicht Zeiten, startet nie einen wartenden Subprozess und endet immer mit Exit 0.
7. **Auslöser Release.** `scripts/ship.py` startet nach erfolgreichem Merge (`MERGED=yes`) und nur, wenn das Repo `.claude-plugin/plugin.json` enthält, `plugin_refresh.py run` aus dem Geschwisterpfad von `ship.py`: losgelöst, cwd = HOME, Streams auf DEVNULL, eigene Session. Kein Warten auf den Tag (Marketplace-Quelle ist `main`).
8. **Abschalten.** `plugin_refresh.enabled: false` oder Env `OPENSPEC_PLUGIN_REFRESH=0` (Env hat Vorrang). Ohne `claude`- bzw. `herdr`-Binary geschieht still nichts.
9. **Config-Schlüssel** (Abschnitt `plugin_refresh`, Default an): `enabled`, `prune_stale`, `check_interval_minutes`, `retry_minutes`.

## Expected Behavior

- **Input:** `installed_plugins.json`, Zustandsdatei, Ausgaben von `claude`, `herdr`, `ps`, `ssh`, Env `HERDR_PANE_ID`, `HERDR_BIN_PATH`, `OPENSPEC_PLUGIN_REFRESH`, Config-Abschnitt `plugin_refresh`
- **Output:** keine Ausgabe auf stdout/stderr der Hooks außer dem Einmal-Hinweis; Exit immer 0
- **Side effects:** Plugin-Updates, bereinigte `installed_plugins.json` (mit Sicherung), Zustandsdatei, genau der Befehl `/reload-plugins --force` in geeignete Panes, ssh-Kopie und losgelöster Start auf weiteren Rechnern

## Known Limitations

- Restrisiko: Beginnt Henning in der Sekunde zwischen der letzten Prüfung und dem Senden zu tippen, vermischt sich sein Text mit dem Befehl. Das Fenster ist kürzer als 1 s und wird in `docs/architektur.md` benannt.
- Cloud-Sitzungen und Rechner ohne herdr-Eintrag werden nicht aktiv aktualisiert; sie bekommen nur den Einmal-Hinweis bzw. den Stand beim nächsten Start.
- Alte Versionsordner im Plugin-Cache werden nicht aufgeräumt.
- Ein echter Durchlauf gegen ein lebendes herdr und einen echten zweiten Rechner ist nur manuell belegbar; automatisch belegt ist der Weg gegen Fake-Binaries.

## Out of Scope

- Cloud-Sitzungen aktiv aktualisieren
- Rechner, die nicht in herdr eingetragen sind
- Aufräumen alter Versionsordner im Plugin-Cache
- Dauer-Cronjob, `--wait-release` per `gh release view`, `herdr --machine` vom Server aus (verworfen, siehe ADR)

## Definition of Done

- [ ] Jede Acceptance Criterion ist durch einen automatischen Test belegt
- [ ] Regressionslauf `pytest tests/` grün, kein `pytest.skip` zur Entschärfung
- [ ] `herdr_bridge.py` und `workflow.py` sind unverändert (Diff gegen origin/main leer)
- [ ] Doku (`docs/architektur.md`), CHANGELOG, Version 4.35.0 (vor Auslieferung gegen origin/main geprüft, ggf. angepasst) veröffentlicht

## Acceptance Criteria

- **AC-1 (Update je Installation):** Given Fake-HOME mit `installed_plugins.json` (mehrere Einträge, darunter zwei mit gleicher Projekt-Wurzel und gleichem Scope sowie ein user-Eintrag ohne Pfad) und existierenden Pfaden / When `plugin_refresh.py update` läuft / Then ruft Fake-`claude` einmal `plugin marketplace update <marketplace>` auf, danach `plugin update agent-os-openspec@<marketplace> --scope <s> --json` genau einmal je (Projekt-Wurzel, Scope) und einmal für `user`
  - Test: tests/test_plugin_refresh_746.py::test_update_once_per_root_and_scope

- **AC-2 (Aufräumen):** Given Einträge mit nicht mehr vorhandenem `projectPath` und `prune_stale` an / When `update` läuft / Then sind genau diese Einträge aus der Datei entfernt, eine Sicherungskopie existiert, Einträge mit existierenden Pfaden und der user-Eintrag bleiben unverändert
  - Test: tests/test_plugin_refresh_746.py::test_prune_removes_only_missing_paths_with_backup

- **AC-3 (Unverändert-seit-Lesen):** Given die Datei wird zwischen erstem Lesen und Schreiben von außen verändert (Fake-`claude` schreibt sie während des Updates) / When der Aufräumschritt schreiben will / Then schreibt er nicht, die fremde Änderung bleibt erhalten und es entsteht kein Fehler (Exit 0)
  - Test: tests/test_plugin_refresh_746.py::test_prune_skips_when_file_changed

- **AC-4 (Schalter prune_stale):** Given `plugin_refresh.prune_stale: false` / When `update` läuft / Then bleibt `installed_plugins.json` byte-identisch, es entsteht keine Sicherungskopie, die Updates laufen trotzdem
  - Test: tests/test_plugin_refresh_746.py::test_prune_disabled_switch

- **AC-5 (Zustand, Zielversion, Ankunftszeit):** Given ein Update bringt Version N (Fake-`claude` meldet `newVersion`) / When `update` abgeschlossen ist / Then enthält `~/.claude/openspec/plugin_refresh.json` Zielversion N und die Ankunftszeit von N; bei erneutem Lauf mit gleicher Version bleibt die Ankunftszeit unverändert, bei höherer Version wird sie neu gesetzt
  - Test: tests/test_plugin_refresh_746.py::test_state_target_version_and_arrival

- **AC-6 (Reload-Entscheidung):** Given Sitzungen mit Prozessstart vor Ankunft + 60 s, nach Ankunft + 60 s und mit nicht ermittelbarer Startzeit (ps liefert nichts) / When `reload` läuft / Then wird nur für die erste und die dritte Sitzung neu geladen (unbekannt = nötig), nicht für die zweite
  - Test: tests/test_plugin_refresh_746.py::test_reload_decision_by_process_start

- **AC-7 (Nur einmal je Schlüssel):** Given eine Sitzung wurde erfolgreich neu geladen (Schlüssel `(pane, pid, N)` erledigt) / When `reload` erneut läuft / Then erhält sie keinen weiteren Befehl; bei neuem pid oder neuer Version N gilt sie wieder als offen
  - Test: tests/test_plugin_refresh_746.py::test_reload_key_only_once

- **AC-8 (Status):** Given Sitzungen mit `agent_status` working, blocked, idle, done und sonst gültiger leerer Eingabebox / When `reload` läuft / Then wird in working und blocked nie gesendet, in idle und done genau einmal
  - Test: tests/test_plugin_refresh_746.py::test_send_only_when_idle_or_done

- **AC-9 (Positivprüfung der Eingabebox):** Given sichtbare Schirme (a) leere Box, (b) Box mit getipptem, nicht gedimmtem Text, (c) Box mit nur gedimmtem Vorschlag, (d) Menü oder Rückfrage ohne `❯`-Box, (e) mehrzeilige Eingabe (mehr als eine Zeile zwischen den zwei Linien) / When `reload` läuft / Then wird nur für (a) und (c) gesendet; für (b), (d), (e) kein `pane run`, die Sitzung bleibt offen
  - Test: tests/test_plugin_refresh_746.py::test_input_box_positive_check_cases

- **AC-10 (Eigene Pane nie):** Given die eigene Pane (`HERDR_PANE_ID`) ist idle mit leerer Box und ihr Schlüssel offen / When `reload` läuft / Then erhält sie keinen Aufruf von `pane run`, `pane read` oder `pane process-info`
  - Test: tests/test_plugin_refresh_746.py::test_own_pane_never_touched

- **AC-11 (Erneute Prüfung vor dem Senden):** Given Fake-herdr meldet beim ersten Lesen idle und leere Box, beim zweiten Lesen direkt vor dem Senden working bzw. getippten Text / When `reload` läuft / Then wird nicht gesendet und der Schlüssel bleibt offen
  - Test: tests/test_plugin_refresh_746.py::test_recheck_right_before_send

- **AC-12 (Exakt der Befehl):** Given eine geeignete Sitzung / When gesendet wird / Then lautet der einzige `pane run`-Text exakt `/reload-plugins --force`; in allen Aufrufprotokollen des Fake-herdr kommt kein anderer `pane run`- oder Tipptext vor
  - Test: tests/test_plugin_refresh_746.py::test_sent_text_is_exact_command

- **AC-13 (Erfolgsprüfung):** Given Fake-`pane wait-output` meldet Treffer „Reloaded“ bzw. Zeitüberschreitung / When `reload` läuft / Then wird der Schlüssel nur bei Treffer erledigt; bei Zeitüberschreitung bleibt er offen und `pending` ist gesetzt
  - Test: tests/test_plugin_refresh_746.py::test_success_check_reloaded

- **AC-14 (Pending und Wiederholung):** Given eine offene, aber nicht sendbare Sitzung (z. B. working) im losgelösten `run` / When die Zeit fortschreitet (injizierbare Uhr/Schlafzeit) / Then wird alle 60 s erneut geprüft, sobald die Sitzung idle ist einmal gesendet, und nach `retry_minutes` beendet sich der Lauf mit gesetztem `pending`
  - Test: tests/test_plugin_refresh_746.py::test_pending_retry_until_retry_minutes

- **AC-15 (Weitere Maschinen per ssh):** Given Fake-herdr liefert `machine list --json` mit einer aktivierten und einer deaktivierten Maschine, Fake-`ssh` über überschreibbaren Binärpfad / When `run` läuft / Then kopiert es das Modul nach `~/.claude/openspec/plugin_refresh.py` der aktivierten Maschine, startet dort `run --local-only` losgelöst und berührt die deaktivierte nicht; mit `--local-only` erfolgt kein ssh-Aufruf und kein `machine list`
  - Test: tests/test_plugin_refresh_746.py::test_run_over_machines_via_ssh

- **AC-16 (Hook SessionStart gedrosselt):** Given `check_interval_minutes: 60` / When der SessionStart-Hook zweimal innerhalb 60 min läuft / Then startet nur der erste einen losgelösten `run` (Aufrufprotokoll), der zweite nicht; bei `check_interval_minutes: 0` nie; der Hook endet jeweils mit Exit 0, ohne auf den Subprozess zu warten
  - Test: tests/test_plugin_refresh_746.py::test_hook_session_start_throttled

- **AC-17 (Hook Stop):** Given `pending` gesetzt und letzter Lauf älter als 120 s bzw. jünger / When der Stop-Hook läuft / Then startet er im ersten Fall losgelöst `reload`, im zweiten und bei nicht gesetztem `pending` nichts
  - Test: tests/test_plugin_refresh_746.py::test_hook_stop_pending_threshold

- **AC-18 (Hook UserPromptSubmit):** Given geladene Version kleiner als installierte / When der Hook läuft / Then gibt er außerhalb von herdr (`HERDR_ENV` ungesetzt) genau einmal je Sitzung und Version einen Hinweis über `additionalContext` aus; in herdr, bei gleicher Version und beim zweiten Aufruf keine Ausgabe
  - Test: tests/test_plugin_refresh_746.py::test_hook_user_prompt_notice_once

- **AC-19 (Hook fail-open):** Given beschädigte Zustandsdatei, fehlende `installed_plugins.json` oder ein Fehler beim Start des Subprozesses / When einer der Hooks läuft / Then Exit 0 und leere Ausgabe (außer AC-18); die Hooks sind in `hooks/hooks.json` für SessionStart, UserPromptSubmit und Stop mit `${CLAUDE_PLUGIN_ROOT}/core/hooks/plugin_refresh.py hook` registriert
  - Test: tests/test_plugin_refresh_746.py::test_hooks_fail_open_and_registered

- **AC-20 (ship.py-Auslöser):** Given `scripts/ship.py` beendet einen Merge mit `MERGED=yes` in einem Repo mit `.claude-plugin/plugin.json` bzw. in einem Repo ohne diese Datei bzw. bei nicht erfolgtem Merge / When der Auslöser läuft (Start-Funktion mit Fake-Popen/Fake-Binary geprüft) / Then wird nur im ersten Fall `plugin_refresh.py run` gestartet: losgelöst, cwd = HOME, Streams DEVNULL, eigene Session; nie vor dem Merge
  - Test: tests/test_plugin_refresh_746.py::test_ship_trigger_only_after_merge_in_plugin_repo

- **AC-21 (Abschalten):** Given `plugin_refresh.enabled: false` bzw. Env `OPENSPEC_PLUGIN_REFRESH=0` (auch bei Config an) / When `update`, `reload`, `run` oder ein Hook läuft / Then erfolgt kein Aufruf von `claude`, `herdr`, `ssh`, keine Schreibung in Zustand und Installationsliste, Exit 0
  - Test: tests/test_plugin_refresh_746.py::test_disable_by_config_and_env

- **AC-22 (Fail-open ohne Binaries):** Given weder `claude` noch `herdr` auffindbar (PATH leer, `HERDR_BIN_PATH` ungesetzt) / When `run` und `reload` laufen / Then Exit 0, keine Ausnahme, kein Eintrag im Zustand, der als erfolgreich gilt; Projekte ohne herdr sind nicht betroffen (kein Breaking Change)
  - Test: tests/test_plugin_refresh_746.py::test_fail_open_without_binaries

- **AC-23 (Sperre gegen parallele Läufe):** Given ein laufender Lauf hält die Sperrdatei / When ein zweiter `run` oder `reload` startet / Then endet er sofort mit Exit 0 ohne Aufrufe von `claude` oder `herdr`; eine verwaiste Sperre (Prozess nicht mehr vorhanden) wird übernommen
  - Test: tests/test_plugin_refresh_746.py::test_lock_prevents_parallel_runs

- **AC-24 (Keine Änderung an fremden Hooks):** Given der fertige Stand / When `core/hooks/herdr_bridge.py` und `core/hooks/workflow.py` gegen origin/main verglichen und `plugin_refresh.py` auf Importe geprüft wird / Then sind beide Dateien unverändert und `plugin_refresh.py` importiert nur Standardbibliothek
  - Test: tests/test_plugin_refresh_746.py::test_no_changes_to_bridge_and_workflow_and_stdlib_only

- **AC-25 (Doku der Ausnahme):** Given `docs/architektur.md` / When der Abschnitt zu „herdr tippt nie“ gelesen wird / Then nennt er die Ausnahme (nur `/reload-plugins --force`, Leitplanken, Schalter) und das Restrisiko „Tippen in derselben Sekunde“; `config.yaml` und `PLUGIN_CONFIG_KEYS` enthalten den Abschnitt `plugin_refresh` mit Default an
  - Test: tests/test_plugin_refresh_746.py::test_docs_and_config_defaults

## Test Plan

Alle Tests in `tests/test_plugin_refresh_746.py`, ohne echte Netz- oder herdr-Aufrufe. Hilfsmittel: Fake-HOME (tmp) mit `installed_plugins.json` und `~/.claude/openspec/`; Fake-`claude` und Fake-`herdr` (kleine ausführbare Skripte, per `HERDR_BIN_PATH` bzw. PATH eingehängt), die jeden Aufruf als JSON-Zeile protokollieren und aus Fixture-Dateien antworten (Agentenliste, Prozessinfo, Schirminhalt mit ANSI, `wait-output`-Ergebnis); Fake-`ssh` über den überschreibbaren Binärpfad `OPENSPEC_PLUGIN_REFRESH_SSH`; Uhr und Wartezeit über Env überschreibbar. Das Test-Env setzt `HERDR_ENV`, `HERDR_PANE_ID`, `HERDR_BIN_PATH`, `OPENSPEC_PLUGIN_REFRESH`, `HOME` und `PATH` explizit.

### Automated Tests (TDD RED)

- [ ] GIVEN mehrere Einträge je Wurzel und Scope WHEN `update` THEN je (Wurzel, Scope) ein Update-Aufruf, ein user-Aufruf (AC-1)
- [ ] GIVEN fehlende Pfade WHEN `update` mit `prune_stale` THEN nur diese Einträge entfernt, Sicherung vorhanden (AC-2)
- [ ] GIVEN Datei zwischenzeitlich geändert WHEN Aufräumen THEN keine Schreibung (AC-3)
- [ ] GIVEN `prune_stale: false` WHEN `update` THEN Datei byte-identisch (AC-4)
- [ ] GIVEN Update auf N WHEN abgeschlossen THEN Zustand mit Zielversion und Ankunftszeit (AC-5)
- [ ] GIVEN drei Prozessstarts WHEN `reload` THEN Entscheidung nach Ankunft + 60 s, unbekannt = nötig (AC-6)
- [ ] GIVEN erledigter Schlüssel WHEN erneut `reload` THEN kein Befehl (AC-7)
- [ ] GIVEN vier Status WHEN `reload` THEN nur idle/done senden (AC-8)
- [ ] GIVEN fünf Schirmvarianten WHEN `reload` THEN nur leere Box und gedimmter Vorschlag senden (AC-9)
- [ ] GIVEN eigene Pane WHEN `reload` THEN kein Zugriff (AC-10)
- [ ] GIVEN Statuswechsel zwischen Prüfung und Senden WHEN `reload` THEN kein Senden (AC-11)
- [ ] GIVEN geeignete Sitzung WHEN gesendet THEN exakt `/reload-plugins --force` (AC-12)
- [ ] GIVEN Treffer oder Zeitüberschreitung WHEN `wait-output` THEN erledigt bzw. offen (AC-13)
- [ ] GIVEN nicht sendbare Sitzung WHEN `run` THEN Wiederholung alle 60 s bis `retry_minutes` (AC-14)
- [ ] GIVEN Maschinenliste WHEN `run` THEN ssh-Kopie und `run --local-only` nur für aktivierte Maschine (AC-15)
- [ ] GIVEN zwei SessionStarts WHEN Hook THEN ein Start gedrosselt (AC-16)
- [ ] GIVEN pending und Alter WHEN Stop-Hook THEN `reload` nur über 120 s (AC-17)
- [ ] GIVEN Version geladen < installiert WHEN UserPromptSubmit THEN Einmal-Hinweis nur außerhalb herdr (AC-18)
- [ ] GIVEN defekte Dateien WHEN Hook THEN Exit 0, Registrierung in `hooks/hooks.json` (AC-19)
- [ ] GIVEN Merge im Plugin-Repo bzw. ohne WHEN ship-Auslöser THEN Start nur im ersten Fall (AC-20)
- [ ] GIVEN Config aus oder Env 0 WHEN beliebiger Unterbefehl THEN keine Aufrufe (AC-21)
- [ ] GIVEN keine Binaries WHEN `run` THEN Exit 0 ohne Wirkung (AC-22)
- [ ] GIVEN Sperre gehalten WHEN zweiter Lauf THEN sofortiges Ende (AC-23)
- [ ] GIVEN fertiger Stand WHEN Diff und Importprüfung THEN `herdr_bridge.py`/`workflow.py` unverändert, nur stdlib (AC-24)
- [ ] GIVEN Doku und Config WHEN gelesen THEN Ausnahme, Restrisiko und Defaults vorhanden (AC-25)

Läufe: `pytest tests/test_plugin_refresh_746.py` (RED zuerst, dann GREEN); Regressionslauf `pytest tests/`; `python3 -m py_compile core/hooks/plugin_refresh.py scripts/ship.py core/hooks/config_loader.py`; `python3 scripts/sync_skills.py --check`.

## Wo ich für dich entschieden habe

- **Neu laden nur, wo es nötig ist.** Ich vergleiche, wann eine Sitzung gestartet wurde, mit dem Zeitpunkt, an dem die neue Version auf dem Rechner ankam. Nur ältere Sitzungen bekommen den Befehl. Ohne diesen Vergleich würde jede frisch gestartete Sitzung ständig einen überflüssigen Befehl eingetippt bekommen.
- **Stündliche Nachschau beim Sitzungsstart.** Wenn irgendwo eine Sitzung startet, prüft das Plugin höchstens einmal pro Stunde, ob es etwas nachzuziehen gibt. So werden auch Versionen erfasst, die du von einem anderen Gerät oder aus der Cloud ausgeliefert hast.
- **Kein Dauer-Cronjob.** Es läuft nichts rund um die Uhr im Hintergrund. Die Aktualisierung startet nach der Auslieferung einer Version, beim Sitzungsstart (gedrosselt) und kurz nach dem Ende einer Antwort, falls noch etwas offen ist. Ein Dauerdienst bräuchte nach unserer Server-Regel eine eigene Überwachung und wäre mehr Aufwand ohne Nutzen.
- **Karteileichen nur löschen, wenn der Ordner weg ist.** Alte Einträge werden nur entfernt, wenn der zugehörige Projektordner nicht mehr existiert. Davor wird eine Sicherungskopie angelegt, und es wird nur geschrieben, wenn die Datei sich in der Zwischenzeit nicht geändert hat. Wer es nicht will, schaltet es mit `prune_stale` ab.
- **Nur ruhende Sitzungen mit leerer Eingabezeile.** Arbeitet eine Sitzung gerade, wartet sie auf eine Antwort von dir oder steht in der Eingabezeile schon Text, wird nichts getippt; das Plugin versucht es später erneut, bis zu 30 Minuten lang.
- **Restrisiko „Tippen in derselben Sekunde“.** Fängst du genau in dem Sekundenbruchteil zwischen letzter Prüfung und Senden an zu tippen, vermischt sich dein Text mit dem Befehl. Das ist unwahrscheinlich (unter einer Sekunde) und nicht ganz auszuschließen; der Befehl ist harmlos und lässt sich mit einer Eingabe korrigieren. Es ist in der Doku benannt.

## Architektur-Entscheidung (ADR)

- **ADR-Nr.:** keine
- **Rationale:** Das Modul ist ein eigenständiges Hilfsprogramm nach dem Muster der bestehenden Hooks (Auskunft/Aktion per Unterbefehl, Config-Abschnitt, Env-Schalter) und führt keine neue Architekturebene ein. Die Ausnahme von „herdr tippt nie“ (#662/#663) ist vom PO ausdrücklich vorgegeben, auf einen einzigen Befehl begrenzt, abschaltbar und in `docs/architektur.md` dokumentiert; sie ändert die Entscheidung für den Rückbau des Auto-`/clear` nicht. Die Einstellung ist reversibel (Schalter, Rückbau durch Entfernen des Moduls und der Hook-Einträge).
- **Alternative A, Dauer-Cronjob:** verworfen, Server-Konvention verlangt dort einen Heartbeat; ereignisgetriebene Auslöser genügen.
- **Alternative B, `--wait-release` per `gh release view`:** verworfen, Messung zeigt: der Marketplace hat `source: "."`, der Stand kommt von `main`, nach dem Merge genügt `marketplace update`.
- **Alternative C, Zielsitzung erkennt ihre Version selbst:** verworfen, Sitzungen mit altem Stand haben den Code nicht.
- **Alternative D, `herdr --machine` vom Server aus:** verworfen, Uhrenvergleich und `ps` wären rechnerübergreifend; stattdessen läuft das Modul lokal auf jedem Rechner (per ssh kopiert und gestartet).

## Changelog

- 2026-12-05: Initial spec created
