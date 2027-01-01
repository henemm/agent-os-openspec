# Architektur und Nachschlagewissen

Ausgelagert aus CLAUDE.md (#580); CLAUDE.md enthält nur die Regeln, die in jedem Zug gelten. Der frühere Phasen-Ablauf (Spec, Briefing, Freigabe, Prüf-Agent, TDD-Artefakte) ist mit Epic #1709 entfernt; dieses Dokument beschreibt den Stand danach.

## Architektur

```
agent-os-openspec/
├── core/                    # Basis-System (immer installiert)
│   ├── hooks/               # Hooks, Hilfsmodule, Werkzeuge (Registrierung: hooks/hooks.json)
│   │   ├── bash_gate.py                 # PreToolUse Bash: Stop-Lock, Config-Schutz, Secrets, Pflicht-Dateien vor Commit
│   │   ├── post_bash.py                 # PostToolUse Bash: Hinweise (Unter-Issue, Kontext, Hauptordner)
│   │   ├── phase_listener.py            # UserPromptSubmit: Stop-Lock und Override (Name historisch; Phasen gibt es nicht mehr)
│   │   ├── klartext_gate.py             # Stop: blockt Git-Wörter in der Antwort an den Nutzer (aus: OPENSPEC_KLARTEXT=0)
│   │   ├── session_singleton_guard.py   # SessionStart/PreToolUse(alle)/SessionEnd: Worktree-Pflicht + Session-Register; CLI-Modi `claim`, `sync-main`
│   │   ├── worktree_write_guard.py      # PreToolUse Edit|Write: blockt Schreibzugriff aufs Main-Repo bei Worktree-Split
│   │   ├── claude_md_protection.py      # PreToolUse Edit|Write: schützt CLAUDE.md vor verbotenen Patterns/Aufblähung
│   │   ├── edit_verify.py               # PostToolUse Edit|Write: prüft, ob die Änderung wirklich auf Disk landete
│   │   ├── secrets_guard.py             # PreToolUse Bash+Read: blockt Zugriff auf Umgebungsdateien/Credentials/Keys
│   │   ├── secret_egress_guard.py       # PreToolUse (alle Tools): blockt ausgeschriebene Geheimnis-Werte
│   │   ├── mention_guard.py             # PreToolUse Bash: blockt nackte `@name` in gh-Texten (aus: OPENSPEC_MENTION_GUARD=0)
│   │   ├── workflow.py                  # CLI: base-ref, deploy-config, close-self, aufraeumen, melden, handoff, claim, context
│   │   ├── override_token.py            # Override-Token (TTL)
│   │   ├── volllauf_sperre.py           # Utility (KEIN Hook, #1033): rechnerweite Sperre, Testvolläufe nacheinander
│   │   ├── precondition_origins.py      # Eigenständiges CLI-Werkzeug (KEIN Hook): Herkunft von Testvorbedingungen einsammeln
│   │   ├── herdr_*.py, leitstand_*.py   # Herdr-App-Anbindung, Leitstand (siehe „Wichtige Dateien“)
│   │   ├── plugin_refresh.py            # Plugin-Aktualisierung aller Sitzungen (#746)
│   │   ├── hook_utils.py                # Shared Bootstrap (Imports, Parsing, Exit)
│   │   └── config_loader.py             # Config-Loader (YAML + Local Overrides)
│   ├── agents/              # developer-agent, implementation-validator, leitstand (Markdown)
│   └── commands/            # 00-intake, 70-deploy, 80-workflow
├── modules/                 # Domain-spezifische Erweiterungen
│   ├── ios-swiftui/         # iOS/SwiftUI Standards, Lokalisierung
│   └── home-assistant/      # HA Config-Validation, Dashboard-QA
├── templates/               # Vorlagen (u. a. projekt-claude-md.md)
├── .claude/agents/          # Generat aus core/agents (Cloud-Sitzungen ohne Plugin, #577)
├── setup.py                 # Installations- und Update-Tool (v3.0)
├── config.yaml              # Zentrale Konfiguration
├── changes/                 # Notizdateien je Änderung (#1326)
└── CHANGELOG.md             # Versionshistorie
```

## Modell-Zuweisung

Haiku für Mechanisches (Nachschlagen per Explore-Teilagent), Sonnet als Standard für Umsetzung nach fertigem Issue, Opus nur, wo Urteil nötig ist (Analyse, Zuschnitt, schwierige Fehlersuche). Die Hauptsitzung behält Planung und Urteil und prüft Stichproben. Die Gegenprüfung bei echtem Risiko übernimmt der Teilagent `implementation-validator`. Messung: `python3 scripts/token_tag.py`. Vorlage: `templates/agent_orchestration.md`.

## Stop Lock

Sofort-Pause für Claude:
- User sagt **"stop"/"stopp"/"anhalten"** → `phase_listener.py` setzt den Stop-Lock und meldet Auslöser und Wort zum Aufheben.
- Satzbau-Regel (#754): gesperrt wird nur, wenn ein Teilsatz der ersten oder letzten Zeile mit dem Stop-Wort beginnt, unverneint ist und keine Zusatzwörter hat. Eingefügte Blöcke (`<pasted_content>`), Codeblöcke, `>`-Zeilen, Zitate und Klammern zählen nicht.
- Alle Edit/Write/Bash werden durch `bash_gate.py` bzw. die Schutz-Hooks blockiert.
- User sagt **"resume"/"weiter"/"continue"/"weitermachen"/"fortfahren"** → wieder freigegeben (nur Zeile 1; ein Halt in derselben Nachricht gewinnt).
- Keywords konfigurierbar via `openspec.yaml` → `stop_lock`.

## Override Token

Einmal-Bypass für Schutzprüfungen:
- User sagt **"override"** → `phase_listener.py` erstellt den Token (gilt eine Stunde, Protokoll in `.claude/user_override_token.json`), auch bei `framework.enabled: false` (#1762; der Stop-Lock bleibt dort aus).
- `bash_gate.py` und die Schutz-Hooks prüfen den Token und lassen die gesperrte Aktion zu.
- Keywords konfigurierbar via `openspec.yaml` → `override_token`.

## Kontext-Haushalt (Token)

Etwa 70–75 % des Wiederlesens entstehen in Schritten mit über 100.000 Token Kontext; ein Schritt mit 200k kostet rund das Fünffache eines Schritts mit 40k. Regeln, die Hooks und Befehle stützen:

1. **Früh schneiden:** `post_bash.py` misst die Kontextgröße aus dem Transcript (`.claude/context_usage/<session>.json`) und weist ab `context_budget.clear_threshold_tokens` darauf hin (einmal je Stufe, danach je 50k). `workflow.py context` meldet die Messwerte (`CONTEXT_TOKENS=`, `CONTEXT_CUT=`, `CONTEXT_HANDOFF=`); bei `CONTEXT_HANDOFF=on` übergibt die Sitzung per `workflow.py handoff --same --start` an eine frische Sitzung im selben Worktree. Auskunft, kein Gate; Kill-Switch `context_budget.enabled: false`.
2. **Nachschlagen abgeben:** „Wo wird X benutzt?“ geht an einen Explore-Teilagenten (Haiku), der nur die Antwort zurückgibt.
3. **Befehle bündeln:** `scripts/ship.py` erledigt pushen, PR anlegen, CI abwarten und optional mergen in einem Aufruf.
4. **Gezielt lesen:** Zeilenbereiche und gezielte Suchen statt ganzer Dateien.
5. **Übergabe:** Vorgängerin schließen (`workflow.py handoff --close-prev <Terminal>` bzw. `close-self`); danach entfernt `core/hooks/arbeitskopien.py` ihre Arbeitskopie, wenn alles ausgeliefert und gesichert ist (#1734); Doppelstart verhindert der Vermerk `handoff_same` samt Ziel-Terminal. Ablauf und Orte: `docs/bedienung.md`.

## Plugin-Aktualisierung aller Sitzungen (#746): Ausnahme von „herdr tippt nie“

Grundsatz seit #662/#663: herdr tippt nie in eine laufende Sitzung. Einzige, vom PO vorgegebene Ausnahme ist `core/hooks/plugin_refresh.py` (nur Standardbibliothek, Exit immer 0):

- **Was:** `update` aktualisiert jede Installation des Plugins (`claude plugin marketplace update`, dann `claude plugin update … --scope <s> --json` je Projekt-Wurzel und Scope) und räumt Einträge gelöschter Projektordner aus `installed_plugins.json` (Sicherungskopie, nur wenn die Datei seit dem Lesen unverändert ist, Schalter `prune_stale`). Seit #1775 stellt es vorher je Projekt den Eintrag des Hauptordners vor die seiner Arbeitskopien, auch bei `prune_stale: false`: `claude plugin update` aktualisiert nur den ersten Eintrag desselben Repos und Scopes. Ein gescheiterter Aufruf läuft ein zweites Mal über den anderen Weg zu GitHub (SSH bzw. HTTPS); danach wird an `installed_plugins.json` nachgeprüft, und was noch alt ist, bekommt eine zweite Runde. `reload` sendet über die neue Herdr-App (`hc`, #1358) in ruhende Sitzungen genau einmal je (Pane, Prozess, Version) den Befehl `/reload-plugins --force`. `run` = `update` + `reload`, danach per ssh dasselbe (`run --local-only`) auf jedem verbundenen Rechner aus `hc machine ls` (Rechner ohne installiertes Plugin werden übersprungen); ist die Liste leer, wie auf iMac und Server, auf den in der SSH-Konfiguration bekannten Zielen aus `KNOWN_HOSTS`, ohne den eigenen Rechner (#1775).
- **Auslöser:** `scripts/ship.py` nach erfolgreichem Merge im Plugin-Repo; SessionStart höchstens alle `check_interval_minutes`; Stop, wenn noch Sitzungen offen sind (`pending`) und der letzte Lauf über 120 s zurückliegt. Sitzungen außerhalb von herdr bekommen bei UserPromptSubmit einmal je Version einen Hinweis.
- **Leitplanken:** Gesendet wird ausschließlich der Text `/reload-plugins --force`; nie in das eigene Terminal (`HC_TERMINAL_ID`); nur bei Status ruhend (idle/done) und nur, wenn die Eingabebox positiv als leer erkannt ist (zwischen den letzten zwei Linien genau eine Zeile, die mit `❯` beginnt und danach leer ist oder nur gedimmten Vorschlagstext enthält; Menüs, Rückfragen, getippter oder mehrzeiliger Text fallen durch). Status und Eingabebox werden direkt vor dem Senden erneut geprüft; im Zweifel wird nicht gesendet und bis `retry_minutes` (Default 30) jede Minute erneut versucht. Nur Sitzungen, deren Prozess vor Ankunft der neuen Version (+ 60 s) startete. Sperrdatei gegen parallele Läufe.
- **Belegte Sperre (#1358):** `run` und `update` hinterlassen dann einen Auftrag (`~/.claude/openspec/plugin_refresh.rerun`), den der laufende Lauf je Runde und am Ende übernimmt: neu installieren, bei Bedarf neu verteilen, volle Wiederholzeit. Verteilt wird `plugin_refresh.py` aus der höchsten installierten Version.
- **Protokoll (#1358):** `~/.claude/openspec/plugin_refresh.log` je Rechner (Start, Installieren, Verteilen, Senden, Sperre; höchstens rund 64 KB). „installiert“ nennt die eingetragenen Stände; was zurückblieb, steht als „nicht aktualisiert: <Ordner> (<Scope>) <alt> statt <neu>: <Fehlerzeile>“ darunter (#1775). Scheitert das Erneuern von Cockpit oder Leitstand-Vorlage, steht die Fehlerzeile dabei; beide laufen mit `~/.local/bin` im `PATH`, auch über SSH (#1792).
- **Schalter:** `plugin_refresh.enabled: false` in der Config oder Umgebungsvariable `OPENSPEC_PLUGIN_REFRESH=0` (Vorrang) schalten alles ab; ohne `claude`- bzw. `hc`-Programm geschieht still nichts.
- **Restrisiko „Tippen in derselben Sekunde“:** Beginnt jemand in dem Bruchteil einer Sekunde zwischen der letzten Prüfung und dem Senden zu tippen, vermischt sich der Text mit dem Befehl. Das Fenster ist kürzer als eine Sekunde und nicht ganz auszuschließen; der Befehl ist harmlos und lässt sich mit einer Eingabe korrigieren.

## Auslieferung (#1628)

Der Marktplatz-Eintrag in `.claude-plugin/marketplace.json` zeigt nicht auf das ganze Repo, sondern auf den Zweig `plugin-dist` (`{"source": "github", "repo": "henemm/agent-os-openspec", "ref": "plugin-dist"}`). Den Zweig baut `scripts/build_plugin_dist.py` im Schritt „Auslieferungszweig aktualisieren“ von `release.yml`, in jedem Lauf, dessen Version getaggt ist (#1806: Fehlendes trägt so der nächste oder ein erneuter Lauf nach): Baum des Release-Tags ohne `docs/artifacts`, `docs/specs`, `docs/context`, `docs/briefings` und `tests` (Konstante `EXCLUDE`), höchstens 20 MB, als normaler Commit auf den bisherigen Kopf (Push ohne Zwang, eigener Index, HEAD und Arbeitsbaum unberührt). Hooks und Befehle lesen aus diesen Ordnern nur im Projekt des Anwenders, nie im Plugin-Ordner; `docs/befehle/` und die übrige Doku bleiben in der Fassung. `main` behält alle Nachweise. Rückweg: `source` wieder auf `"."`.

## Hook-Architektur (Kern-Gates + ergänzende Guards)

Registrierung zentral in `hooks/hooks.json` (Plugin-Modus) bzw. `.claude/settings.json` (Copy-Modus). Reihenfolge innerhalb eines Events entspricht der Listen-Reihenfolge in `hooks.json`.

**SessionStart:** `session_singleton_guard.py register` — legt Sitzungseintrag an → `session_banner.py` — zeigt Version, frischt markierte Kurzbefehle in `~/.claude/commands` auf, zieht den Haupt-Ordner über den gemeinsamen Kern `sync_folder` nach (#1069; inhaltsgleiche unversionierte Dateien legt er dabei nach `agentos-reste` beiseite, ein noch laufender Merge bleibt ohne Hinweis, #1121); Unerledigtes geht per `additionalContext` an Claude (#399) → `plugin_refresh.py hook` — startet gedrosselt die Plugin-Aktualisierung (#746) → `herdr_resume.py` — nur in der neuen Herdr-App: meldet, wie das Gespräch nach Absturz oder Neustart weitergeht; ebenso nach `EnterWorktree`/`ExitWorktree` (PostToolUse), denn `claude --resume` findet ein Gespräch nur in seinem Ordner. Ein schlafender Wächter-Prozess hält die Meldung gültig, wenn Claude als erstes Programm des Terminals per `kill -9` endet (#1113)

**PreToolUse, alle Tools:** `session_singleton_guard.py guard` — erzwingt Worktree-Pflicht (blockt Schreib-Tools im Haupt-Repo; je Projekt abschaltbar mit `worktree: required: false`, #1048; ausgenommen die Leitstand-Sitzung mit `agent_type` = exakter Name des Leitstand-Agenten (#1208) ohne `agent_id`, Heartbeat wird vorher geschrieben, #1236; ohne Git, #445, und in Repos ohne ersten Commit, #1499, greift sie nicht) → `secret_egress_guard.py` — blockt ausgeschriebene `.env`-Werte in JEDEM Tool-Input und, nur bei Bash, Umleitungsziele ausserhalb der Sicherheitszone (Issue #97/#237). Bewusst ohne Matcher: der Wert-Check gilt fuer alle Tools, nicht nur Bash.

**PreToolUse Edit|Write|MultiEdit** (in dieser Reihenfolge): `worktree_write_guard.py` → `claude_md_protection.py` → [module hooks] (Phasen-, TDD- und Review-Gates sind mit #1712 entfernt)

**PreToolUse Bash:** `secrets_guard.py` → `bash_gate.py` → [module hooks]
  Intern (bash_gate.py, das Kern-Gate): Stop-Lock → Config-Schutz (Schreibzugriff auf wirksame Gate-Config, Ausweg "override") → Git Fast-Path → Secrets → Pflicht-Dateien vor Commit (die Commit-Gates 5b/5c/5d, Merge-Riegel, State-Integrity u. a. entfielen mit #1712)

**PreToolUse Read:** `secrets_guard.py`

**PostToolUse Bash:** `post_bash.py` → [module hooks]
  Intern: Hinweise zu Unter-Issue, Kontext und Hauptordner (die Testlauf-Erkennung `last_test_run` entfiel mit #1712)

**PostToolUse Edit|Write|MultiEdit:** `edit_verify.py` — prueft, dass die Aenderung tatsaechlich auf Disk gelandet ist (fail-open)

**UserPromptSubmit:** `phase_listener.py` → `plugin_refresh.py hook` (Einmal-Hinweis auf neuere Plugin-Version außerhalb herdr, #746) → [module hooks]
  Intern: Override → Stop-Lock (Freigabewörter gibt es seit #1712 nicht mehr)

**SessionEnd:** `session_singleton_guard.py cleanup`

**Kein Hook — direkter CLI-Aufruf:** `session_singleton_guard.py claim --issue N[,M]`
  Traegt die Issue-Nummer(n) explizit ins Session-Register ein, statt sie aus dem Workflow-Namen
  zu erraten. Wird aus `/00-intake` aufgerufen, sobald die Nummer bekannt ist — vor dem
  Workflow-Start. Ein Claim verfaellt automatisch, sobald der aktive Workflow zu einer anderen
  Issue-Nummer gehoert. Als einziger Modus gibt `claim` Meldungen auf stdout aus; die drei
  Hook-Modi bleiben still.

**Kein Hook — zweiter CLI-Modus:** `session_singleton_guard.py sync-main` zieht den Haupt-Ordner (der Banner versucht das beim Start dort selbst, #399)
per `git fetch` + `git merge --ff-only` nach (Issue #169). Der Guard lässt im Haupt-Ordner genau
diesen einen Bash-Aufruf durch; freie Git-Befehle dort bleiben gesperrt. Seit #1069 auch aus einem
Worktree nutzbar: er löst sich über `git worktree list` auf den Haupt-Ordner auf und zieht dort nur
den Standardzweig (`origin/HEAD`, sonst `main`/`master`) nach. Die Regeln stehen in EINEM Kern,
`session_banner.sync_folder` (Ergebnis `SyncResult`), den Banner, `sync-main`, `post_bash.py`
(nach erfolgreichem `git push` auf den Standardzweig oder `gh pr merge`, nur aus einem Worktree,
auch bei `framework.enabled: false`) und `scripts/ship.py` (nach dem Merge, vor `start_plugin_refresh`)
nutzen. Bei offenen Änderungen, laufendem Merge/Rebase, eigenen Commits, anderem Zweig oder
gescheitertem Fast-Forward bleibt alles unverändert (Hinweis an Claude bzw. Exit 1); offline schweigt
der Automatismus. Schalter `main_folder.auto_sync` (Vorgabe an) gilt nur für den Automatismus.
Seit #1121 prüft `main_folder_heal.heal_untracked` vor dem Merge unversionierte (auch ignorierte)
Dateien am Zielpfad eingehender Dateien: sind alle byteweise gleich (reguläre Datei, gleiches
Ausführbit), werden sie nach `<git-dir>/agentos-reste/<UTC-Zeit>/<Pfad>` verschoben (nie gelöscht)
und bei endgültig gescheitertem Merge zurückgeschoben, ohne ein vorhandenes Ziel zu überschreiben;
ist eine abweichend (auch Symlink, Verzeichnis im Weg, Datei auf einem Elternpfad), wird nichts
angefasst und der Grund nennt bis zu 5 Pfade. Der Merge läuft mit `--no-overwrite-ignore` und
protokolliert jeden Versuch samt `exit=` in `<git-dir>/agentos-nachziehen.log` (ab 64 KB neu).
Nach der Wartezeit wird er nicht mehr per SIGTERM beendet (kippt #399), sondern läuft im
Hintergrund zu Ende: Status `laeuft_noch`, kein zweiter Versuch, Banner und `post_bash` schweigen,
`sync-main` endet mit Exit 1 und dem Hinweis, gleich erneut zu prüfen.

**Kein Hook — Registrierung je Issue:** `issue_claim.py` (#461), aufgerufen von `workflow.py claim`: Eintrag als Kommentar am Issue, Doppelstart bricht ab (`--uebernehmen`), fail-open ohne Netz; aus mit `issue_claim.enabled: false` oder `OPENSPEC_ISSUE_CLAIM=0`. Ohne Workflow registriert auch `workflow.py nachweis <N>` (`nachweis.py`, #994, Stand je Sitzung in `.claude/nachweis/`, Freigabe mit `--fertig`); ein späteres `start` derselben Sitzung verwendet den Eintrag weiter.

## Session-Register

`.claude/session-locks/<session_id>.json` beantwortet, wer gerade woran arbeitet.
`workflow.py sessions` zeigt die Eintraege als Tabelle, `--json` liefert sie roh.

Liveness: `os.kill(pid, 0)` gegen die gespeicherte `CLAUDE_PID`, ersatzweise `last_seen` gegen
`_STALE_SECONDS`. Fehlt die eigene Lock-Datei, legt der Heartbeat sie neu an (`reregistered:
true`) — nur in diesem Ausnahmefall, der 60s-Throttle bleibt sonst unangetastet.

**Bekannte Einschraenkung (Issue #122):** Ein Eintrag, dessen PID inzwischen ein fremder lebender
Prozess belegt (PID-Recycling im laufenden Boot), wird nie gereapt. `boot_id` schuetzt nur gegen
Reboot. Bestandsproblem, kein Regressionsschaden.

## Verzeichnis-Konventionen

| Pfad | Zweck |
|------|-------|
| `core/hooks/*.py` | 4 konsolidierte Kern-Gates + ergänzende Guards + Utilities |
| `core/agents/*.md` | Agent-Definitionen mit YAML-Frontmatter (`developer-agent`, `implementation-validator`, `leitstand`); `omitClaudeMd: true` (#831, #833) lässt die automatisch geladene CLAUDE.md weg; `developer-agent` und `implementation-validator` tragen den Abschnitt „Server-Konventionen“ |
| `core/commands/*.md` | Slash-Command-Definitionen — **Quelle** für `skills/` |
| `skills/*/SKILL.md` | Generiert (`python3 scripts/sync_skills.py`), nie direkt editieren; Drift blockt Release |
| `modules/<name>/` | Domain-Module mit eigener config.yaml |
| `templates/` | Wiederverwendbare Vorlagen (`projekt-claude-md.md`, Spec-Vorlagen der Module) |

## Hook-Entwicklung

Checks, die zu Befehls-, Commit- oder Eingabe-Prüfungen gehören, kommen IN die bestehenden Kern-Hooks (`bash_gate.py`, `post_bash.py`, `phase_listener.py`), nicht als separate Dateien. Ein eigenständiger neuer Hook (wie `secrets_guard.py`, `worktree_write_guard.py`) ist nur gerechtfertigt, wenn der Check ein eigenes Event oder eine eigene Matcher-Kombination braucht oder unabhängig von den Kern-Gates greifen muss (z. B. Session-/Worktree-Enforcement). Neue Hooks IMMER in `hooks/hooks.json` registrieren. Modul-spezifische Hooks werden via `modules/<name>/config.yaml` → `hooks:` registriert.

**Hook-Pfade niemals cwd-relativ (#165).** Hook-Kommandos laufen im *aktuellen* Arbeitsverzeichnis der Sitzung, nicht im Projekt-Root ([Doku](https://code.claude.com/docs/en/hooks)). `python3 .claude/hooks/x.py` bricht deshalb, sobald die Sitzung in einem Unterordner steht — im Plugin `${CLAUDE_PLUGIN_ROOT}/...`, in Projekt-`settings.json` `python3 "${CLAUDE_PROJECT_DIR}/.claude/hooks/x.py"` (Anfuehrungszeichen Pflicht: Projektordner duerfen Leerzeichen enthalten).

```python
# Modul-Hook schreiben — nutze hook_utils fuer Bootstrap:
from hook_utils import setup_path, find_project_root, get_tool_input, block, allow
setup_path()
from config_loader import load_config

def main():
    tool_input = get_tool_input()
    file_path = tool_input.get("file_path", "")

    if violation_detected:
        block("BLOCKED: Reason for blocking")
    allow()

if __name__ == "__main__":
    main()
```

**Exit-Codes:** 0 = erlaubt, 2 = blockiert (stderr wird Claude angezeigt)

## Improvement-Flow zwischen Projekten

### Improvements zu diesem Meta-Projekt beitragen

Wenn in einem Projekt eine Verbesserung am Framework entsteht:

1. **Extrahieren**: Projekt-spezifische Details entfernen
2. **Generalisieren**: Auf andere Domains anwendbar machen
3. **Dokumentieren**: Notizdatei `changes/<Issue>-<kurzname>.md` anlegen (#1326)
4. **PR erstellen**: Mit Referenz zum Ursprungsprojekt

### Improvements aus diesem Projekt beziehen

```bash
# Framework in bestehendes Projekt aktualisieren — lokal geaenderte Dateien bleiben stehen,
# neue Fassung als <name>.new daneben (Manifest .claude/framework_manifest.json, #72)
python3 /path/to/agent-os-openspec/setup.py /path/to/project --update

# Force-Update (alle Dateien überschreiben, auch lokale Anpassungen)
python3 /path/to/agent-os-openspec/setup.py /path/to/project --update --force

# Neues Modul hinzufügen
python3 /path/to/agent-os-openspec/setup.py /path/to/project --module ios-swiftui

# Kurze Slash-Command-Aliase generieren (z.B. /50-implement statt /agent-os-openspec:50-implement)
python3 /path/to/agent-os-openspec/setup.py /path/to/project --command-aliases   # empfohlen: pro Projekt; Redirect-Aliase liefern ohne geladenes Plugin (Cloud-Sitzung) den Befehlstext aus skills/<name>/SKILL.md bzw. bei Konsumenten aus dem Pin-Cache selbst nach oder stoppen mit BEFEHLSTEXT FEHLT (#562: Konsumenten einmal --update bzw. --cloud-gates laufen lassen, geänderte Dateien committen)
# Sammelordner mehrerer Repos (#650): findet die bisherige Suche nichts, zählen die direkten Unterordner (ohne versteckte
# Ordner und Symlinks) — genau ein Framework-Checkout, sonst der gemeinsame Pin-Stand der Konsumenten; mehrdeutig = Stopp
# Global (~) NUR falls kein Projekt eine eigene Version von 40-tdd-red/50-implement/
# 60-validate/70-deploy/80-workflow/81-add-artifact/99-reset pflegt — sonst shadowed
# der globale Alias die Projekt-Datei (Issue #87, Claude-Code-Scope-Präzedenz-Bug)

# Version prüfen
python3 /path/to/agent-os-openspec/setup.py --version
```

## Wichtige Dateien

| Datei | Beschreibung |
|-------|--------------|
| `setup.py` | Installations- und Update-Tool (v3.0) |
| `config.yaml` | Template fuer Projektkonfiguration |
| `CHANGELOG.md` | Versionshistorie |
| `core/hooks/bash_gate.py` | Kern-Gate Bash (Stop-Lock/Config-Schutz/Secrets/Pflicht-Dateien vor Commit) |
| `core/hooks/post_bash.py` | PostToolUse Bash (Hinweise zu Unter-Issue, Kontext, Hauptordner) |
| `core/hooks/phase_listener.py` | UserPromptSubmit Listener (Stop-Lock/Override; Name historisch) |
| `core/hooks/session_singleton_guard.py` | SessionStart/PreToolUse/SessionEnd: Worktree-Pflicht + Session-Register; CLI-Modus `claim --issue` |
| `core/hooks/worktree_write_guard.py` | PreToolUse Edit/Write: blockt Split-Brain-Schreibzugriff aufs Main-Repo |
| `core/hooks/claude_md_protection.py` | PreToolUse Edit/Write: schuetzt CLAUDE.md vor verbotenen Patterns/Aufblaehung |
| `core/hooks/edit_verify.py` | PostToolUse Edit/Write: prueft Edit tatsaechlich auf Disk gelandet |
| `core/hooks/secrets_guard.py` | PreToolUse Bash+Read: blockt Zugriff auf .env/Credentials/Keys |
| `core/hooks/secret_refs.py` | Kein Hook: gemeinsame Prüfung von `secrets_guard.py` und `bash_gate.py`, ob ein Befehl eine Geheimnisdatei öffnet oder nur nennt; im Zweifel Zugriff (#1687) |
| `core/hooks/secret_egress_guard.py` | PreToolUse (alle Tools): blockt ausgeschriebene .env-WERTE im Tool-Input; bei Bash zusaetzlich Umleitungsziele ausserhalb der Sicherheitszone (Projekt, `extra_allowed_write_dirs`, eigenes Sitzungs-Scratchpad) |
| `core/hooks/workflow.py` | CLI mit `base-ref`, `deploy-config`, `close-self`, `aufraeumen`, `melden`, `handoff`, `claim`, `context` |
| `core/hooks/volllauf_sperre.py` | Utility, KEIN Hook (#1033): rechnerweite Sperre (`fcntl.lockf`, nur Linux, fail-open), damit Testvolläufe nacheinander laufen; Anmeldung per `pytest_anmelden`, CLI `status` |
| `core/hooks/override_token.py` | Override-Token-Verwaltung (TTL) |
| `core/hooks/hook_utils.py` | Shared Bootstrap (Imports, Parsing, Exit-Helpers); `read_state_json`, `read_state_text`, `atomic_write_text`, `is_stop_locked` lesen und schreiben Zustandsdateien nur als eigene normale Datei (#416, #422) |
| `core/hooks/config_loader.py` | Config-Loader (YAML + Local Overrides) |
| `core/hooks/precondition_origins.py` | Eigenstaendiges CLI-Werkzeug, KEIN Hook/Gate: sammelt per Regex Herkunft von Testvorbedingungen ein (Sprachprofile in `config.yaml`) |
| `core/hooks/issue_claim.py` | Utility, KEIN Hook: Registrierung je Issue per GitHub-Kommentar, Doppelstart-Abbruch, Freigabe bei Auslieferung/Abbruch (#461) |
| `core/hooks/herdr_bridge.py` | Utility, KEIN Hook: räumt alte Workflow-Labels der Herdr-Sidebar weg (#466, Anzeige seit #1712 entfernt), schaltet vor einer Übergabe das Plugin im Zielordner per `settings.local.json` ein, falls dort nirgends entschieden (`ensure_plugin_enabled`, #728), startet Folgesitzungen auf dem eigenen Rechner (Fernstart seit #1712 entfernt), fail-open, Kill-Switch `herdr.enabled` |
| `core/hooks/herdr_env.py` | Utility, KEIN Hook (#1114, Vertrag in #1112): einzige Stelle, die altes herdr (`HERDR_ENV=1`, gewinnt bei beiden) und neue Herdr-App (`HC_TERMINAL_ID`) unterscheidet (`umgebung()`, `hc_terminal()`, `hc_binary()`, `hc_socket_da()`). In der neuen App setzt `herdr_bridge.py` den Workflow-Stand per `hc label` als `openspec.ticket`, `.phase`, `.step`, `.next`, `.turn` (`du`, `claude`, `wartet`) am eigenen Terminal und entfernt alle fünf ohne laufenden Workflow; synchron mit höchstens 1 s, weil `hc label` keine Sequenznummer kennt. Plan-Fenster und Dirigent bleiben dort aus. Kill-Switch `herdr.enabled` gilt für beide |
| `core/hooks/herdr_app.py` | Utility, KEIN Hook (#1116): Übergabe in der neuen Herdr-App. `starten` legt per `herdr-app do space.new` einen eigenen Bereich mit dem ganzen Auftrag im Startbefehl an (bei gemeldetem Fehler Rückfall `hc run --bg --no-parent --keep` im eigenen Bereich, nach Zeitlimit keiner) und verlangt einen Startnachweis (höchstens 20 s); `zustand`, `ruht_abwarten`, `bildschirm`, `beenden` lesen und beenden per `hc`. Aufrufer ist nur `herdr_bridge.py`, dort liegen Bedingungen, Sperre und Belege für beide Umgebungen |
| `core/hooks/lage_uebersicht.py` | Utility, KEIN Hook (#765): Übersicht steuernder Sitzungen (Plan-Fenster seit #1383 entfernt) |
| `core/hooks/leitstand_freigabe.py` | Hilfsmodul (#1368), kein eigener Hook: seit #1712 nur noch `hc`-/SSH-Aufrufe (`_lauf`, `_hostname`) für `melden.py`; die Spec-Freigabe durch den Leitstand ist entfernt |
| `core/hooks/herdr_resume.py` | Eigenständiger Hook (#1113): Fortsetzungsbefehl für die neue Herdr-App (OSC 7577), fail-open, Aufruf `waechter <pid>` nur intern |
| `core/hooks/plugin_refresh.py` | Eigenständiges Modul (#746, Unterbefehle `update`, `reload`, `run`, `hook`): aktualisiert nach jeder neuen Plugin-Version alle Installationen, räumt verwaiste Einträge auf, sendet ruhenden herdr-Sitzungen mit leerer Eingabezeile einmal `/reload-plugins --force`; Config `plugin_refresh`, Abschalter `OPENSPEC_PLUGIN_REFRESH=0`; siehe Abschnitt „Plugin-Aktualisierung aller Sitzungen“ |
| `scripts/sync_cloud_agents.py` | Erzeugt markierte Kopien `.claude/agents/` aus `core/agents` (Cloud ohne Plugin, #577); `--check` blockt Drift im Release-Check |
| `core/herdr-app/openspec-tickets/` | Mod für die neue Herdr-App (#1117): Ticket-Spalte rechts. `modell.js` ordnet und beschriftet (reine Funktionen, über `node` getestet), `main.js` zeichnet nur. Liest die Labels `openspec.*` live aus der App, schreibt nichts. Den früheren Abschnitt „Lagebild“ gibt es seit #1618 nicht mehr. |
| `scripts/herdr_app_leiste.py` | Eigenständiges Werkzeug, KEIN Hook (#1117): `einrichten`, `entfernen`, `status` der Ticket-Spalte. Leitet `layouts/openspec.json` aus dem `main.json` der App ab, kopiert den Mod nach `mods/openspec-tickets`, schaltet um; `--dirigent <Maschine>` stellt den Rechner der Rechnerliste ein (#1118, #1618, ohne Option bleibt der frühere Wert, sonst der eigene Rechner); fasst `main.json`, `settings.json` und fremde Dateien nie an. Claude ruft es auf die Bitte „Richte die Ticket-Spalte in der Herdr-App ein“ bzw. „Entferne …“ auf: `python3 ${CLAUDE_PLUGIN_ROOT}/scripts/herdr_app_leiste.py einrichten` |
| `scripts/ship.py` | Eigenstaendiges Werkzeug, KEIN Hook: pushen, PR anlegen, CI abwarten, optional mergen in EINEM Aufruf (Kontext-Haushalt); `setup.py` kopiert es nach `.claude/scripts/` |
| `docs/befehle/<name>.md` | Begruendungen und Sonderfaelle, aus den gekuerzten `core/commands/*.md` ausgelagert (#740); der Befehlstext verweist darauf, der Wortlaut ist per Test abgesichert |

## Slash-Commands Übersicht

| Command | Beschreibung |
|---------|--------------|
| `/00-intake` | Einstieg: Ticket lesen, am Issue eintragen, eigene Arbeitskopie, dann bauen, testen, benutzen, ausliefern |
| `/70-deploy` | Deployment (projektspezifisches Template, muss angepasst werden) |
| `/80-workflow` | Melden, Übergabe, Eintragen am Issue, Kontext, Selbstschließen, Auslieferstand |

## Langfassungen der Kernregeln

Die Kurzfassungen stehen in CLAUDE.md; hier der bisherige Wortlaut.

### Beim Bearbeiten des Frameworks

1. **Keine Breaking Changes** ohne Migration-Pfad
2. **Notizdatei** `changes/<Issue>-<kurzname>.md` bei jeder Änderung (Format `changes/README.md`, #1326)
3. **Versionsnummer** und CHANGELOG (`.claude-plugin/plugin.json`, `CHANGELOG.md`): setzt `release.yml` bei der Veröffentlichung, kein PR erhöht sie selbst (`docs/arbeitsweise.md`)
4. **Tests** für Hooks: Manuell in einem Test-Projekt validieren
5. **`core/hooks/` und `core/agents/` sind Infrastruktur**: Änderungen nur mit Edit/Write; ein Schutz, der zu Unrecht blockt, wird repariert. Niemals per Bash/`sed` am Schutz vorbeischreiben: der Umweg ist kein Freibrief, sondern ein Fehler. `override` (eine Stunde, Protokoll in `.claude/user_override_token.json`) gibt allein der Nutzer.

### Arbeitsanweisungen für Claude

Wenn du an diesem Framework arbeitest:

1. **Verstehe den Kontext**: Dies ist ein Meta-Projekt, Änderungen betreffen viele abhängige Projekte
2. **Teste Hooks**: Validiere Python-Hooks auf Syntax-Fehler vor Commit
3. **CHANGELOG**: Jede Änderung als Notizdatei unter `changes/` dokumentieren (#1326)
4. **Versionierung**: Semantische Versionierung (MAJOR.MINOR.PATCH)

#### Arbeitskopien und Sitzungen

**Sitzungen blockieren sich gegenseitig NICHT.** Jede Sitzung arbeitet in einer eigenen Arbeitskopie (bei `worktree: required: false` teilen sich Sitzungen im Hauptordner Arbeitsdateien und Git-Stand). Schutzprüfungen gelten nur für die eigene Sitzung.

Siehst du eine andere laufende Sitzung, ist das nicht dein Problem. Niemals einen Commit verweigern oder dem User Befehle zur manuellen Ausführung geben, weil eine *fremde* Sitzung etwas tut.

Bei Feature-Requests:
- Prüfe erst, ob das Feature in core/ oder als Modul gehört
- Core = universell für alle Projekte
- Module = domain-spezifisch
