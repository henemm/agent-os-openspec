# Context: feat-746-plugin-aktuell (Issue #746)

## Request Summary

Nach jeder Veröffentlichung einer neuen Plugin-Version sollen ohne Zutun alle Sitzungen
auf Server und iMac (weitere Rechner, wenn in herdr eingetragen und erreichbar) auf dem
neuen Stand sein: (1) jede Installation des Plugins auf dem Rechner aktualisieren und
Alt-Einträge entfernter Worktrees aufräumen, (2) in jede ruhende herdr-Sitzung mit leerer
Eingabezeile einmal `/reload-plugins --force` senden, (3) Auslöser nach dem Release plus
Nachzügler, (4) Sitzungen ohne herdr bekommen einen einmaligen Hinweis.
Bewusste, vom PO vorgegebene Ausnahme von „herdr tippt nie“ (#662/#663), begrenzt auf
genau diesen einen Befehl.

## Messungen (2026-12-05, herdr 0.9.5, Plugin 4.34.0)

- `~/.claude/plugins/installed_plugins.json` (Format `version: 2`):
  `plugins["agent-os-openspec@henemm-private"]` ist eine Liste von Einträgen mit
  `scope` (user|project|local), `projectPath` (fehlt bei user), `installPath`, `version`,
  `installedAt`, `lastUpdated`, `gitCommitSha`.
  Server: 31 Einträge, davon 20 mit nicht mehr vorhandenem `projectPath`; Versionen
  4.28.0–4.34.0. iMac: nur `local`-Einträge, Versionen 4.20.0–4.34.0, die meisten
  Worktree-Ordner existieren dort noch.
- Update-Befehle (von Hand bewährt): `claude plugin marketplace update henemm-private`,
  dann je Eintrag im `projectPath` `claude plugin update agent-os-openspec@henemm-private
  --scope <scope>` (`--json` verfügbar).
- `herdr agent list` → JSON `result.agents[]` mit `agent` ("claude"), `agent_status`
  (idle|done|working|blocked), `pane_id`, `cwd`, `agent_session.value` (Sitzungs-ID).
- `herdr pane process-info --pane <id>` → `result.process_info.foreground_processes[]`
  mit `pid`, `name`. Startzeit: `LC_ALL=C ps -o lstart= -p <pid>` (Linux und macOS,
  Ortszeit).
- `herdr pane read <pane> --source visible --format ansi`: Eingabezeile beginnt mit
  `❯` + geschütztem Leerzeichen zwischen zwei Linien aus `─`. Leer = nichts dahinter.
  Claudes eigener Vorschlagstext erscheint ausschließlich gedimmt (`ESC[2m`), getippter
  Text des Nutzers nicht gedimmt.
- `herdr pane run <pane> <text>` tippt und sendet; `herdr pane wait-output --match
  "Reloaded" --timeout <ms> <pane>` prüft das Ergebnis.
- `herdr machine list --json` → `[{label:"iMac", target:"imac", enabled:true}]`.
  `herdr --machine iMac …` funktioniert vom Server; `ssh imac` ebenso. Nicht-interaktive
  SSH-Shell am iMac hat PATH `/usr/bin:/bin:/usr/sbin:/sbin`; `claude` und `herdr`
  liegen in `~/.local/bin` → Binärsuche muss diese Orte selbst kennen.
- Eigene Pane: `HERDR_PANE_ID`, Binary `HERDR_BIN_PATH`, `HERDR_ENV=1`.

## Related Files

| Datei | Bezug |
|------|-------|
| `core/hooks/herdr_bridge.py` | herdr-Aufrufmuster (`_binary` :93, `_pp_quick` :600, `plugin_version` :588); wird von #743/#739 parallel geändert → NICHT anfassen |
| `core/hooks/workflow.py` | ebenso parallel geändert → NICHT anfassen |
| `core/hooks/session_banner.py` | liest `installed_plugins.json` (:93–129), SessionStart-Hinweise (:545–574) |
| `core/hooks/config_loader.py` | `PLUGIN_CONFIG_KEYS` (:40–52), Defaults (:608) |
| `core/hooks/issue_claim.py` | Muster Env-Schalter vor Config (:77–90) |
| `config.yaml` | dokumentierte Defaults (`herdr:` :407 ff.) |
| `hooks/hooks.json` | Hook-Registrierung (SessionStart, Stop, …) |
| `scripts/ship.py` | Merge-Ende (:388–390); wartet nicht auf `release.yml` |
| `.github/workflows/release.yml` | taggt nach Versions-Bump auf main |
| `tests/test_handoff_tab_694.py`, `tests/test_herdr_sidebar_466.py`, `tests/test_fix_728_handoff_plugin.py` | Testmuster: Fake-herdr per `HERDR_BIN_PATH`, Fake-HOME mit `installed_plugins.json` |
| `docs/specs/feat-662-kette-flach.md`, `docs/specs/chore-663-rueckbau-autoclear.md`, `docs/architektur.md` :306 | „Herdr tippt nichts“ – Ausnahme dokumentieren |

## Existing Patterns

- herdr-Aufrufe ohne Shell, mit Zeitlimit, fail-open; Binary nur über absoluten Pfad.
- Einstellungen: Abschnitt in `config.yaml`, Schlüssel in `PLUGIN_CONFIG_KEYS`, Env-Schalter
  mit Vorrang (`OPENSPEC_<NAME>` ∈ 0/false/off).
- Einmal-Hinweise per `hookSpecificOutput.additionalContext`, Merker als Datei.
- Hooks in `hooks/hooks.json` mit `${CLAUDE_PLUGIN_ROOT}/core/hooks/<x>.py`.

## Dependencies / Dependents

- Abhängig von: `claude`-CLI, `herdr`-CLI (optional), `ssh` zu herdr-Maschinen (optional).
- Es gibt bisher keinen Code für andere Rechner (`--machine`, ssh) und keinen Vergleich
  „geladen gegen installiert“.
- Das Sitzungsregister speichert weder Plugin-Version noch Pane.

## Existing Specs

- feat-662 / chore-663: Auto-`/clear` ausgebaut, „herdr tippt nie“.
- feat-667 / feat-696: `pane run` nur in neue Panes.
- #599 (CHANGELOG): Hooks laufen nach Update aus altem Versionsordner bis zum Neuladen.

## Risks

- Tippen in eine Sitzung, in der Henning gerade schreibt → nur bei Status idle/done UND
  leerer Eingabezeile; Zustand direkt vor dem Senden erneut prüfen; im Zweifel nicht tippen.
- Sitzungen mit altem Plugin-Stand haben den neuen Code nicht → Erkennung darf nicht auf
  Mitwirkung der Zielsitzung beruhen (Prozess-Startzeit gegen Zeitpunkt des Updates).
- Paralleländerungen (#743, #739) → eigenes Modul, keine Änderung an `herdr_bridge.py`
  und `workflow.py`.
- Projekte ohne herdr/ohne `claude`-CLI → alles still und fail-open.
- Dauerlast: Nachzügler-Lauf am Sitzungsende muss gedrosselt und billig sein.

## Analysis

**Type:** Feature. **Scope:** 1 neues Modul (~500 LoC) + Tests (~350 LoC), 5 geänderte
Dateien (`hooks/hooks.json`, `scripts/ship.py`, `core/hooks/config_loader.py`,
`config.yaml`, Doku). **Risk:** hoch (tippt in fremde Sitzungen, ändert eine von Claude
Code verwaltete Datei) → enge Schutzregeln, fail-open.

### Zusatzmessungen

- `claude plugin update … --scope project --json` in einem Worktree-Ordner meldet den Stand
  des Haupt-Repos (`updateOutcome: up_to_date`, `newVersion`): Einträge mit Worktree-Pfad
  werden nie adressiert, sie sind reine Altlasten. Dauer je Aufruf ~1,4 s.
- Marketplace hat `source: "."` → Stand kommt von `main`; nach dem Merge mit Versions-Bump
  genügt `marketplace update`, kein Warten auf den Tag nötig.

### Affected Files

| Datei | Change | Zweck |
|------|--------|-------|
| `core/hooks/plugin_refresh.py` | CREATE | eigenständig, nur stdlib, kein Import aus `herdr_bridge`/`workflow`; Unterbefehle `update`, `reload`, `run`, `hook` |
| `hooks/hooks.json` | MODIFY | `plugin_refresh.py hook` an SessionStart, UserPromptSubmit, Stop |
| `scripts/ship.py` | MODIFY | nach erfolgreichem Merge im Plugin-Repo losgelöst `plugin_refresh.py run` |
| `core/hooks/config_loader.py`, `config.yaml` | MODIFY | Abschnitt `plugin_refresh` (Default an) |
| `docs/architektur.md`, `CHANGELOG.md`, `CLAUDE.md`, `.claude-plugin/plugin.json` | MODIFY | Ausnahme „herdr tippt nie“, Version |
| `tests/test_plugin_refresh_746.py` | CREATE | Fake-`claude`, Fake-`herdr`, Fake-HOME |

### Technical Approach (nach Gegenprüfung durch Plan-Agent, Variante „schlank“ mit Abweichungen)

- **update:** Marketplace und Plugin-ID aus dem Schlüssel `agent-os-openspec@<marketplace>`.
  `claude plugin marketplace update <m>`, dann je Eintrag mit vorhandenem `projectPath`
  (bzw. user ohne Pfad) `claude plugin update <id> --scope <s> --json`, je (Projekt-Wurzel,
  Scope) nur einmal. Einträge mit fehlendem `projectPath` entfernen: Datei erneut lesen,
  nur schreiben, wenn seit dem Lesen unverändert (Hash), atomar ersetzen, Sicherungskopie;
  eigener Schalter `prune_stale`.
- **Zustand** `~/.claude/openspec/plugin_refresh.json`: Zielversion N, Zeitpunkt der Ankunft
  von N auf diesem Rechner, erledigte Schlüssel `(pane, pid, N)`, `pending`, Zeitstempel
  für Drosseln. Sperrdatei gegen parallele Läufe.
- **reload (immer lokal auf dem jeweiligen Rechner):** `herdr agent list`; je Claude-Sitzung
  außer der eigenen Pane: Neuladen nötig, wenn Prozessstart (pid aus `pane process-info`,
  `ps -o lstart=`) vor Ankunft von N + 60 s liegt (unbekannt = nötig) und Schlüssel nicht
  erledigt. Startzeit bleibt entgegen der Gegenprüfung drin: ohne sie bekäme jede neu
  gestartete Sitzung dauerhaft einen überflüssigen Befehl getippt.
  Senden nur bei `agent_status` ∈ {idle, done} UND Positivprüfung der Eingabebox: die
  letzten zwei Linienzeilen (`─`) des sichtbaren Schirms schließen genau eine Zeile ein,
  die mit `❯` beginnt und danach leer ist oder nur gedimmten Text enthält (Menüs,
  Rückfragen, mehrzeilige Eingaben fallen durch). Status und Box direkt vor dem Senden
  erneut prüfen, dann sofort `pane run <pane> "/reload-plugins --force"`,
  `pane wait-output --match Reloaded`. Erfolg → erledigt; sonst offen. Solange etwas offen
  ist, wiederholt der losgelöste Lauf alle 60 s bis `retry_minutes` (Default 30).
- **run:** update + reload lokal; danach je aktivierter Maschine aus `herdr machine list
  --json`: Modul per ssh nach `~/.claude/openspec/plugin_refresh.py` kopieren und dort
  `run --local-only` losgelöst starten (Uhr, herdr, ps, Zustand alles lokal dort; Binärsuche
  kennt `~/.local/bin`, `/opt/homebrew/bin`, `/usr/local/bin`). Kein `herdr --machine` nötig.
- **hook:** SessionStart: höchstens alle `check_interval_minutes` (Default 60, 0 = aus)
  losgelöst `run` (deckt Releases aus Cloud/MacBook). Stop: wenn `pending` und letzter Lauf
  > 120 s her, losgelöst `reload`. UserPromptSubmit: Einmal-Hinweis je Sitzung und Version,
  wenn geladene Version < installierte und die Sitzung nicht in herdr läuft (#599). Der
  Hook selbst startet nie einen wartenden Subprozess (nur Datei lesen, Zeit vergleichen).
- **Auslöser Release:** `ship.py` nach `MERGED=yes`, nur wenn das Repo `.claude-plugin/
  plugin.json` enthält; Modul aus dem Geschwisterpfad von `ship.py`, cwd = HOME, Streams
  DEVNULL, eigene Session. Kein Warten auf den Tag.
- **Abschalten:** `plugin_refresh.enabled: false`, Env `OPENSPEC_PLUGIN_REFRESH=0`;
  ohne `claude`-/`herdr`-Binary still nichts tun.

### Verworfen

- Dauer-Cronjob (Server-Konvention: nur mit Heartbeat; ereignisgetrieben reicht).
- `--wait-release` per `gh release view` (Messung: unnötig).
- Mitwirkung der Zielsitzung zur Versionserkennung (alte Stände haben den Code nicht).
- `herdr --machine` vom Server aus (Uhrenvergleich und `ps` wären rechnerübergreifend).

### Restrisiko

Beginnt Henning in der Sekunde zwischen letzter Prüfung und Senden zu tippen, vermischt
sich sein Text mit dem Befehl. Fenster < 1 s; wird in `docs/architektur.md` benannt.

### Open Questions

Keine für den PO: Vorgabe und Leitplanken stehen im Issue.

## Auftragsrahmen (PO, 2026-12-05) – gilt für jede fortsetzende Sitzung

- Einzelaufgabe ohne Auftragsliste: nach der Auslieferung von #746 kein weiteres Issue starten.
- Parallel arbeiten andere Sitzungen an #743 und danach #739 (beide ändern
  `core/hooks/herdr_bridge.py` und `core/hooks/workflow.py`): eigenes Modul, diese beiden
  Dateien nicht anfassen; vor Implementierung und vor dem Commit `origin/main` prüfen
  (Versionsnummer 4.35.0 ggf. anpassen).
- Nur an PO-Punkten halten (Produktfragen per AskUserQuestion).
- Spec automatisch freigegeben (Ampel grün); Hinweise des Spec-Prüfers ohne Spec-Änderung
  in den Tests berücksichtigen: Grenzfall „Start zwischen Ankunft und Ankunft + 60 s“ wird
  neu geladen; die Liste geänderter Dateien umfasst 8 Einträge.
