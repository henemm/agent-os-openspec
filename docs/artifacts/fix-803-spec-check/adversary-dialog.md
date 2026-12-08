# Adversary Dialog — fix-803-spec-check
Spec: docs/specs/fast/fix-803-spec-check.md
Datum: 2026-12-08

## Checkliste
1. `workflow.py spec-check`: ok/fail/Exit-Codes, fehlende Datei, ohne Argument -> spec_file, Randfälle
2. `check_spec_content`, Freigabe-Gate, CI-Spec-Gate, Briefing-Gate unverändert
3. /30-write-spec (core/commands, SKILL.md generiert, docs/befehle) ohne spec-validator, Schleife fail->beheben->erneut; po-briefer unverändert
4. core/agents/spec-validator.md bleibt, .claude/agents synchron
5. Testanpassungen schwächen keine Prüfung unberechtigt ab
6. Fast Track unverändert
(Spec „Was ändert sich“ zusätzlich: CHANGELOG, Versionsnummer)

## Dialog

### Runde 1
**Adversary:** Diff-Basis? Der Diff gegen origin/main zeigt 42 Dateien, auch fremde (validate-doppelarbeit, 60-validate).
**Implementierer (Beleg):** Basis ist base_commit 7aad62d (= HEAD); origin/main ist inzwischen auf 6d94cee weiter (#807). Diff gegen HEAD: 12 Dateien, nur #803-bezogen. Die übrigen 30 Dateien sind Fortschritt auf main, nicht Teil dieses Fixes (vor dem Ausliefern auf main nachziehen).

**Adversary:** spec-check-Randfälle (Punkt 1), selbst ausgeführt im Worktree:
- leere Datei -> `SPEC_CHECK=fail` + 4 Befundzeilen, exit 1
- Verzeichnis statt Datei -> `SPEC_CHECK=fail`, `- Spec nicht lesbar: …`, exit 1 (IsADirectoryError von `except Exception` gefangen)
- Binärdatei (kein UTF-8) -> `fail`, „nicht lesbar“, exit 1 (UnicodeDecodeError gefangen, kein Traceback)
- fehlende Datei, absoluter Pfad -> `fail`, exit 1
- absoluter Pfad auf existierende Spec -> funktioniert (`Path / absolut` = absolut, core/hooks/workflow.py:103)
- ohne Argument -> nimmt spec_file des aktiven Workflows (hier die Fast-Spec), exit 1
- leeres Argument `""` -> fällt wie „ohne Argument“ auf spec_file zurück (F003)
- kein aktiver Workflow: `_read_active` beendet per sys.exit; `except SystemExit` (core/hooks/workflow.py:4662) fängt das, Ausgabe `SPEC_CHECK=fail` + Grund, exit 1 (per Code-Lesen; ein Probe-Projekt mit eigenem Workflow-State wurde vom Hook zu Recht blockiert)
- Worktree vs. Hauptrepo: `_worktree_first_path` (core/hooks/workflow.py:102) = dieselbe Auflösung wie `_read_spec_content` des Freigabe-Gates (core/hooks/workflow.py:2816).
**Implementierer:** tests/test_spec_check_803.py deckt ok, fehlender Test Plan, Platzhalter, fehlende Datei, ohne Argument (fail->ok) ab: 6/6 grün.

### Runde 2
**Adversary:** „Dieselbe Regel wie Freigabe-Gate“ — stimmt das wörtlich?
**Implementierer (Beleg):** `_check_spec_content` (core/hooks/workflow.py:3207) respektiert Kill-Switch `ci_spec_gate.enabled: false`, behandelt den ADR-Befund je nach adr_gate und prüft nur Pfade, die die CI prüft (`_ci_checked_spec_rel`, nicht docs/specs/fast/). `cmd_spec_check` ruft dagegen `check_spec_content` roh auf (core/hooks/workflow.py:4673). Folge: in Projekten mit abgeschaltetem Spec-Gate meldet spec-check weiter `fail`, und Fast-Specs fallen immer durch (hier selbst gesehen). Kein Rückschritt gegenüber dem alten Haiku-Validator (der prüfte dieselben Pflicht-Abschnitte inkl. ADR unabhängig von Config); Fast Track ruft Step 3 nicht auf -> F002 LOW.

**Adversary:** Gates unverändert (Punkt 2)?
**Beleg:** Diff gegen HEAD für .github, scripts, hook_utils.py, phase_listener.py, edit_gate.py, bash_gate.py, core/agents/po-briefer.md: leer. Im workflow.py-Diff nur neue Funktion `cmd_spec_check` + COMMANDS-Eintrag (core/hooks/workflow.py:7940); `check_spec_content` (3138), `_check_spec_content` (3207) unberührt.

**Adversary:** Befehlstexte (Punkt 3)?
**Beleg:** core/commands/30-write-spec.md:35-39: Step 3 = `workflow.py spec-check`, Schleife bis ok, Fallback-Zeile für spec-validator entfernt; Step 3b (po-briefer) unverändert, nur Kontextzeilen im Diff. `sync_skills.py --check`: „Skills synchron (15 geprüft)“; SKILL.md nutzt `$WF spec-check`. docs/befehle/30-write-spec.md beide Stellen (Step 3 + Sonderfall-Abschnitt) umgestellt. Suche nach `spec-validator` in core/commands, skills, scripts, hooks: nur Begründungstext in docs/befehle.

**Adversary:** Agent bleibt (Punkt 4)?
**Beleg:** core/agents/spec-validator.md nur um Hinweiszeile ergänzt; `sync_cloud_agents.py --check`: „Cloud-Agenten synchron mit core/agents (14 Agenten)“.

**Adversary:** Testabschwächung (Punkt 5)?
**Beleg:**
- test_exceptions_justified: früher Ersatz gesucht in `current[befehl][art]`; jetzt in `current[befehl]["workflow"]`. Für alle 12 bestehenden Ausnahmen ist art == "workflow" -> identische Prüfung. Für die neue agent-Ausnahme wird geprüft, dass `spec-check` tatsächlich als workflow.py-Unterkommando im Befehlstext steht und in `workflow.COMMANDS` existiert. Keine Abschwächung; Baseline-Fixture unverändert.
- test_foreground_checkers_83: Eintrag für spec-validator entfernt, weil der Aufruf nicht mehr existiert; abgelöst durch test_spec_check_803::test_command_text_uses_spec_check_not_agent (Negativprüfung). Berechtigt.
- test_cloud_agents_577: COMMAND_AGENTS ohne spec-validator — konsistent mit Spec.
- test_commands_slim_740: verschobener Satz ersetzt durch neuen Wortlaut, der in docs/befehle steht. Berechtigt.

**Adversary:** Fast Track (Punkt 6)?
**Beleg:** Fast-Track-Absatz in core/commands/30-write-spec.md:9-13 und docs/befehle unverändert („Kein Sonnet-Agent, kein Haiku-Validator“), kein spec-check-Aufruf dort.

**Adversary:** Spec-Punkt „CHANGELOG, Versionsnummer“?
**Beleg:** Nicht erledigt: CHANGELOG `[Unreleased]` leer, plugin.json 4.46.6 unverändert -> F001.

**Tests:** Gezielt 48 passed (test_spec_check_803, test_ablauf_paritaet_740, test_foreground_checkers_83, test_cloud_agents_577, test_commands_slim_740, test_spec_content_gate_521). Volle Suite: 4780 passed, 1 skipped, 0 failed (docs/artifacts/fix-803-spec-check/test-run-output.txt; qa_gate --run verweigert mangels qa_gate.test_command, Suite deshalb direkt gelaufen).

## Findings

Finding:
  ID: F001
  Severity: MEDIUM
  Category: spec_violation
  Code reference: core/hooks/workflow.py:4650
  Description: Funktion ist da, aber CHANGELOG.md hat keinen #803-Eintrag und .claude-plugin/plugin.json steht weiter auf 4.46.6.
  Spec requirement: „Was ändert sich“ — „CHANGELOG, Versionsnummer.“
  Conflict: Spec-Punkt offen.
  Remediation: Vor dem Ausliefern, nach dem Nachziehen von origin/main (6d94cee), CHANGELOG-Eintrag + Patch-Bump ergänzen.

Finding:
  ID: F002
  Severity: LOW
  Category: edge_case
  Code reference: core/hooks/workflow.py:4673
  Description: cmd_spec_check ruft check_spec_content roh auf; anders als das Freigabe-Gate (_check_spec_content, core/hooks/workflow.py:3207) ohne Kill-Switch ci_spec_gate.enabled, ohne adr_gate-Behandlung und ohne CI-Pfadfilter (Fast-Specs fallen immer durch).
  Spec requirement: „dieselbe Regel wie CI-Spec-Gate und Freigabe-Gate“
  Conflict: Regel identisch, Anwendungsbereich nicht. In Projekten mit abgeschaltetem Spec-Gate fordert Step 3 Korrekturen, die die Freigabe nicht verlangt. Kein Rückschritt gegenüber dem alten Validator.
  Remediation: Optional Kill-Switch beachten (SPEC_CHECK=ok mit Hinweis) oder Doku präzisieren.

Finding:
  ID: F003
  Severity: LOW
  Category: edge_case
  Code reference: core/hooks/workflow.py:4657
  Description: `spec-check ""` (z. B. leere Shell-Variable) prüft stillschweigend die spec_file des aktiven Workflows statt zu melden, dass der Pfad leer ist.
  Spec requirement: „Ohne Pfad: spec_file des aktiven Workflows“
  Conflict: Vertretbar als „ohne Pfad“, aber überraschend.
  Remediation: Optional; keine Pflicht.

## Confirmations

Confirmation:
  AC: 1 (spec-check ok/fail/Exit/fehlend/ohne Argument)
  Code reference: core/hooks/workflow.py:4650
  Evidence: Ausgaben und Exit-Codes selbst geprüft (leer, Verzeichnis, Binär, fehlend, absolut, ohne Argument); 6 Tests grün.
  Status: CONFIRMED

Confirmation:
  AC: 2 (Gates unverändert)
  Code reference: core/hooks/workflow.py:3138
  Evidence: check_spec_content/_check_spec_content nicht im Diff; scripts/, .github, phase_listener, po-briefer unverändert.
  Status: CONFIRMED

Confirmation:
  AC: 3 (/30-write-spec ohne spec-validator, Schleife, po-briefer unverändert)
  Code reference: core/hooks/workflow.py:7940
  Evidence: COMMANDS-Eintrag spec-check; core/commands/30-write-spec.md Step 3 umgestellt, SKILL.md synchron, docs/befehle beide Stellen.
  Status: CONFIRMED

Confirmation:
  AC: 4 (Agent bleibt, Generat synchron)
  Code reference: core/hooks/workflow.py:4651
  Evidence: core/agents/spec-validator.md vorhanden; sync_cloud_agents --check grün.
  Status: CONFIRMED

Confirmation:
  AC: 5 (keine unberechtigte Testabschwächung)
  Code reference: core/hooks/workflow.py:7940
  Evidence: test_exceptions_justified für art=workflow semantisch identisch, neue Ausnahme gegen COMMANDS geprüft.
  Status: CONFIRMED

Confirmation:
  AC: 6 (Fast Track unverändert)
  Code reference: core/hooks/workflow.py:3202
  Evidence: Fast-Track-Abschnitt unverändert, kein spec-check-Aufruf; CI-Pfadfilter für docs/specs/fast/ unberührt.
  Status: CONFIRMED

## Herkunft der Vorbedingungen

kein Sprachprofil konfiguriert (`precondition_origins.default_lang`)

## Verdict

Tests: 4780 passed, 0 failed, 1 übersprungen
Checkliste: 6/6 Punkte belegt; Spec-Punkt CHANGELOG/Version offen (F001, vor Auslieferung nachziehen)

VERDICT: VERIFIED

## Geprüfte Dateien

- sha256:1fa0c104248008de98d4cadbc5e7bc3969393fc289863ad5d3a12dc85abf85d8  core/hooks/workflow.py

## Prüfbasis

- base: 7aad62dd689aef7b6d22873be8bf6b322bf437c9
- blob:9a16b045403c867d558c1bec63acf9f2c252bead  core/hooks/workflow.py
- fp:c2966d42d36f7288b7c6b6e8214d596210aa063247bc6ed7c9e2897a678da6b6  core/hooks/workflow.py

## Geprüfte Dateien

- sha256:1fa0c104248008de98d4cadbc5e7bc3969393fc289863ad5d3a12dc85abf85d8  core/hooks/workflow.py

## Prüfbasis

- base: 7aad62dd689aef7b6d22873be8bf6b322bf437c9
- blob:9a16b045403c867d558c1bec63acf9f2c252bead  core/hooks/workflow.py
- fp:c2966d42d36f7288b7c6b6e8214d596210aa063247bc6ed7c9e2897a678da6b6  core/hooks/workflow.py
