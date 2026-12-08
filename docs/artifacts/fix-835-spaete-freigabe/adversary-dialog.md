# Adversary Dialog — fix-835-spaete-freigabe
Spec: docs/specs/fast/fix-835-spaete-freigabe.md
Datum: 2026-12-08 16:44

## Checkliste
- [x] **AC-1:** Given phase3_spec, `CONTEXT_HANDOFF=on` / When der PO nur `approved` tippt und die Nachfolgerin startet / Then Hook-Ausgabe `decision: block`, Zustand phase4_approved.
- [x] **AC-2:** Given dieselbe Lage / When der PO `approved, aber …` tippt / Then kein Block, kein Handoff.
- [x] **AC-3:** Given `CONTEXT_HANDOFF=off` / When `approved` / Then kein Block, kein Handoff.
- [x] **AC-4:** Given `CONTEXT_HANDOFF=on` / When der Start der Nachfolgerin scheitert (`STARTED=no`) / Then kein Block.
- [x] **AC-5:** Given ein Sperrgrund (Briefing fehlt) / When `approved` / Then kein Handoff, Verhalten wie heute.
- [x] **AC-6:** Given eine Ausnahme im neuen Teil / When `approved` / Then kein Block (fail-open). (inkl. Hook-Zeitlimit nach Fix F002)

## Dialog

### Runde 1
**Adversary:** Logik-Prüfung von `_is_bare_phrase`, `_approval_handoff`, `_finish(block_reason)` und Einbindung in main(). Proben: `approved`, `Approved.`, `  approved!!  `, `spec ok`, `Spec OK.` -> True; `spec  ok` (Doppel-Leerzeichen), `approved, aber X`, `approved aber`, `approved?`, `approved 👍`, `ok approved`, leer, `...`, `approved\n\nNoch was` -> False (jeweils fail-safe: Nachricht geht durch). Aufruf nur bei `approval_took_effect and not budget_note and not block_note`, nach `_save_workflow` -> GREEN/andere Phasen unberührt. Ausgabe `{"decision":"block","reason":...}` entspricht dem dokumentierten UserPromptSubmit-Format (Prompt wird verworfen, reason dem Nutzer gezeigt; systemMessage ist zulässiges Gemeinfeld). Sitzungs-Id: nur `cmd_context` braucht sie (`read_context_usage`/`session_transcript_path`); `_cmd_handoff_same` bestimmt die eigene Sitzung über `HERDR_PANE_ID` (`_handoff_own_pane`), nicht über die Sitzungs-Id -> das Entfernen vor dem Handoff ist unschädlich. cwd: `_worktree_toplevel` per `git rev-parse` funktioniert auch aus Unterordnern. Kein Subprozess schreibt auf das geerbte stdout (alle capture/PIPE/DEVNULL). Testdatei: 6 passed.
**Implementierer:** (Kontext-isoliert, keine Rückfrage) Tests belegen AC-1..AC-6 mit gestubbtem Kontext/Handoff.

### Runde 2
**Adversary:** Gesamtsuite und Zeitbudget. (1) Gesamtsuite: 6 failed, 4902 passed. Alle 6 Fehler gehen auf den Versionssprung 4.48.10 zurück: die versionierten Alias-Dateien `.claude/commands/70-deploy.md`, `80-workflow.md`, `81-add-artifact.md`, `99-reset.md` tragen noch `spec 4.48.9` (Commit c61de4e enthält sie nicht, frühere Bumps wie 58df168 schon) -> F001. (2) Hook-Zeitlimit: `hooks/hooks.json` gibt phase_listener `"timeout": 5`. Der neue Pfad läuft synchron im Hook: `cmd_context` (gemessen 0,39 s) + `herdr_bridge.start_session` mit Einzel-Timeouts workspace create 5 s, pane run 5 s, Nachprüfung 0,3 s + pane get 5 s (Rückfälle Tab/Split weitere 5 s). Typisch ~1 s (Log 2026-12-07 06:02:21 -> 06:02:22), im Worst Case deutlich über 5 s. Bricht Claude Code den Hook nach `pane run`, aber vor dem Schreiben von `handoff_same`/`handed_over_panes` ab, läuft die Nachfolgerin bereits, die alte Sitzung bekommt `approved` (Zeitlimit = nicht blockierend), `chain` findet keinen Vermerk und startet eine zweite Nachfolgerin; `handoff-cleanup` schließt die alte nicht (`_hc_handed_over` verlangt den Vermerk) -> F002. Das widerspricht „jeder Fehler im neuen Teil: fail-open auf heutiges Verhalten“; heute läuft derselbe Start über `chain` im Bash-Werkzeug ohne 5-s-Grenze.
**Implementierer:** Fix-Runde: Rebase auf origin/main (4.48.10 dort durch #831 belegt), Version 4.48.11 in plugin.json, CLAUDE.md, README, skills/*, .claude/commands/* (setup.py --refresh-aliases); hooks/hooks.json phase_listener-Timeout 5 -> 30, Cloud-Hook-Kopie per sync_cloud_hooks.py nachgezogen; neuer Test test_phase_listener_timeout_covers_successor_start; phase_listener.py unverändert.

### Nachprüfung (Runde 2, nach Fix)
**Adversary:** F001: in .claude/commands/*.md und skills/*/SKILL.md kein 4.48.9/4.48.10 mehr; plugin.json 4.48.11. Eigene Gesamtsuite (-n 4): 4923 passed, 0 failed -> F001 behoben. F002: hooks/hooks.json:166 und die Cloud-Kopie (Zeile 175) stehen auf 30; Test sichert >= 30. Ungünstigster Erfolgsweg von start_session (workspace create 5 s Zeitlimit -> Tab 5 s -> Split 5 + pane run 5 + 0,3 + pane get 5) ≈ 25,3 s plus Kontextmessung 0,4 s -> unter 30 s. Rest-Risiko nur bei zusätzlich hängendem git rev-parse (Zeitlimit 10 s) gleichzeitig mit drei herdr-Zeitlimits: pathologisch, LOW, kein Befund. phase_listener.py gegenüber Runde 1 unverändert, Zeilennummern geprüft -> Bestätigungen AC-1..AC-6 gelten weiter.

## Findings (Runde 1, behoben)

Finding (behoben in Runde 2):
  ID: F001
  Severity: HIGH
  Category: regression
  Code reference: .claude-plugin/plugin.json:3
  Description: Version auf 4.48.10 erhöht, aber die versionierten Repo-Aliase .claude/commands/{70-deploy,80-workflow,81-add-artifact,99-reset}.md tragen noch "spec 4.48.9".
  Spec requirement: Test Plan / DoD — Gesamtsuite grün, bestehende Tests unverändert grün.
  Conflict: 6 Tests rot (test_cache_finder_562, test_alias_marker_position_251, test_deploy_selbst_707, test_commands_slim_740, test_repo_own_aliases_147, test_wortlaut_proben_817); CI würde rot.
  Remediation: python3 scripts/sync_skills.py && python3 setup.py . --refresh-aliases, die vier Alias-Dateien mit committen, Suite erneut laufen lassen.

Finding (behoben in Runde 2):
  ID: F002
  Severity: MEDIUM
  Category: edge_case
  Code reference: core/hooks/phase_listener.py:743
  Description: _approval_handoff startet die Nachfolgerin synchron im UserPromptSubmit-Hook, dessen Zeitlimit laut hooks/hooks.json:166 nur 5 s beträgt; die herdr-Aufrufe in start_session haben Einzel-Timeouts von je 5 s.
  Spec requirement: AC-6 / „Jeder Fehler im neuen Teil: fail-open auf das heutige Verhalten“.
  Conflict: Ein Abbruch durch das Hook-Zeitlimit zwischen pane run und dem Schreiben des Vermerks führt nicht zum heutigen Verhalten, sondern zu zwei Nachfolgerinnen im selben Worktree (chain in der alten Sitzung findet keinen Vermerk). Selten (typisch ~1 s), aber nicht ausgeschlossen.
  Remediation: Zeitlimit von phase_listener in hooks/hooks.json anheben (z. B. 30 s, wie post_bash) und/oder im Hook ein Gesamtbudget prüfen (Handoff nur, wenn verbleibende Zeit reicht); Test, der den Timeout-Wert für phase_listener >= Summe der start_session-Timeouts sichert.

## Confirmations

Confirmation:
  AC: AC-1
  Code reference: core/hooks/phase_listener.py:153
  Evidence: block_reason -> {"decision":"block","reason":...}, exit 0; Aufruf nach _save_workflow (Zeile 741ff.), STARTED=yes/already -> HANDOFF_BLOCK_REASON (Zeile 515). Test test_ac1 grün, Zustand phase4_approved.
  Status: CONFIRMED

Confirmation:
  AC: AC-2
  Code reference: core/hooks/phase_listener.py:485
  Evidence: _is_bare_phrase vergleicht die ganze Nachricht (nur Satzzeichen/Leerraum am Ende entfernt) mit einer Phrase; Zusatztext -> False -> kein Handoff. Proben siehe Runde 1; test_ac2 grün.
  Status: CONFIRMED

Confirmation:
  AC: AC-3
  Code reference: core/hooks/phase_listener.py:512
  Evidence: ohne Zeile CONTEXT_HANDOFF=on -> return None, _cmd_handoff_same wird nicht aufgerufen; test_ac3 grün (0 Handoff-Aufrufe).
  Status: CONFIRMED

Confirmation:
  AC: AC-4
  Code reference: core/hooks/phase_listener.py:515
  Evidence: nur STARTED=yes/already blockiert; STARTED=no -> None; test_ac4 grün.
  Status: CONFIRMED

Confirmation:
  AC: AC-5
  Code reference: core/hooks/phase_listener.py:634
  Evidence: Sperrgrund setzt block_note, approval_took_effect bleibt False -> Bedingung in Zeile 742 verhindert den Handoff; test_ac5 grün.
  Status: CONFIRMED

Confirmation:
  AC: AC-6
  Code reference: core/hooks/phase_listener.py:517
  Evidence: try/except Exception -> None; _captured fängt zusätzlich SystemExit; Umgebungsvariable wird im finally zurückgesetzt (Zeile 511). test_ac6 grün. Einschränkung: Abbruch durch Hook-Zeitlimit siehe F002.
  Status: CONFIRMED

Confirmation:
  AC: F001-Fix
  Code reference: .claude-plugin/plugin.json:3
  Evidence: Version 4.48.11, Aliase und Skills nachgezogen, Gesamtsuite 4923 passed.
  Status: CONFIRMED

Confirmation:
  AC: F002-Fix
  Code reference: hooks/hooks.json:166
  Evidence: phase_listener-Timeout 30 s (Cloud-Kopie ebenso) >= ungünstigster Startweg ≈ 25,3 s; Test test_phase_listener_timeout_covers_successor_start.
  Status: CONFIRMED

## Herkunft der Vorbedingungen

kein Sprachprofil konfiguriert (`precondition_origins.default_lang`)

## Verdict

═══════════════════════════════════════
VERDICT: VERIFIED
═══════════════════════════════════════
The implementation withstood adversary testing.
Tests: 4923 passed, 0 failed, 0 übersprungen
Edge cases: All checked; F001 (Alias-Drift) und F002 (Hook-Zeitlimit) behoben
Regressions: None found
Checklist: 6/6 points proven

## Geprüfte Dateien

- sha256:e6dc7d75a8c2221b72b6e598fe71ea466ffe75dbab3ee5360882a9bce6de334f  .claude-plugin/plugin.json
- sha256:4ca7d8ef7496885e5d03c5cbffd2f949683177fe2ee23e5b9aeb8acb488234d0  core/hooks/phase_listener.py
- sha256:588e245d6b222dd3ffb5bf03e72a95d04b4ecc0b9cf08d2d62e493247d90f83b  hooks/hooks.json

## Prüfbasis

- base: 27a94aee1dacfe741ded009adee66f959d6f9e9f
- blob:c22c89e49018c50641fb9462f131da98b8a92649  .claude-plugin/plugin.json
- blob:07d32d7de3134208084adc4e8140415dbf736cae  core/hooks/phase_listener.py
- blob:24d71926f4a730a62ab428bb2381a457d48c47dc  hooks/hooks.json
- fp:6292d3ac21c19f28027c5611479fb460b22833e1b1afacedde2303f7e5be014b  .claude-plugin/plugin.json
- fp:8017699b08d90c683b98607a135d757612135456f6b56baeb49e14a38b37a29e  core/hooks/phase_listener.py
- fp:694cf04923b4b88cc6edce98cbd50f04833d0c67c786bfb633f320f139af2ada  hooks/hooks.json

## Geprüfte Dateien

- sha256:e6dc7d75a8c2221b72b6e598fe71ea466ffe75dbab3ee5360882a9bce6de334f  .claude-plugin/plugin.json
- sha256:4ca7d8ef7496885e5d03c5cbffd2f949683177fe2ee23e5b9aeb8acb488234d0  core/hooks/phase_listener.py
- sha256:588e245d6b222dd3ffb5bf03e72a95d04b4ecc0b9cf08d2d62e493247d90f83b  hooks/hooks.json

## Prüfbasis

- base: 27a94aee1dacfe741ded009adee66f959d6f9e9f
- blob:c22c89e49018c50641fb9462f131da98b8a92649  .claude-plugin/plugin.json
- blob:07d32d7de3134208084adc4e8140415dbf736cae  core/hooks/phase_listener.py
- blob:24d71926f4a730a62ab428bb2381a457d48c47dc  hooks/hooks.json
- fp:6292d3ac21c19f28027c5611479fb460b22833e1b1afacedde2303f7e5be014b  .claude-plugin/plugin.json
- fp:8017699b08d90c683b98607a135d757612135456f6b56baeb49e14a38b37a29e  core/hooks/phase_listener.py
- fp:694cf04923b4b88cc6edce98cbd50f04833d0c67c786bfb633f320f139af2ada  hooks/hooks.json
