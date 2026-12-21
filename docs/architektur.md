# Architektur und Nachschlagewissen

Ausgelagert aus CLAUDE.md (#580); CLAUDE.md enthält nur die Regeln, die in jedem Zug gelten.

## Architektur

```
agent-os-openspec/
├── core/                    # Basis-System (immer installiert)
│   ├── hooks/               # 4 konsolidierte Kern-Gates + ergänzende Guards (Registrierung: hooks/hooks.json)
│   │   ├── edit_gate.py                 # PreToolUse Edit|Write (Kern-Gate: Phase/TDD/LoC)
│   │   ├── bash_gate.py                 # PreToolUse Bash (Kern-Gate: Stop-Lock/Secrets/Commit)
│   │   ├── post_bash.py                 # PostToolUse Bash (Testlauf-Hinweis last_test_run, kein Verdict)
│   │   ├── phase_listener.py            # UserPromptSubmit (Approval/Stop-Lock/Override)
│   │   ├── footer_gate.py               # Stop: prueft die ❗Du-Fusszeile gegen next_step()
│   │   ├── klartext_gate.py             # Stop: blockt Git-Woerter in der Antwort an den Nutzer (aus: OPENSPEC_KLARTEXT=0)
│   │   ├── session_singleton_guard.py   # SessionStart/PreToolUse(alle)/SessionEnd: Worktree-Pflicht + Session-Register; CLI-Modus `claim`
│   │   ├── worktree_write_guard.py      # PreToolUse Edit|Write: blockt Schreibzugriff aufs Main-Repo bei Worktree-Split
│   │   ├── claude_md_protection.py      # PreToolUse Edit|Write: schuetzt CLAUDE.md vor verbotenen Patterns/Aufblaehung
│   │   ├── tdd_enforcement.py           # PreToolUse Edit|Write: tiefe RED-Artefakt-Validierung (ergaenzt edit_gate.py)
│   │   ├── post_implementation_gate.py  # PreToolUse Edit|Write: erzwingt User-Review nach Implementierung
│   │   ├── edit_verify.py               # PostToolUse Edit|Write: prueft ob Aenderung wirklich auf Disk landete
│   │   ├── secrets_guard.py             # PreToolUse Bash+Read: blockt Zugriff auf .env/Credentials/Keys
│   │   ├── mention_guard.py             # PreToolUse Bash: blockt nackte `@name` in gh-Texten (aus: OPENSPEC_MENTION_GUARD=0)
│   │   ├── skill_gate.py                # PreToolUse Skill: /70-deploy nur bei deploy.autonomous (#707)
│   │   ├── agent_spawn_gate.py          # PreToolUse Agent|Task: Adversary-Limit (nach VERIFIED/3x BROKEN gesperrt), zaehlt Agent-Starts (#578)
│   │   ├── workflow.py                  # Workflow State CLI (isolierte JSON-Files)
│   │   ├── qa_gate.py                   # QA-Gate: Test-Output validieren oder per --run konfigurierten Testbefehl selbst ausfuehren, Verdict setzen
│   │   ├── volllauf_sperre.py           # Utility (KEIN Hook, #1033): rechnerweite Sperre, Testvolläufe nacheinander; `status` nennt Halter und Wartende
│   │   ├── adversary_dialog.py          # Adversary-Dialog: Spec-Checkliste, Tri-State-Verdict
│   │   ├── evidence_gate.py             # Opt-in Evidence-Gate vor phase8_complete (Simulator-Beleg, #447)
│   │   ├── override_token.py            # Shared Override-Token Management (TTL, Multi-WF)
│   │   ├── migrate_state.py             # v2 → v3 State-Migration
│   │   ├── precondition_origins.py      # Eigenstaendiges CLI-Werkzeug (KEIN Hook/Gate, nicht in hooks.json): Herkunft von Testvorbedingungen einsammeln
│   │   ├── herdr_env.py                 # Utility (KEIN Hook, #1114): welche Umgebung? altes herdr, neue Herdr-App (`hc`) oder keine
│   │   ├── herdr_app.py                 # Utility (KEIN Hook, #1116): Terminals der neuen Herdr-App starten, lesen, beenden (`hc`, `herdr-app`)
│   │   ├── herdr_bridge.py              # Utility (KEIN Hook): Herdr-Sidebar (#466), Plan-Pane rechts (#476), frische Sitzung je Auftrags-Issue (#667)
│   │   ├── lage_uebersicht.py           # Utility (KEIN Hook, #765): Übersicht steuernder Sitzungen im Plan-Fenster (herdr lokal + `herdr.plan_pane.machines`, gh fail-open)
│   │   ├── herdr_resume.py              # Eigenständiger Hook (#1113): meldet der neuen Herdr-App den Fortsetzungsbefehl der Sitzung (OSC 7577), sonst No-op
│   │   ├── plugin_refresh.py            # Eigenständiges Modul (#746): Plugin-Aktualisierung aller Sitzungen; Hook-Aufruf `hook`, Config `plugin_refresh`
│   │   ├── hook_utils.py                # Shared Bootstrap (Imports, Parsing, Exit)
│   │   └── config_loader.py             # Config-Loader (YAML + Local Overrides)
│   ├── agents/              # Agent-Definitionen (Markdown)
│   └── commands/            # Slash-Commands (siehe "Slash-Commands Übersicht" unten)
│       ├── 00-intake.md, 01-feature.md
│       ├── 10-context.md, 20-analyse.md, 30-write-spec.md
│       ├── 40-tdd-red.md, 50-implement.md, 60-validate.md
│       ├── 70-deploy.md, 80-workflow.md, 81-add-artifact.md
│       └── 82-test.md, 83-user-story.md, 90-retro.md, 99-reset.md
├── modules/                 # Domain-spezifische Erweiterungen
│   ├── ios-swiftui/         # iOS/SwiftUI Standards, TDD, Localization
│   └── home-assistant/      # HA Config-Validation, Dashboard-QA
├── templates/               # Spec-Templates
├── .claude/agents/          # Generat aus core/agents (Cloud-Sitzungen ohne Plugin, #577)
├── setup.py                 # Installations- und Update-Tool (v3.0)
├── config.yaml              # Zentrale Konfiguration
├── changes/                 # Notizdateien je Änderung (#1326)
└── CHANGELOG.md             # Versionshistorie
```

## Der 8-Phasen-Workflow (v2.0)

```
┌─────────────────────────────────────────────────────────────────────────┐
│                         OPENSPEC WORKFLOW v2.0                          │
├─────────────────────────────────────────────────────────────────────────┤
│                                                                         │
│  phase0_idle                                                            │
│       │                                                                 │
│       ▼                                                                 │
│  phase1_context ─── /10-context ───► Kontext sammeln                       │
│       │                                                                 │
│       ▼                                                                 │
│  phase2_analyse ─── /20-analyse ───► Anforderungen analysieren             │
│       │                                                                 │
│       ▼                                                                 │
│  phase3_spec ────── /30-write-spec ► Spezifikation schreiben               │
│       │                                                                 │
│       ▼                                                                 │
│  phase4_approved ── "approved" ─► User-Freigabe (GATE)                  │
│       │                                                                 │
│       ▼                                                                 │
│  phase5_tdd_red ─── /40-tdd-red ───► Tests schreiben, MÜSSEN FEHLSCHLAGEN  │
│       │                           + ECHTE Artefakte!                    │
│       ▼                                                                 │
│  phase6_implement ─ /50-implement ─► Code schreiben, Tests GRÜN machen     │
│       │                                                                 │
│       ▼                                                                 │
│  phase7_validate ── /60-validate ──► Validierung                           │
│       │                                                                 │
│       ▼                                                                 │
│  phase8_complete                  ► Fertig, bereit für Commit           │
│                                                                         │
└─────────────────────────────────────────────────────────────────────────┘
```

**Direkt-Weg (`workflow_type: direct`, #781):** `workflow.py start <name> --type direct --issue <N>`
startet in `phase6_implement` und kennt nur den Übergang nach `phase8_complete`: ohne Spec, Briefing,
Freigabe und Adversary, aber mit Testlauf-Stempel, Nachweis und einer Grenze von 30 hinzugefügten Zeilen
App-Code (Tests, Markdown, `.claude/`, `docs/artifacts/` zählen nicht). `workflow.py upgrade` stuft vor
Phase 8 ohne Arbeitsverlust auf `feature-fast` hoch (weiter mit `/30-write-spec`). Weil es keine Spec
gibt, setzt `scripts/ship.py` (`ensure_direct_trailer`, #789) vor dem Push einen leeren Commit mit dem
Trailer `Spec-Gate: skip Direkt-Weg #<N>`, damit die CI-Prüfung `spec-gate` nicht rot wird; nur wenn der
Workflow eindeutig zum Branch passt und eigene Commits existieren, sonst fail-open ohne Vermerk.

## Parallele Workflows (v3 — Isolierter State)

Jeder Workflow bekommt ein eigenes JSON-File in `.claude/workflows/`.
Welcher Workflow fuer eine Sitzung aktiv ist, haengt vom Arbeitsordner ab (siehe unten).

**Priorität bei der Namens-Auflösung:** `workflow.py` liest den aktiven Workflow-Namen NICHT
direkt aus der Env-Var, sondern ueber `hook_utils.resolve_active_workflow()`. Die Priorität haengt
davon ab, ob die Session in einem Worktree laeuft:

- **Worktree-Session:** worktree-lokale `.claude/active_workflow`-Datei > worktree-lokale
  `settings.local.json`-Env-Section. Die eingefrorene `OPENSPEC_ACTIVE_WORKFLOW`-Env-Var wird
  bewusst NICHT konsultiert (Issue #58): sie ist ein Startzeit-Schnappschuss und koennte auf den
  Workflow einer parallelen Session zeigen — da alle Workflow-JSONs im geteilten Hauptrepo liegen,
  wuerde ein fremder Name sonst die "Datei existiert"-Pruefung bestehen und die Session kapern.
  Sind beide worktree-lokalen Quellen leer, gilt: kein aktiver Workflow.
- **Main-Repo-Session (kein Worktree):** eigener Zeiger der Sitzung > Zeiger der Vorgaengerin >
  `.claude/active_workflow`-Datei > `settings.local.json` > `OPENSPEC_ACTIVE_WORKFLOW`-Env-Var.

**Besitzerin im Haupt-Ordner (#1031):** `workflow.py start`, `switch` und `resume` schreiben
zusaetzlich `.claude/active_workflows/<kennung>.json` (`name`, `owner`, `pane`); die Kennung
liefert `auftrag_owner_key()`.

- Der eigene Zeiger gilt auch nach `/clear` (gleiche Kennung, sonst gleicher `CLAUDE_PID`).
- Den Zeiger der Vorgaengerin erhaelt nur die Nachfolgerin aus `handoff --same --start`, nicht
  die aus einem `handoff` fuer ein anderes Issue.
- Datei, settings und Env-Var werden uebersprungen, wenn der genannte Workflow einer anderen
  lebenden Sitzung gehoert (auch bei inline gesetzter Env-Var). Ist die Besitzerin tot, gilt er
  nur, wenn keine andere Sitzung lebt. Uebernehmen: `workflow.py resume <N|name>`; das ist auch
  nach einem Neustart ohne herdr noetig, solange eine andere Sitzung lebt.
- Ohne Besitzerin (Altbestand) oder ohne Sitzungskennung gilt die Kette wie bisher.
- Abschluss und Abbruch entfernen alle Zeiger auf den Workflow, den gemeinsamen Zeiger nur, wenn
  er dessen Namen traegt.

Eine manuell inline gesetzte Env-Var (`OPENSPEC_ACTIVE_WORKFLOW=x python3 ...`) wird also von einer
vorhandenen `active_workflow`-Datei ueberstimmt, wenn diese auf einen anderen, existierenden
Workflow zeigt — und im Worktree ueberhaupt nicht mehr als Quelle herangezogen.

**SYMLINK VERBOTEN:** Der `.active`-Symlink-Fallback ist deaktiviert. `workflow.py` bricht mit FATAL-Error ab wenn `OPENSPEC_ACTIVE_WORKFLOW` nicht gesetzt ist. Nach `workflow.py start <name>` gibt das Tool die notwendige `export`-Zeile direkt aus.

```
.claude/workflows/
├── FEAT_001.json        ← State fuer FEAT_001
├── BUG_042.json         ← State fuer BUG_042
└── _archive/            ← Abgeschlossene Workflows
```

**Schreiben unter Dateisperre (#737):** `workflow.py` (`_save_active`, `_claim_store`) und
`post_bash.py` (`_record_test_run`) lesen, ändern und schreiben die State-Datei unter einer
gemeinsamen exklusiven Sperre `<name>.json.lock` (Sidecar-Datei, leer, bleibt liegen; über
`herdr_bridge._pp_flock`). Damit setzt die Issue-Registrierung im Hintergrund keinen
Phasenwechsel mehr zurück; `_save_active` übernimmt dabei einen vorhandenen `issue_claim` von der
Platte. Die Sperre gilt fail-open: Nach ~2 s Wartezeit oder ohne `fcntl` wird ohne Sperre
geschrieben. Weitere Schreiber ohne Sperre: #859.

```bash
# Workflow starten — Ausgabe enthaelt die Pflicht-export-Zeile
python3 .claude/hooks/workflow.py start "feature-login"
export OPENSPEC_ACTIVE_WORKFLOW=feature-login   # ← SOFORT setzen

# Alle weiteren Befehle immer mit Env-Var-Prefix
OPENSPEC_ACTIVE_WORKFLOW=feature-login python3 .claude/hooks/workflow.py status
OPENSPEC_ACTIVE_WORKFLOW=feature-login python3 .claude/hooks/workflow.py phase phase6_implement
OPENSPEC_ACTIVE_WORKFLOW=feature-login python3 .claude/hooks/workflow.py finish
```

Beim Agent-Spawn den Workflow-Namen immer im Prompt uebergeben: `export OPENSPEC_ACTIVE_WORKFLOW=<name>` als erste Pflicht-Zeile im Agent-Brief.

### Migration von v2
```bash
python3 .claude/hooks/migrate_state.py          # Dry run
python3 .claude/hooks/migrate_state.py --apply   # Tatsaechlich migrieren
```

## TDD mit ECHTEN Artefakten

`edit_gate.py` prueft RED-Test-Artefakte bevor Code-Edits in phase6+ erlaubt werden.

**Artefakte registrieren (v3):**
```bash
python3 .claude/hooks/workflow.py add-artifact test_output "logs/test.log" "Tests failed: 3 errors" phase5_tdd_red
python3 .claude/hooks/workflow.py add-artifact screenshot "docs/artifacts/test-failed.png" "UI assertion error" phase5_tdd_red
python3 .claude/hooks/workflow.py mark-red "3 tests failed"
python3 .claude/hooks/workflow.py mark-ui-red "UI test assertion error"
```

**Akzeptiert:** Screenshots (>1KB), Test-Output-Logs, UI-Test-Output, API-Responses
**Blockiert:** Kein RED-Artefakt → kein Code-Edit in phase6+

**Tests schon grün (#514):** kein vorgetäuschtes RED, sondern benannter Sprung und Abgleich:
```bash
python3 .claude/hooks/workflow.py phase-skip phase5_tdd_red "<Grund>" --evidence <pfad>  # nur Feature, aus phase4/5
python3 .claude/hooks/workflow.py reconcile            # KEY=VALUE: SPEC_IN_MAIN, PR_MERGED, TESTS_GREEN, Vorschlag
python3 .claude/hooks/workflow.py reconcile --apply    # setzt nur step_override + reconcile_result, nie die Phase
```
`phase-skip` prüft Grund (≥ 10 Zeichen) und Beleg-Datei (im Projekt, `N passed`/`OK`, kein failed/error; sha256 gespeichert) und gilt in `_validate_transition` als dritte Alternative zum RED-Nachweis; Code-Edits in phase6 brauchen weiter echtes RED. `step_override` wirkt in `next_step()` (Footer-Gate, Statuszeile), nur in seiner Phase, verfällt bei jedem Phasenwechsel.

## Modell-Zuweisungsstrategie

Jeder Agent und jede Phase verwendet gezielt das passende Modell:

| Model | Einsatz | Use Cases |
|-------|---------|-----------|
| **Haiku** | Schnell + guenstig fuer mechanische Aufgaben | Kontext laden (Explore), Scope-Reviews, Test-Running (test-runner), Bug-Intake |
| **Sonnet** | Qualitaet + Kosten-Balance fuer kreative/analytische Arbeit | Specs schreiben (spec-writer), Bug-Analyse (bug-investigator), Feature-Planung (feature-planner), Docs-Updates (docs-updater), Analysis-Challenger, Implementation-Validator, Auto-Fixes |
| **Opus** | Hoechste Qualitaet fuer Kern-Arbeit | Implementation (Hauptkontext), User-Interaktion, Synthese, User Story Discovery (`/83-user-story`, laeuft im Hauptkontext) |

**Dispatching-Muster:**
- **Parallel Explore (3x Haiku):** Schnelle Kontextsammlung in Analyse-Phasen
- **Write + Validate (Sonnet + Haiku):** Spec-Erstellung mit Qualitaetssicherung
- **Validation (schlank, ohne Teilagent, #795):** `workflow.py qa-stamp` meldet `QA_STAMP=ok|stale|none`; nur bei `stale`/`none` läuft `qa_gate.py --run` im Hauptkontext erneut. Umfang per `git diff --stat`, AC-Erfüllung gilt durch `adversary_dialog.py validate` als belegt. Vier Haiku-Agenten nur mit `validate: {agents: full}`. `workflow.py process-mode` meldet die Schalter `INTAKE_RULE=risk|score` (`intake.track_rule`) und `VALIDATE_AGENTS=slim|full` (`validate.agents`)
- **Auto-Fix (Sonnet nach Haiku):** Haiku findet Probleme, Sonnet behebt sie

Siehe `templates/agent_orchestration.md` fuer das vollstaendige Referenz-Template.

## Adversary System (v3.1 — 2-Rollen-Modell)

Das Adversary System implementiert ein **QA-Tester / Fixer Cycle** mit strukturiertem Dialog:

### Rollen
- **Fixer** (Hauptkontext/Opus): Implementiert Code, liefert Beweise
- **QA-Tester** (`implementation-validator` Agent/Sonnet): Versucht aktiv die Implementierung zu brechen

### Ablauf
```
phase6_implement → User-Freigabe ("go") → phase6b_adversary → Dialog → Verdict
                                                                         ↓
                                                              VERIFIED → phase7
                                                              BROKEN → zurueck zu phase6
                                                              AMBIGUOUS → User-Review
```

### Adversary Dialog (`adversary_dialog.py`)
- Parst Spec `## Expected Behavior` und/oder `## Acceptance Criteria` (`- **AC-N:** ...`, section-gebunden, additiv gemergt bei Koexistenz) → Checkliste
- Mindestens 2 Dialog-Runden bei hohem Risiko, 1 Runde bei niedrigem Risiko (Early-Agreement-Skepticism bleibt; Stufe aus der Dateiliste: `adversary_dialog.py risk`, #342)
- Strukturierte Findings mit Severity (CRITICAL/HIGH/MEDIUM/LOW) und Category
- Tri-State Verdict: **VERIFIED** / **BROKEN** / **AMBIGUOUS**
- Adversary-Limit (#578, #1081): nach VERIFIED keine weitere Runde (außer fälliger Nachprüfung nach neuem Hauptstand oder eigener Änderung); nach dem zweiten BROKEN genau eine enge Nachprüfung der behobenen Befunde, drittes BROKEN (oder ein anderes Urteil als BROKEN/VERIFIED nach zwei BROKEN) → Entscheidung des Leitstands, ohne Leitstand des PO. Mechanisch durchgesetzt von `agent_spawn_gate.py` über `adversary_results` (VERIFIED/AMBIGUOUS/BROKEN schreibt `qa_gate.py` intern über `workflow.record_verdict`, nur Läufe mit `--checklist`; die CLI `workflow.py set-verdict` nimmt nur BROKEN an, etwa für den Validate-Fix); Zusatzrunde darüber hinaus nur mit PO-„override“; keine Sitzung tippt `override`
- Rundenzähler (#794): `/50-implement` schreibt ein BROKEN des Prüf-Agenten sofort per `workflow.py set-verdict BROKEN:<Grund> --source adversary` in `adversary_results`, vor dem Fix, damit der Zähler jede Übergabe überlebt. Jeder Eintrag trägt die Spawn-Nummer aus `adversary_spawns`; schreibt `qa_gate.py --checklist` für denselben Prüflauf nochmals BROKEN, entsteht kein zweiter Eintrag. Bei genau zwei BROKEN und BROKEN als letztem Eintrag liefert `next_step()` in phase6_implement/phase6b_adversary (in phase7_validate, wenn zuvor ein VERIFIED vorlag) „Auto-Nachprüfung der behobenen Befunde“ (⏳, #1081), ab drei BROKEN den Schritt „Leitstand/PO-Entscheidung nach drittem BROKEN“ (Endzustand „❗ Du“, auch im Auto-Modus; `herdr_bridge.py` zeigt dabei kein Freigabewort). Nach fertiger Auslieferung (`ship_status: done`) entfällt dieser Schritt (#1038); ein Rücksprung in eine frühere Phase entfernt die Auslieferungsfelder, dann gilt er wieder
- Liegen gebliebene Stände (#1038): `workflow.py ship-sweep` (beim SessionStart losgelöst gestartet) archiviert nicht aktive Workflows in `phase7_validate` mit `ship_status: done`, wenn die jüngste Zeit aus `ship_at`/`last_updated`/`waiting_at` mindestens 24 h alt ist, kein lebender Sitzungs-Lock zu Name oder Issue besteht, das Issue geschlossen und der PR gemergt ist (bei unklarer Auskunft bleibt der Stand liegen). Ergebnis: Log `outcome: shipped-unverified`, Archiv ohne `phase8_complete`, Wartevermerk geleert. `endstate` schließt so nie ab

### Hooks
- `post_bash.py` erkennt Test-Framework-Output und vermerkt ihn nur als Hinweis `last_test_run` — es setzt kein Verdict (#253)
- `bash_gate.py` (bei `git commit`) und die Uebergaenge nach Phase 7 (`workflow.py phase phase7_validate`) und Phase 8 akzeptieren VERIFIED (bzw. AMBIGUOUS+Override) nur mit gueltigem, gestempeltem Dialog-Artefakt (`adversary_dialog.check_dialog_evidence`)
- Abdeckungsprüfung (#259): der Hash-Block muss jede Code-Datei der Änderungsmenge binden — beim Commit der entstehende Commit (teilweise gestagt blockt), beim Wechsel nach Phase 7 und in Phase 8 alles seit `base_commit` bzw. `merge-base(origin/main, HEAD)`; `adversary_dialog.py required-files` listet sie, Kill-Switch `adversary_coverage_gate.enabled`
- `qa_gate.py` validiert Test-Output + optional Adversary-Dialog-Checklist (`--checklist`); `--run` führt `qa_gate.test_command` selbst aus und schreibt den Stempel `qa_run_stamp`. Schalter `qa_gate.require_run` (Standard `false`, #404): an = Commit und Phase 8 nur mit grünem, zu Code und Testbefehl passendem Stempel (`workflow.qa_run_stamp_problem`), Datei-Modus abgeschaltet. Schalter `qa_gate.serial_run` (Standard `false`, #1033): an = `--run` belegt vor dem Testlauf die rechnerweite Volllauf-Sperre (`volllauf_sperre.py`, `fcntl.lockf`), der Wartegrund steht als `waiting_on` im Workflow, die Zeitgrenze beginnt erst mit dem Testlauf
- `post_bash.py` läuft auch unter `PostToolUseFailure` (Bash): ein roter Testlauf setzt `last_test_run` auf `failed` (#403)

### Fresh Eyes Inspector
`fresh-eyes-inspector.md` — Unabhaengiger UI-Beobachter der Screenshots OHNE Bug-Kontext bewertet. Ergaenzt den Adversary-Dialog um eine neutrale Perspektive.

## PO-Briefing-Gate (Freigabe Phase 3 → 4)

Die Freigabe (`approved`) verlangt ein **unabhängig erstelltes** Briefing: Der
`po-briefer`-Agent (Sonnet) liest nur Spec + Ursprungsanfrage — nicht den
Gesprächsverlauf des Orchestrators — und schreibt `docs/briefings/<workflow>.md`
mit vier Pflicht-Abschnitten (*Was gebaut wird*, *Definition of Done*,
*Wie geprüft wird*, *Kritische Anmerkungen*). Grund: Wer die Spec beauftragt hat,
darf nicht die Entscheidungsgrundlage für ihre Abnahme schreiben.

```bash
python3 .claude/hooks/workflow.py set-briefing docs/briefings/<workflow>.md
```

`set-briefing` bindet das Briefing per SHA-256 an die gelesene Spec-Fassung.
`workflow.py::_check_po_briefing` blockt die Transition nach `phase4_approved`,
`phase_listener.py` blockt die Freigabe-Phrase, wenn Briefing fehlt, unvollständig
ist, Platzhalter enthält oder die Spec danach geändert wurde. Kill-Switch:
`config.yaml` → `po_briefing_gate.enabled: false`; Fast Track ist per Default
ausgenommen (`skip_fast_track`).

Wirkt die Freigabe und besteht die Nachricht nur aus dem Freigabe-Wort, startet
`phase_listener.py` bei `CONTEXT_HANDOFF=on` selbst `workflow.py handoff --same --start`
und hält die Nachricht von der alten Sitzung fern (kein Cache-Neuaufbau nach langer
Pause, #835); jeder Fehlschlag fällt auf den bisherigen Weg zurück (fail-open).

## CI-Spec-Gate (serverseitig)

Lokale Hooks sind abschaltbar, umschreibbar und per Bash umgehbar — und
`.claude/workflows/` ist gitignored, der Workflow-State erreicht die CI nie.
`scripts/ci_spec_gate.py` prüft im Pull Request deshalb nur **committete**
Dateien: Spec zum Code-Change vorhanden und vollständig (Scope/DoD/AC-N/Test
Plan/ADR, keine Platzhalter), PO-Briefing vorhanden, vollständig und aktuell.
Die Aktualität hängt am `spec_sha256`-Stempel, den `set-briefing` in den
Briefing-Frontmatter schreibt.

Das Gate dupliziert keine Regeln: Es ruft `workflow.check_briefing_content`,
`workflow.check_spec_content`, `workflow.check_adr_content` und `hook_utils.extract_ac_entries` auf.
Dieselbe Spec-Prüfung läuft lokal schon bei der Freigabe (Kill-Switch gilt für beide).

- Einzelner PR raus: Commit-Trailer `Spec-Gate: skip <Grund>` (sichtbar in der Historie); im Direkt-Weg setzt ihn `scripts/ship.py` automatisch (#789)
- Projekt raus: `config.yaml` → `ci_spec_gate.enabled: false`
- `setup.py` installiert Script + `.github/workflows/spec-gate.yml` in Konsumenten-Projekte

## CI-Adversary-Gate (serverseitig, #325)

Der Adversary-Dialog (`implementation-validator`) ist lokal erzwungen, die CI
sah ihn bisher nicht. `scripts/ci_adversary_gate.py` prüft im Pull Request, dass
jede geänderte Code-Datei durch einen gültigen, **gestempelten** Adversary-Dialog
im PR gebunden ist. Der Stempel (`adversary_dialog.py`) enthält je Datei einen
Datei-Hash oder einen rebase-stabilen Änderungs-Fingerabdruck
(`change_fingerprint`, `fp`-Zeilen), sodass ein Rebase den Nachweis nicht
entwertet. Dazu verlangt das Commit-Gate 5c in `bash_gate.py`, dass der Dialog
versioniert (committet) ist; `ship.py` stagt ihn mit. Wird ein AMBIGUOUS-Verdict
per `workflow.py override-ambiguous` freigegeben, schreibt das den Abschnitt
`## Freigabe trotz AMBIGUOUS` in den Dialog (`append_ambiguous_release`).

CI-Nachweis ohne `override` (#444): In `phase6_implement`/`phase6b_adversary`
erlaubt 5c einen Commit ohne Verdict, wenn das Worktree-Wurzelverzeichnis auf
einem Ticket-Zweig steht (nicht `main`/`master`/Default-Branch aus
`refs/remotes/origin/HEAD`; detached HEAD oder fehlendes `origin/HEAD` blocken).
Im Gegenzug sperrt der Merge-Riegel 4d `gh pr merge` und `ship.py … --merge` in
Phase 6/6b/7 ohne VERIFIED. ACs mit Label `(nachgelagert)` gelten im Dialog-
Validator (lokal wie CI) offen als zulässig; Phase 8 blockt, bis
`workflow.py nachweis AC-<n> '<beleg>'` den Beleg eingetragen hat.

Ausnahmen: nur Doku geändert, Fast-Spec, Commit-Trailer
`Adversary-Gate: skip <Grund>`, `ci_adversary_gate.enabled: false`, oder
`mode: warn` (meldet, blockt nicht). Die Config wird vom **Basis-Stand** des PR
gelesen, nicht vom PR selbst, damit ein PR das Gate nicht per Config-Änderung
abschalten kann.

- `setup.py` installiert `.github/workflows/adversary-gate.yml` (Vorlage
  `templates/ci_adversary_gate.yml`) in Konsumenten-Projekte, Default `warn`;
  dieses Repo selbst läuft im Job `adversary-gate` in `ci.yml` mit `block`.
- `setup.py` ergänzt die `.gitignore`-Dreierregel, damit der Dialog nicht ignoriert wird.

## Stop Lock

Sofort-Pause fuer Claude:
- User sagt **"stop"/"stopp"/"anhalten"** → `phase_listener.py` setzt Stop-Lock und meldet Auslöser und Freigabewort
- Satzbau-Regel (#754): gesperrt wird nur, wenn ein Teilsatz der ersten oder letzten Zeile mit dem Stop-Wort beginnt, unverneint ist und keine Zusatzwörter hat (erster Teilsatz von Zeile 1: höchstens 2; Füllwörter wie "bitte", "jetzt" zählen nicht). Eingefügte Blöcke (`<pasted_content>`), Codeblöcke, `>`-Zeilen, Zitate und Klammern zählen nicht. Ein erkanntes, aber verworfenes Stop-Wort in Zeile 1 meldet ein Hinweis.
- Alle Edit/Write/Bash blockiert durch `edit_gate.py` / `bash_gate.py`
- User sagt **"resume"/"weiter"/"continue"/"weitermachen"/"fortfahren"** → Wieder freigegeben (gleiche Regel, nur Zeile 1; ein Halt in derselben Nachricht gewinnt)
- Keywords konfigurierbar via `openspec.yaml` → `stop_lock`

## Override Token

Einmal-Bypass fuer Gates:
- User sagt **"override"** → `phase_listener.py` erstellt Token
- `edit_gate.py` prueft Token und ueberspringt Phase-/TDD-Check
- Oeffnet NICHT den Spec-Freeze (#439): nach der Freigabe sind nur bewegliche Spec-Teile (Frontmatter, `- Test:`-Zeilen, Known Limitations, Implementation Details, Test Plan, Changelog, Approval) aenderbar; Freigegebenes nur per Ruecksprung nach `phase3_spec`
- Keywords konfigurierbar via `openspec.yaml` → `override_token`

## Kontext-Haushalt (Token)

Etwa 70–75 % des Wiederlesens entstehen in Schritten mit über 100.000 Token Kontext; ein Schritt mit 200k kostet rund das Fünffache eines Schritts mit 40k. Fünf Regeln, die Hooks und Befehle stützen:

1. **Früh schneiden (Schwelle 100k, nicht 200k):** `post_bash.py` misst die Kontextgröße aus dem Transcript (`.claude/context_usage/<session>.json`) und weist ab `context_budget.clear_threshold_tokens` darauf hin (einmal je Stufe, danach je 50k). `workflow.py context` meldet `CONTEXT_TOKENS=`, `CONTEXT_CUT=on|off` (Messfakt) und zuletzt `CONTEXT_STOP=on|off` (on nur bei CUT=on und Modus `manual`, #658/#662; im Auto-Modus setzt die Hauptsitzung die Kette selbst fort, Herdr tippt nichts); bei `CONTEXT_STOP=on` rufen die Phasen-Befehle den Folge-Skill nicht mehr selbst auf, sondern beenden den Turn mit Checkpoint und ❗Du-Zeile — Stand auf der Platte (Workflow-State, Commit, Issue), `/clear` gefahrlos. Auskunft, kein Gate; Kill-Switch `context_budget.enabled: false`.
2. **Nachschlagen abgeben:** „Wo wird X benutzt?“ geht an einen Explore-Teilagenten (Haiku), der nur die Antwort zurückgibt (`templates/agent_orchestration.md`, Nachschlage-Agent).
3. **Befehle bündeln:** `workflow.py batch a -- b -- c` führt mehrere Workflow-Aufrufe in einem Schritt aus (Stopp beim ersten Fehler, dessen Exit-Code); `workflow.py chain <skill>` ersetzt mehrere Einzelabfragen durch eine Zeile `CHAIN=call|stop|handoff|wait` (#740), die seit #774 als erste Ausgabezeile vor den Messzeilen steht (`… | head -N` schneidet sie nicht mehr ab); die Einblendung je Prompt ist entprellt (volle Regeln nur beim ersten Prompt einer Phase, danach nur die Kopfzeile; Messung: `scripts/hook_report.py`); `scripts/ship.py` erledigt pushen, PR anlegen, CI abwarten und optional mergen in einem Aufruf.
4. **Gezielt lesen:** Zeilenbereiche und gezielte Suchen statt ganzer Dateien; mehrere `grep`/`sed -n` zur selben Frage in einen Aufruf.
5. **Steuerungs-Overhead klein halten:** Statusabfragen nur, wenn die Antwort eine Entscheidung ändert; Zustandsänderungen per `batch` statt als Einzelaufrufe.

### Übergabe-Datei und frische Sitzung je Phasengrenze (#739)

- `core/hooks/handoff_file.py` schreibt bei jeder State-Speicherung (`workflow._save_active`, `phase_listener._save_workflow`) `<Haupt-Repo>/.claude/workflows/_handoff/<workflow>.md`: Ziel, Stand, Entscheidungen, offene Punkte, nächster Schritt, Dateien (repo-relativ); höchstens 60 Zeilen/4000 Bytes, älteste Notizen fallen zuerst weg. Nur bei geändertem Inhalt, atomar, fail-open (Warnung auf stderr). `complete` entfernt sie, seit #752 auch der Abbruch (`abandon`, `closed-elsewhere`); ein Fehler dabei hält den Befehl nicht an. Unversioniert und nur über `workflow.py` beschreibbar; eine `--same`-Nachfolgerin im selben Worktree sieht sie.
- `workflow.py note "<Text>" [--offen] [--datei pfad:von-bis]` füllt Entscheidungen, offene Punkte und Dateistellen (State-Feld `handoff_notes`); `workflow.py resume <N|name>` = `find` + `switch` + `status` + Inhalt der Datei; `phase` meldet `HANDOFF_FILE=`. `session_banner.py` bettet den Inhalt bei aktivem Workflow in den SessionStart-Kontext ein (alle Quellen, auch `clear`/`compact`).
- `workflow.py context` meldet `CONTEXT_HANDOFF=on` zusätzlich ohne Schwelle, wenn die eigene Messung seit Sitzungsstart um `autonomy.handoff_min_growth_tokens` (Default 20000; ein Sitzungsstart kostet 50–85k Grundlast) gewachsen ist und der Weg herdr (altes herdr oder neue Herdr-App, #1116) möglich ist. `autonomy.handoff_each_phase` mit einem YAML-Wahrheitswert falsch (`false`, `no`, `off`) stellt das Schwellen-Verhalten her. Ohne eigene Messung, ohne herdr bzw. Herdr-App und in der Cloud unverändert.
- Übergabe-Absicherung: Vermerk `handoff_same` mit Pane der Absenderin (`already` nur aus derselben Pane, #706); `STARTED=yes` erst nach `pane get <neu>` mit Exit 0 (#719); `handoff-cleanup` schließt mit belegter Übergabe (`handoff_same.pane`, `handed_over_panes`, auch im Archiv, Auftrag `handoff.pane`, Startumgebung der Nachfolgerin) bei jeder Endmarke, ohne Beleg nur bei ⏳ (#716, #706).
- Vorgängerin schließen (#706, PO-Vorgabe 2026-12-11): Schritt 1 jedes Startauftrags ist `workflow.py handoff --close-prev <pane>` (`CLOSED=yes` erst, wenn die Pane nachweislich weg ist; sonst `CLOSED=no` + `REASON=`, Exit 1). Daneben beobachtet der Läufer bis 12 h weiter, statt bei ❗, `blocked`, `working` oder nicht lesbarem Zustand aufzugeben; `working` und `blocked` werden nie geschlossen.
- Kein Doppelstart (#774): Der Vermerk `handoff_same` trägt zusätzlich die Ziel-Pane `to` der gestarteten Nachfolgerin; bei gleicher Phase und gleichem NEXT darf nur diese Pane erneut starten, jede andere (Absenderin, dritte Pane, keine Pane) bekommt `STARTED=already`. Altvermerke ohne `to` verhalten sich wie bisher. Steht die eigene Pane in `handed_over_panes`, hält `skill_gate.py` Phasen-Skills (`00-intake` bis `70-deploy`) und `bash_gate.py` die workflow-treibenden Aufrufe `workflow.py chain`, `handoff … --start` und `phase` an (Exit 2, Turn mit ⏳ beenden); lesende Befehle bleiben frei. Ohne herdr wirkungslos, bei kaputtem State fail-open.
- Einmal übergeben bleibt übergeben (#815): Steht die eigene Pane in `handed_over_panes`, liefert `handoff --same --start` `STARTED=already` ohne herdr-Start, unabhängig von Phase und Vermerk `handoff_same` (der beim Phasenwechsel verworfen wird, #700). Ausnahme: die gestartete Nachfolgerin (Pane = `handoff_same.to`) darf weiter übergeben (#774).
- Übergabe über Rechner (#766): Nach erfolgreichem Fernstart (`herdr --machine`, #585) startet `workflow.py handoff --start` auf dem Quell-Rechner den abgelösten Runner `herdr_bridge.py handoff-cleanup-self --machine <m> --successor <neu>` (Ausgabe `CLEANUP=self|no`). Er wartet wie `handoff-cleanup` auf Ruhe und belegte Übergabe (ohne Beleg Marke ⏳), bestätigt die Nachfolgerin per `--machine <m> pane get <neu>` und schließt dann den eigenen Arbeitsbereich (sonst Tab, sonst eigene Plan-Panes und Pane einzeln), nie fremde Panes; die eigene Auftragsdatei geht nur mit Vermerk `handoff` und nach erfolgreichem `workspace close`.
- Modell beim Intake (#782): `workflow.py model-switch [--start]` vergleicht das Ziel aus `autonomy.session_model` (`TARGET=`) mit dem Modell der laufenden Sitzung (`CURRENT=`, aus dem eigenen Transcript) und meldet `SWITCH=no|yes|hint`; bei `yes` mit `--start` frische Sitzung mit `--model <ziel>` im gleichen Worktree (wie `handoff --same --start`), bei `hint` nur ein Hinweissatz. `bash_gate.py` behandelt `model-switch --start` als Sitzungsstart, `session_singleton_guard.py` erlaubt den Aufruf im Haupt-Ordner. Fable wird nie als Sitzungsmodell gewählt. Details: `docs/modell-je-sitzung.md`.

## Plugin-Aktualisierung aller Sitzungen (#746): Ausnahme von „herdr tippt nie“

Grundsatz seit #662/#663: herdr tippt nie in eine laufende Sitzung. Einzige, vom PO vorgegebene Ausnahme ist `core/hooks/plugin_refresh.py` (nur Standardbibliothek, Exit immer 0):

- **Was:** `update` aktualisiert jede Installation des Plugins (`claude plugin marketplace update`, dann `claude plugin update … --scope <s> --json` je Projekt-Wurzel und Scope) und räumt Einträge gelöschter Projektordner aus `installed_plugins.json` (Sicherungskopie, nur wenn die Datei seit dem Lesen unverändert ist, Schalter `prune_stale`). `reload` sendet über die neue Herdr-App (`hc`, #1358) in ruhende Sitzungen genau einmal je (Pane, Prozess, Version) den Befehl `/reload-plugins --force`. `run` = `update` + `reload`, danach per ssh dasselbe (`run --local-only`) auf jedem verbundenen Rechner aus `hc machine ls` (Rechner ohne installiertes Plugin werden übersprungen).
- **Auslöser:** `scripts/ship.py` nach erfolgreichem Merge im Plugin-Repo; SessionStart höchstens alle `check_interval_minutes`; Stop, wenn noch Sitzungen offen sind (`pending`) und der letzte Lauf über 120 s zurückliegt. Sitzungen außerhalb von herdr bekommen bei UserPromptSubmit einmal je Version einen Hinweis.
- **Leitplanken:** Gesendet wird ausschließlich der Text `/reload-plugins --force`; nie in das eigene Terminal (`HC_TERMINAL_ID`); nur bei Status ruhend (idle/done) und nur, wenn die Eingabebox positiv als leer erkannt ist (zwischen den letzten zwei Linien genau eine Zeile, die mit `❯` beginnt und danach leer ist oder nur gedimmten Vorschlagstext enthält; Menüs, Rückfragen, getippter oder mehrzeiliger Text fallen durch). Status und Eingabebox werden direkt vor dem Senden erneut geprüft; im Zweifel wird nicht gesendet und bis `retry_minutes` (Default 30) jede Minute erneut versucht. Nur Sitzungen, deren Prozess vor Ankunft der neuen Version (+ 60 s) startete. Sperrdatei gegen parallele Läufe.
- **Belegte Sperre (#1358):** `run` und `update` hinterlassen dann einen Auftrag (`~/.claude/openspec/plugin_refresh.rerun`), den der laufende Lauf je Runde und am Ende übernimmt: neu installieren, bei Bedarf neu verteilen, volle Wiederholzeit. Verteilt wird `plugin_refresh.py` aus der höchsten installierten Version.
- **Protokoll (#1358):** `~/.claude/openspec/plugin_refresh.log` je Rechner (Start, Installieren, Verteilen, Senden, Sperre; höchstens rund 64 KB).
- **Schalter:** `plugin_refresh.enabled: false` in der Config oder Umgebungsvariable `OPENSPEC_PLUGIN_REFRESH=0` (Vorrang) schalten alles ab; ohne `claude`- bzw. `hc`-Programm geschieht still nichts.
- **Restrisiko „Tippen in derselben Sekunde“:** Beginnt jemand in dem Bruchteil einer Sekunde zwischen der letzten Prüfung und dem Senden zu tippen, vermischt sich der Text mit dem Befehl. Das Fenster ist kürzer als eine Sekunde und nicht ganz auszuschließen; der Befehl ist harmlos und lässt sich mit einer Eingabe korrigieren.

## Hook-Architektur (4 Kern-Gates + ergänzende Guards)

Registrierung zentral in `hooks/hooks.json` (Plugin-Modus) bzw. `.claude/settings.json` (Copy-Modus). Reihenfolge innerhalb eines Events entspricht der Listen-Reihenfolge in `hooks.json`.

**SessionStart:** `session_singleton_guard.py register` — legt Sitzungseintrag an → `session_banner.py` — zeigt Version, frischt markierte Kurzbefehle in `~/.claude/commands` auf, zieht den Haupt-Ordner über den gemeinsamen Kern `sync_folder` nach (#1069; inhaltsgleiche unversionierte Dateien legt er dabei nach `agentos-reste` beiseite, ein noch laufender Merge bleibt ohne Hinweis, #1121); Unerledigtes geht per `additionalContext` an Claude (#399) → `plugin_refresh.py hook` — startet gedrosselt die Plugin-Aktualisierung (#746) → `herdr_resume.py` — nur in der neuen Herdr-App: meldet, wie das Gespräch nach Absturz oder Neustart weitergeht; ebenso nach `EnterWorktree`/`ExitWorktree` (PostToolUse), denn `claude --resume` findet ein Gespräch nur in seinem Ordner. Ein schlafender Wächter-Prozess hält die Meldung gültig, wenn Claude als erstes Programm des Terminals per `kill -9` endet (#1113)

**PreToolUse, alle Tools:** `session_singleton_guard.py guard` — erzwingt Worktree-Pflicht (blockt Schreib-Tools im Haupt-Repo; je Projekt abschaltbar mit `worktree: required: false`, #1048; ausgenommen die Leitstand-Sitzung mit `agent_type` = exakter Name des Leitstand-Agenten (#1208) ohne `agent_id`, Heartbeat wird vorher geschrieben, #1236) → `secret_egress_guard.py` — blockt ausgeschriebene `.env`-Werte in JEDEM Tool-Input und, nur bei Bash, Umleitungsziele ausserhalb der Sicherheitszone (Issue #97/#237). Bewusst ohne Matcher: der Wert-Check gilt fuer alle Tools, nicht nur Bash.

**PreToolUse Edit|Write|MultiEdit** (in dieser Reihenfolge): `worktree_write_guard.py` → `claude_md_protection.py` → `edit_gate.py` → `tdd_enforcement.py` → `post_implementation_gate.py` → [module hooks]
  Intern (edit_gate.py, das Kern-Gate): Protected State → Spec-Freeze (Teil-Hash, #439) → Always-Allowed → Code-Check → Infra → Stop-Lock → Workflow → Phase → Override → TDD

**PreToolUse Bash:** `secrets_guard.py` → `bash_gate.py` → [module hooks]
  Intern (bash_gate.py, das Kern-Gate): Stop-Lock → Config-Schutz (Schreibzugriff auf wirksame Gate-Config, Ausweg "override") → Git Fast-Path → State-Integrity → Secrets → Commit-Gates

**PreToolUse Read:** `secrets_guard.py`

**PreToolUse Skill:** `skill_gate.py` — sperrt den Skill `70-deploy` ohne `deploy.autonomous: true` (fail-closed, #707); alle anderen Skills gehen durch.

**PreToolUse Agent|Task:** `agent_spawn_gate.py` — sperrt einen weiteren Start des `implementation-validator`, wenn der letzte `adversary_results`-Eintrag VERIFIED ist (ohne fällige Nachprüfung), drei BROKEN vorliegen oder auf zwei BROKEN ein Urteil folgt, das weder BROKEN noch VERIFIED ist (Exit 2, Entscheidung des Leitstands, ohne Leitstand des PO; Zusatzrunde nur mit PO-„override“, #1081); zählt jeden nicht gesperrten Start (`agent_spawns`, `adversary_spawns`). Fail-open bei jedem Fehler (#578).

**PostToolUse Bash:** `post_bash.py` → [module hooks]
  Intern: Test-Output-Detection → `last_test_run` (Hinweis, kein Verdict)

**PostToolUse Edit|Write|MultiEdit:** `edit_verify.py` — prueft, dass die Aenderung tatsaechlich auf Disk gelandet ist; protokolliert Aenderungen an einer freigegebenen Spec in `spec_post_approval_edits` (#439, fail-open)

**UserPromptSubmit:** `phase_listener.py` → `plugin_refresh.py hook` (Einmal-Hinweis auf neuere Plugin-Version außerhalb herdr, #746) → `dirigent_sitzung.py` (Lagebild für die Leitstand-Sitzung, #1097) → [module hooks]
  Intern: Override → Stop-Lock → Approval (inkl. ADR-Reflexions-Gate via `workflow.py::_check_adr`) → New-UI → GREEN

**Stop:** `footer_gate.py` — gleicht die ❗Du-Fusszeile gegen `workflow.expected_footer_command()` ab und blockt per Exit 2 (Korrektur im selben Turn), wenn der erwartete Befehl unter KEINEM Slash-Befehl der Zeile vorkommt. Fail-open ist die tragende Anforderung (laeuft bei jedem Turn-Ende in jedem Konsumenten-Projekt); Schleifenschutz ueber `.claude/footer_gate_state.json`. `workflow.py autoclear` gibt nur noch `AUTO_CLEAR=off` aus (alte Befehlstexte, #663). Danach `plugin_refresh.py hook`: startet bei offenen Sitzungen (`pending`) losgelöst `reload` (#746).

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

**Kein Hook — Registrierung je Issue:** `issue_claim.py` (#461), aufgerufen von `workflow.py start/switch/phase/abandon/ship-status/claim`: Eintrag als Kommentar am Issue, Doppelstart bricht ab (`--uebernehmen`), fail-open ohne Netz; aus mit `issue_claim.enabled: false` oder `OPENSPEC_ISSUE_CLAIM=0`. Ohne Workflow registriert auch `workflow.py nachweis <N>` (`nachweis.py`, #994, Stand je Sitzung in `.claude/nachweis/`, Freigabe mit `--fertig`); ein späteres `start` derselben Sitzung verwendet den Eintrag weiter.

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
| `core/agents/*.md` | Agent-Definitionen mit YAML-Frontmatter; `omitClaudeMd: true` (#831, #833) lässt die automatisch geladene CLAUDE.md weg; es tragen alle Core-Agenten außer `bug-investigator`, `feature-planner`, `spec-writer` (entwerfen Lösungen für Konsumentenprojekte und brauchen die Server-Konventionen der Nutzer-CLAUDE.md). Den Lese-Schritt „Projektregeln“ (`CLAUDE.md` und `CLAUDE.local.md`) haben alle außer `po-briefer`, `external-validator`, `fresh-eyes-inspector` und den Spec-Formprüfer (arbeiten absichtlich ohne Projektkontext); `developer-agent` und `implementation-validator` tragen zusätzlich den Abschnitt „Server-Konventionen“ (Heartbeat nach Erfolg, Mail über Resend, Secrets aus `/etc/henemm/secrets.env`, keine Secrets in Ausgaben; #841) |
| `core/commands/*.md` | Slash-Command-Definitionen — **Quelle** für `skills/` |
| `skills/*/SKILL.md` | Generiert (`python3 scripts/sync_skills.py`), nie direkt editieren; Drift blockt Release |
| `modules/<name>/` | Domain-Module mit eigener config.yaml |
| `templates/` | Wiederverwendbare Spec-Templates |

## Hook-Entwicklung

Checks, die zum Phase-/TDD-/Commit-Gate gehoeren, kommen IN die 4 Kern-Hooks (`edit_gate.py`, `bash_gate.py`, `post_bash.py`, `phase_listener.py`), nicht als separate Dateien. Ein eigenstaendiger neuer Hook (wie `secrets_guard.py`, `worktree_write_guard.py`) ist nur gerechtfertigt, wenn der Check ein eigenes Event/eigene Matcher-Kombination braucht oder unabhaengig von den Kern-Gates greifen muss (z.B. Session-/Worktree-Enforcement). Neue Hooks IMMER in `hooks/hooks.json` registrieren. Modul-spezifische Hooks werden via `modules/<name>/config.yaml` → `hooks:` registriert.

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
| `core/hooks/edit_gate.py` | Kern-Gate Edit/Write (Phase/TDD/LoC/Acceptance-Criteria) |
| `core/hooks/bash_gate.py` | Kern-Gate Bash (Stop-Lock/State-Integrity/Secrets/Commit-Gates) |
| `core/hooks/post_bash.py` | PostToolUse Bash (Testlauf-Hinweis `last_test_run`, kein Verdict) |
| `core/hooks/phase_listener.py` | UserPromptSubmit Listener (Approval/Stop-Lock/Override/ADR-Gate) |
| `core/hooks/footer_gate.py` | Stop-Hook: ❗Du-Fusszeile mechanisch gegen `expected_footer_command()` pruefen |
| `core/hooks/session_singleton_guard.py` | SessionStart/PreToolUse/SessionEnd: Worktree-Pflicht + Session-Register; CLI-Modus `claim --issue` |
| `core/hooks/worktree_write_guard.py` | PreToolUse Edit/Write: blockt Split-Brain-Schreibzugriff aufs Main-Repo |
| `core/hooks/claude_md_protection.py` | PreToolUse Edit/Write: schuetzt CLAUDE.md vor verbotenen Patterns/Aufblaehung |
| `core/hooks/tdd_enforcement.py` | PreToolUse Edit/Write: tiefe RED-Artefakt-Validierung |
| `core/hooks/post_implementation_gate.py` | PreToolUse Edit/Write: erzwingt User-Review nach Implementierung |
| `core/hooks/edit_verify.py` | PostToolUse Edit/Write: prueft Edit tatsaechlich auf Disk gelandet |
| `core/hooks/secrets_guard.py` | PreToolUse Bash+Read: blockt Zugriff auf .env/Credentials/Keys |
| `core/hooks/secret_egress_guard.py` | PreToolUse (alle Tools): blockt ausgeschriebene .env-WERTE im Tool-Input; bei Bash zusaetzlich Umleitungsziele ausserhalb der Sicherheitszone (Projekt, `extra_allowed_write_dirs`, eigenes Sitzungs-Scratchpad) |
| `core/hooks/skill_gate.py` | PreToolUse Skill: blockt Claudes Selbstaufruf von `70-deploy` ohne `deploy.autonomous: true` (#707) |
| `core/hooks/agent_spawn_gate.py` | PreToolUse Agent\|Task: Adversary-Limit (kein Prüf-Agent nach VERIFIED oder drei BROKEN, außer PO-„override“; enge Nachprüfung nach dem zweiten BROKEN, #1081), zählt Agent-Starts (#578) |
| `core/hooks/workflow.py` | Workflow State CLI (isolierte JSON-Files pro Workflow) |
| `core/hooks/qa_gate.py` | QA-Gate: Test-Output validieren oder per `--run` den konfigurierten Testbefehl (`qa_gate.test_command`) selbst ausfuehren, Verdict setzen |
| `core/hooks/volllauf_sperre.py` | Utility, KEIN Hook (#1033): rechnerweite Sperre (`fcntl.lockf`, nur Linux, fail-open), damit Testvolläufe nacheinander laufen; Anmeldung per `pytest_anmelden` oder `qa_gate.serial_run`, CLI `status` |
| `core/hooks/override_token.py` | Shared Override-Token Management (TTL, Multi-WF) |
| `core/hooks/migrate_state.py` | v2 → v3 State-Migration |
| `core/hooks/hook_utils.py` | Shared Bootstrap (Imports, Parsing, Exit-Helpers); `read_state_json` liest Workflow-State nur als eigene normale Datei (#416); `read_state_text`, `atomic_write_text`, `is_stop_locked` für die übrigen Zustandsdateien (#422) |
| `core/hooks/config_loader.py` | Config-Loader (YAML + Local Overrides) |
| `core/hooks/adversary_dialog.py` | Adversary Dialog System (Spec-Checkliste, Tri-State Verdict) |
| `core/hooks/evidence_gate.py` | Opt-in Evidence-Gate (`evidence_checks` in `config.yaml`): `phase8_complete` nur mit maschinell erzeugtem, zum Code passendem Simulator-Beleg; Beleg-Dateien per `edit_gate.py`/`bash_gate.py` schreibgesperrt (#447) |
| `core/hooks/precondition_origins.py` | Eigenstaendiges CLI-Werkzeug, KEIN Hook/Gate: sammelt per Regex Herkunft von Testvorbedingungen ein (Sprachprofile in `config.yaml`) |
| `core/hooks/issue_claim.py` | Utility, KEIN Hook: Registrierung je Issue per GitHub-Kommentar, Doppelstart-Abbruch, Freigabe bei Auslieferung/Abbruch (#461) |
| `core/hooks/herdr_bridge.py` | Utility, KEIN Hook: meldet Workflow-Stand display-only an die Herdr-Sidebar (#466), öffnet den Plan-Pane rechts (`workflow.py plan`, #476), schaltet vor einer Übergabe das Plugin im Zielordner per `settings.local.json` ein, falls dort nirgends entschieden (`ensure_plugin_enabled`, #728), startet die Folgesitzung auf Wunsch auf einem anderen Rechner (`start_session_remote`, herdr `--machine`, #585), fail-open, Kill-Switch `herdr.enabled` |
| `core/hooks/herdr_env.py` | Utility, KEIN Hook (#1114, Vertrag in #1112): einzige Stelle, die altes herdr (`HERDR_ENV=1`, gewinnt bei beiden) und neue Herdr-App (`HC_TERMINAL_ID`) unterscheidet (`umgebung()`, `hc_terminal()`, `hc_binary()`, `hc_socket_da()`). In der neuen App setzt `herdr_bridge.py` den Workflow-Stand per `hc label` als `openspec.ticket`, `.phase`, `.step`, `.next`, `.turn` (`du`, `claude`, `wartet`) am eigenen Terminal und entfernt alle fünf ohne laufenden Workflow; synchron mit höchstens 1 s, weil `hc label` keine Sequenznummer kennt. Plan-Fenster und Dirigent bleiben dort aus. Kill-Switch `herdr.enabled` gilt für beide |
| `core/hooks/herdr_app.py` | Utility, KEIN Hook (#1116): Übergabe in der neuen Herdr-App. `starten` legt per `herdr-app do space.new` einen eigenen Bereich mit dem ganzen Auftrag im Startbefehl an (bei gemeldetem Fehler Rückfall `hc run --bg --no-parent --keep` im eigenen Bereich, nach Zeitlimit keiner) und verlangt einen Startnachweis (höchstens 20 s); `zustand`, `ruht_abwarten`, `bildschirm`, `beenden` lesen und beenden per `hc`. Aufrufer ist nur `herdr_bridge.py`, dort liegen Bedingungen, Sperre und Belege für beide Umgebungen |
| `core/hooks/lage_uebersicht.py` | Utility, KEIN Hook (#765): Plan-Fenster-Übersicht für steuernde Sitzungen (kein aktiver Workflow, aber eigener Auftrag mit offenem Issue). `herdr_bridge.py plan-pane` öffnet bzw. behält dafür ein Fenster mit Token `workflow=Übersicht`; `workflow.py plan --watch` zeigt dann `uebersicht_text()`: je Aufgabe Rechner, Zustand (arbeitet / wartet auf dich / ruht) und Phase, offene ohne Sitzung rot, `erledigt: #N`, `<Rechner>: nicht erreichbar`. Quellen nur lesend: `herdr agent list` lokal und `--machine M agent list` je Eintrag in `herdr.plan_pane.machines`, `gh issue view` für Titel und Registrierungen (fail-open, 5 min Cache). `queue add` stößt das Fenster an. Abschalten über `herdr.plan_pane.enabled: false` |
| `core/hooks/dirigent_lagebild.py` | Modul des Dirigent-Dienstes, KEIN Hook (#1095): ordnet jeden Teil eines Vorhabens genau einem Zustand zu, schreibt `lagebild.json` (eine Quelle für Starts, `stand.json`, `dirigent.py lage` und Seitenleiste); siehe `docs/dirigent.md` |
| `core/hooks/leitstand_freigabe.py` | Hilfsmodul (#1368), kein eigener Hook: erkennt den Umschlag `<hc from="X">…</hc>`, prüft X auf die Labels `openspec.rolle` (Leitstand) und `openspec.projekt` (Repo-Name) (`hc get`, Maschinenliste, SSH-Ziele aus der Leitstand-Konfiguration in `~/.openspec/`, je Aufruf 4 s, gesamt 15 s) und meldet eine wartende Spec dem Leitstand (`hc send`). Genutzt von `phase_listener.py` (nur Spec-Freigabe, Freigeber im Protokoll: Leitstand) und `workflow.py` (`set-briefing`/`auto-approve` → `spec_leitstand`, Endzustand ⏳ „Leitstand gibt die Spec frei“) |
| `core/hooks/dirigent_sitzung.py` | Eigenständiger Hook (UserPromptSubmit, #1097): liefert der Leitstand-Sitzung (herdr-Bereich aus `auftraege.json`) das Lagebild ihrer Vorhaben, danach nur Änderungen; liest nur lokale Dateien des Dienstes, schreibt nur `gelesen/<session_id>.json`, immer Exit 0; siehe `docs/dirigent.md` |
| `core/hooks/dirigent_probe.py` | Modul des Dirigent-Dienstes, KEIN Hook (#1062): `dirigent.py probe <Repo> '#<Epic>'`, Probelauf ohne Wirkung (zeigt Aufgaben, erkannte Sitzungen, freie Plätze und geplante Aktionen; startet und schreibt nichts); siehe `docs/dirigent.md` |
| `core/hooks/dirigent_herdr.py` | Eigenständiges Programm, KEIN Hook (#1150): `dirigent_herdr.py <Repo> '#<Epic>'` arbeitet ein Epic als Terminal der neuen Herdr-App ab, ohne Sprachmodell, ein Platz je Epic; startet Claude-Sitzungen per `hc run --outlive-parent` (nur `start_befehl`), beendet eigene fertige Sitzungen (nur `fertig`), verweigert, wenn der alte Dirigent oder ein anderes Terminal das Epic führt; siehe `docs/dirigent.md` |
| `core/hooks/dirigent_meldung.py` | Gehört zu `dirigent_herdr.py` (#1151), KEIN Hook: Gründe für „Needs you“, Statusmeldung per OSC 7501 (nur bei Änderung, nur auf Terminal) und Eingabezeile |
| `core/hooks/herdr_resume.py` | Eigenständiger Hook (#1113): Fortsetzungsbefehl für die neue Herdr-App (OSC 7577), fail-open, Aufruf `waechter <pid>` nur intern |
| `core/hooks/plugin_refresh.py` | Eigenständiges Modul (#746, Unterbefehle `update`, `reload`, `run`, `hook`): aktualisiert nach jeder neuen Plugin-Version alle Installationen, räumt verwaiste Einträge auf, sendet ruhenden herdr-Sitzungen mit leerer Eingabezeile einmal `/reload-plugins --force`; Config `plugin_refresh`, Abschalter `OPENSPEC_PLUGIN_REFRESH=0`; siehe Abschnitt „Plugin-Aktualisierung aller Sitzungen“ |
| `core/agents/fresh-eyes-inspector.md` | Unabhaengiger UI-Beobachter ohne Bug-Kontext |
| `core/agents/po-briefer.md` | Unabhaengiges PO-Freigabe-Briefing (Spec vs. Ursprungsanfrage) |
| `scripts/dirigent-takt.sh` | Taktgeber des Dirigenten fuer Cron, KEIN Hook (#1082): eigener Checkout auf `origin/main`, je Lauf genau ein `dirigent.py run`, Sperre per `flock`, Erfolgsstempel und optionaler Heartbeat nur bei Erfolg; Einrichtung in `docs/dirigent.md` |
| `scripts/ci_spec_gate.py` | CI-Gate: prueft Spec + Briefing serverseitig im Pull Request |
| `scripts/ci_adversary_gate.py` | CI-Gate: prueft im Pull Request den gestempelten Adversary-Dialog je geaenderter Code-Datei (#325) |
| `scripts/sync_cloud_agents.py` | Erzeugt markierte Kopien `.claude/agents/` aus `core/agents` (Cloud ohne Plugin, #577); `--check` blockt Drift im Release-Check |
| `core/herdr-app/openspec-tickets/` | Mod für die neue Herdr-App (#1117): Ticket-Spalte rechts. `modell.js` ordnet und beschriftet (reine Funktionen, über `node` getestet), `main.js` zeichnet nur. Liest die Labels `openspec.*` live aus der App, schreibt nichts. `lagebild.js` (#1118): reine Funktionen ohne Import für den Abschnitt „Lagebild“ (Epic der fokussierten Sitzung, Meldungen, Zeilentexte, Laden ohne Überlappung mit 60 s Zeitablauf); `main.js` liest `lagebild.json` des Dirigenten per `readTextFile(pfad, {on})` vom in `installation.json` (`dirigent: {rechner, pfad}`) eingestellten Rechner |
| `scripts/herdr_app_leiste.py` | Eigenständiges Werkzeug, KEIN Hook (#1117): `einrichten`, `entfernen`, `status` der Ticket-Spalte. Leitet `layouts/openspec.json` aus dem `main.json` der App ab, kopiert den Mod nach `mods/openspec-tickets`, schaltet um; `--dirigent <Maschine>` stellt den Rechner des Lagebilds ein (#1118, ohne Option bleibt der frühere Wert, sonst der eigene Rechner); fasst `main.json`, `settings.json` und fremde Dateien nie an. Claude ruft es auf die Bitte „Richte die Ticket-Spalte in der Herdr-App ein“ bzw. „Entferne …“ auf: `python3 ${CLAUDE_PLUGIN_ROOT}/scripts/herdr_app_leiste.py einrichten` |
| `scripts/ship.py` | Eigenstaendiges Werkzeug, KEIN Hook: pushen, PR anlegen, CI abwarten, optional mergen in EINEM Aufruf (Kontext-Haushalt); `setup.py` kopiert es nach `.claude/scripts/` |
| `scripts/hook_report.py` | Eigenstaendiges Werkzeug, KEIN Hook (#740): misst die Einblendungen der Hooks je Prompt (Tabelle oder JSON) |
| `docs/befehle/<name>.md` | Begruendungen und Sonderfaelle, aus den gekuerzten `core/commands/*.md` ausgelagert (#740); der Befehlstext verweist darauf, der Wortlaut ist per Test abgesichert |

## Slash-Commands Übersicht

| Command | Phase | Beschreibung |
|---------|-------|--------------|
| `/00-intake` | - | Aufgaben-Klassifikation (Fast Track / voller Prozess) — immer der erste Schritt |
| `/01-feature` | - | Feature planen (startet feature-planner Agent, erstellt GitHub Issue) |
| `/10-context` | 1 | Relevanten Kontext sammeln |
| `/20-analyse` | 2 | Anforderungen analysieren |
| `/30-write-spec` | 3 | Spezifikation erstellen |
| `/40-tdd-red` | 5 | Failing Tests schreiben |
| `/50-implement` | 6 | Implementieren (Tests grün) |
| `/60-validate` | 7 | Validierung |
| `/70-deploy` | - | Deployment (projektspezifisches Template, muss angepasst werden) |
| `/80-workflow` | - | Workflows verwalten |
| `/81-add-artifact` | - | Test-Artefakte registrieren |
| `/82-test` | - | Tests ausführen (startet test-runner Agent) |
| `/83-user-story` | - | JTBD-basierte User Story Discovery |
| `/90-retro` | - | Abgeschlossenen (archivierten) Workflow analysieren (Phasenzeiten, Qualitätssignale) |
| `/99-reset` | - | Aktuellen Workflow abschließen/archivieren, neu starten |

## Langfassungen der Kernregeln

Die Kurzfassungen stehen in CLAUDE.md; hier der bisherige Wortlaut.

### Beim Bearbeiten des Frameworks

1. **Keine Breaking Changes** ohne Migration-Pfad
2. **Notizdatei** `changes/<Issue>-<kurzname>.md` bei jeder Änderung (Format `changes/README.md`, #1326)
3. **Versionsnummer** und CHANGELOG (`.claude-plugin/plugin.json`, `CHANGELOG.md`): setzt `release.yml` bei der Veröffentlichung, kein PR erhöht sie selbst (`docs/arbeitsweise.md`)
4. **Tests** für Hooks: Manuell in einem Test-Projekt validieren
5. **`core/hooks/` und `core/agents/` sind Infrastruktur**: Ohne laufenden Workflow ab phase6 verlangt `edit_gate.py` dafür einen Override-Token — der User tippt **"override"** (gilt 1 h, wird in `.claude/user_override_token.json` protokolliert). Mit Workflow ab phase6 entfällt er (#322); Phase-, TDD- und Adversary-Prüfung gelten stattdessen. Der Override öffnet nie den freigegebenen Teil einer Spec (#439). Niemals per Bash/`sed` am Gate vorbeischreiben: der Umweg ist kein Freibrief, sondern ein Fehler.

### Arbeitsanweisungen für Claude

Wenn du an diesem Framework arbeitest:

1. **Verstehe den Kontext**: Dies ist ein Meta-Projekt, Änderungen betreffen viele abhängige Projekte
2. **Teste Hooks**: Validiere Python-Hooks auf Syntax-Fehler vor Commit
3. **CHANGELOG**: Jede Änderung als Notizdatei unter `changes/` dokumentieren (#1326)
4. **Versionierung**: Semantische Versionierung (MAJOR.MINOR.PATCH)

#### Workflow-Isolation — häufiges Missverständnis

**Workflows blockieren sich gegenseitig NICHT.** Jeder Workflow läuft in einem eigenen Worktree und ist vollständig isoliert (bei `worktree: required: false` teilen sich Sitzungen im Hauptordner Arbeitsdateien und Git-Stand, siehe `docs/WORKFLOW_GUIDE.md`). Gates (Adversary-Verdict, Approval-Marker, Phase-Checks) gelten ausschließlich für den **eigenen aktiven Workflow** (`OPENSPEC_ACTIVE_WORKFLOW`).

Siehst du einen anderen Workflow in `phase6` oder `phase7_validate` — das ist nicht dein Problem. Committe nur dann nicht, wenn dein eigener Workflow ein Gate auslöst. Niemals einen Commit verweigern oder dem User Befehle zur manuellen Ausführung geben, weil ein *fremder* Workflow in einer bestimmten Phase steckt.

Bei Feature-Requests:
- Prüfe erst, ob das Feature in core/ oder als Modul gehört
- Core = universell für alle Projekte
- Module = domain-spezifisch

### Adversary-Limit — Begründung

**Begründung:** Der Agent-Kaskaden-Effekt (Developer → Adversary → Fix → Adversary → Fix → Adversary) hat in realen Sessions 177 Minuten und ~3M Output-Tokens verbraucht. Ein VERIFIED bedeutet, die Implementierung ist gut genug — weitere Runden sind Token-Verbrennung ohne Mehrwert.
