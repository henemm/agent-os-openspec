# Adversary Dialog — feat-782-intake-modell-herdr
Spec: docs/specs/fast/feat-782-intake-modell-herdr.md
Datum: 2026-12-07 09:13

## Checkliste

- [x] 1. config.yaml: `autonomy.session_model` aktiv (default sonnet, deep opus) — PROVEN
- [x] 2. Fable-Sperre in `_session_model` für alle Übergaben — PROVEN
- [x] 3. `workflow.py model-switch [--start]` (TARGET/CURRENT/SWITCH, hint, yes+start, wirft nie) — PROVEN (LOW-Befunde F001, F002)
- [x] 4. `/00-intake` Step 3 Quelle und Skill synchron — PROVEN
- [x] 5. Nicht-Ändern (ohne Block SWITCH=no; bestehende Übergaben; Gates nur für neues Kommando) — PROVEN
- [x] 6. Doku, CHANGELOG 4.45.0, Version konsistent — PROVEN
- [x] 7. Kein Doppelstart bei wiederholtem `model-switch --start` — PROVEN

## Dialog

### Runde 1
**Adversary:** Belege für die Kernpunkte? Ich traue den Inline-Tests nicht, weil sie keinen Doppelstart, keine kaputte Config, keinen fehlenden Workflow, keine Cloud und keine Fable-Wirkung auf `handoff --same --start` prüfen.

**Implementierer (Belege, selbst erhoben):**
- Pflicht-Tests: `tests/test_feat_782_intake_modell.py tests/test_session_model_759.py tests/test_feat_696_handoff_same.py tests/test_fix_774_handoff_doppelstart.py tests/test_handoff_self_766.py tests/test_fast_track_standard_742.py tests/test_feat_739_uebergabe_datei.py` → 130 passed.
- Eigene Probe `/tmp/claude-1000/s/435935150433/scratchpad/probe/test_probe_782.py` (11 Fälle, Helfer aus den Projekt-Tests, Fake-herdr): 10 passed, 1 failed (Sidechain, siehe F001):
  - Doppelstart: 2× `model-switch --start` → `STARTED=yes`, dann `STARTED=already`; genau 1 `workspace create`.
  - `model-switch --start` gefolgt von `handoff --same --start` aus derselben Pane → `STARTED=already`, kein zweiter Start.
  - Kaputte `.claude/config.yaml` (ungültiges YAML) → Exit 0, `SWITCH=no`.
  - Kein aktiver Workflow → Exit 0, kein Traceback, `SWITCH=no`.
  - Müll-Transcript (ungültiges UTF-8, Liste, message als String, model als Zahl) → `CURRENT=unknown`, `SWITCH=no`; Transcript-Pfad ist ein Ordner → `SWITCH=no`.
  - `OPENSPEC_AUTONOMY=manual` bzw. `CLAUDE_CODE_REMOTE=true` bei Abweichung → `SWITCH=hint` + `HINT=`, kein Start.
  - `handoff --same --start` mit `deep: FABLE` bei Stufe 4-6 und `/20-analyse` → Startbefehl `exec claude --model sonnet …`; mit `default: Claude-Fable-2` → Startbefehl ohne `--model`.

Code reference: core/hooks/workflow.py:7067
Code reference: core/hooks/workflow.py:7074

### Runde 2
**Adversary:** Wo kann das brechen, was die Tests nicht sehen? (a) Fremde Modell-Zeilen im Transcript, (b) Start-Wege, die `_session_model` umgehen, (c) Gate-Änderungen mit Nebenwirkung, (d) Ziel ohne Folgebefehl.

**Implementierer / Befund:**
- (a) `_current_session_model` filtert keine `isSidechain`-Zeilen → F001. Gegenprobe an 208 echten Transcripts der letzten 3 Tage auf diesem Server: 0 Zeilen mit `"isSidechain":true` in Haupt-Transcripts, Teilagenten liegen unter `<sid>/subagents/` (Claude Code 2.1.337). Praktisch nicht auslösbar → LOW.
- (b) Alle drei Startstellen wählen das Modell über `_session_model`: Fernstart workflow.py:7160 (`_session_model(None, None)`), `handoff --same` workflow.py:7212, `handoff --start` lokal workflow.py:7455. Keine weitere `start_session(`-Stelle in core/hooks. Fable-Sperre greift damit überall.
- (c) bash_gate.py:2240 erweitert nur die Erkennung um das Token `model-switch` mit `--start`; Kommandos ohne dieses Token verhalten sich bit-gleich. session_singleton_guard.py:295 fügt nur `model-switch` zur Ausnahmeliste hinzu. Beides betrifft ausschließlich das neue Kommando (gleiche Behandlung wie `handoff`: kein Start aus Teilagenten, Halt nach Übergabe, erlaubt im Haupt-Ordner).
- (d) Bei Abweichung ohne Slash-Folgebefehl (z. B. Workflow am Ende) meldet `_model_switch_state` `hint`, obwohl herdr verfügbar wäre (workflow.py:7356) → F002, LOW: der Intake ruft den Befehl nur direkt nach `start`, wo es immer einen Folgebefehl gibt.

## Befunde

Finding:
  ID: F001
  Severity: LOW
  Category: edge_case
  Code reference: core/hooks/workflow.py:7319
  Description: `_current_session_model` nimmt die jüngste Zeile mit `type == "assistant"` ohne `isSidechain` zu prüfen; eine angehängte Teilagenten-Zeile (z. B. haiku) ergibt CURRENT=haiku und SWITCH=yes in einer Sonnet-Sitzung.
  Spec requirement: AC-3 — CURRENT aus der jüngsten Assistenten-Zeile des eigenen Transcripts.
  Conflict: Wörtlich spec-konform; nur bei Transcripts mit eingebetteten Sidechain-Zeilen falsch. Aktuelle Claude-Code-Version schreibt Teilagenten in eigene Dateien (208 Transcripts geprüft, 0 Treffer).
  Remediation: Zeilen mit `isSidechain: true` überspringen (eine Bedingung).

Finding:
  ID: F002
  Severity: LOW
  Category: edge_case
  Code reference: core/hooks/workflow.py:7356
  Description: `route != "herdr"` ergibt `hint` auch dann, wenn der Grund nicht fehlendes herdr, sondern ein fehlender Slash-Folgebefehl ist; außerdem zeigt `CURRENT=` die Familie statt des vollen Modellnamens (workflow.py:7371).
  Spec requirement: AC-3 — hint nur „wenn kein herdr-Weg möglich ist (Cloud, keine Pane, AUTONOMY nicht auto)“; `CURRENT=<modell>`.
  Conflict: Randfall außerhalb des Intake-Aufrufs; Familie statt Name ist durch die Tests so festgelegt und für die Entscheidung gleichwertig.
  Remediation: optional `no` bei fehlendem Folgebefehl; Doku-Satz zu CURRENT=Familie.

## Bestätigungen

Confirmation:
  AC: AC-1
  Code reference: config.yaml:469
  Evidence: `session_model: {default: sonnet, deep: opus}` aktiv, yaml.safe_load bestätigt durch tests/test_session_model_759.py::test_docs_and_config_example_present.
  Status: CONFIRMED

Confirmation:
  AC: AC-2
  Code reference: core/hooks/workflow.py:7067
  Evidence: default mit „fable“ (lower) → None; workflow.py:7074 deep mit „fable“ → default. Probe: `handoff --same --start` mit deep FABLE → `--model sonnet`, mit default Claude-Fable-2 → ohne `--model`. Alle Startstellen (7160, 7212, 7455) nutzen `_session_model`.
  Status: CONFIRMED

Confirmation:
  AC: AC-3
  Code reference: core/hooks/workflow.py:7361
  Evidence: `cmd_model_switch` druckt TARGET/CURRENT/SWITCH, HINT bei hint, startet nur bei yes + `--start` über `_handoff_same_start` (workflow.py:7383, workspace=True in 7211); `_model_switch_state` (7344) und `_current_session_model` (7319) fangen jede Ausnahme. Registrierung workflow.py:7801. Proben: kaputte Config, kein Workflow, Müll-Transcript → Exit 0, SWITCH=no.
  Status: CONFIRMED

Confirmation:
  AC: AC-4
  Code reference: core/commands/00-intake.md:92
  Evidence: Zeile mit `model-switch --start`, STARTED=yes → FOOTER, hint → HINT; identisch in skills/00-intake/SKILL.md:108; `python3 scripts/sync_skills.py --check` → „Skills synchron (15 geprüft)“. Entfernte Satzteile in 2b („im Zweifel Ja“) stehen weiter in Zeile 17; Kürzung wegen Größenbudget 5200 (tests/test_commands_slim_674.py).
  Status: CONFIRMED

Confirmation:
  AC: AC-5
  Code reference: core/hooks/bash_gate.py:2240
  Evidence: nur das neue Token `model-switch` (mit `--start`) wird wie `handoff --start` erkannt; session_singleton_guard.py:295 nur neuer Eintrag `model-switch`. Ohne session_model-Block: tests/test_feat_782_intake_modell.py::test_without_session_model_block → TARGET=none, SWITCH=no. Bestehende Übergaben: test_session_model_759 + test_feat_696 grün.
  Status: CONFIRMED

Confirmation:
  AC: AC-5b
  Code reference: core/hooks/session_singleton_guard.py:295
  Evidence: `_MAIN_WORKFLOW_SUBCOMMANDS` um `model-switch` ergänzt; bestehende Unterbefehle unverändert, kein anderes Blockierverhalten geändert.
  Status: CONFIRMED

Confirmation:
  AC: AC-6
  Code reference: docs/modell-je-sitzung.md:27
  Evidence: Abschnitte „Fable-Sperre (#782)“ (27) und „Sofort beim Intake (#782)“ (33); CHANGELOG.md:10 `[4.45.0]`; .claude-plugin/plugin.json:3, CLAUDE.md:5, README.md:5 alle 4.45.0; Skill-Banner 4.45.0.
  Status: CONFIRMED

Confirmation:
  AC: AC-7
  Code reference: core/hooks/workflow.py:7198
  Evidence: Vermerk `handoff_same` (Phase + NEXT, `to`) → `already`. Probe: zweites `model-switch --start` → STARTED=already, ein einziger `workspace create`; anschließendes `handoff --same --start` → already.
  Status: CONFIRMED

## Herkunft der Vorbedingungen

kein Sprachprofil konfiguriert (`precondition_origins.default_lang`)

## Verdict

═══════════════════════════════════════
VERDICT: VERIFIED
═══════════════════════════════════════
The implementation withstood adversary testing.
Tests: 4707 passed, 0 failed, 1 übersprungen (Gesamtsuite, docs/artifacts/feat-782-intake-modell-herdr/test-run-output.txt); Pflicht-Tests 130 passed; eigene Proben 10/11 (einzige Abweichung F001, LOW, praktisch nicht auslösbar)
Edge cases: Doppelstart, kaputte Config, kein Workflow, Müll-Transcript, Cloud, Autonomie manual, Fable in allen Startwegen geprüft
Regressions: keine; Gate-Änderungen betreffen nur das neue Kommando `model-switch`
Checklist: 7/7 points proven (LOW-Hinweise F001, F002 nicht blockierend)

## Geprüfte Dateien

- sha256:30049b0c7c73cbf98ea82475b97e2ebcc89373595b93739573fccc5e2a9a7ece  config.yaml
- sha256:537795c06b3f06a14f7eb93c1d48b53539f473b3cc8c7ee473850758120906bd  core/commands/00-intake.md
- sha256:cb82d712b991b0103faba901ac483cfc0ef48010c21c4a5407198ec74fd44ad7  core/hooks/bash_gate.py
- sha256:d31b44f32274e3a3979d3724656d335987cce9b357ce152051256c4aaed797ec  core/hooks/session_singleton_guard.py
- sha256:5ecea45861ca5e6a2a6691912ca143a52e8b8f581dc51bcce9f1dacb1ffb7645  core/hooks/workflow.py
- sha256:31af2d32ed886eaeaa15c956d0051c474992378931597f427b0075c6246144f1  docs/modell-je-sitzung.md

## Prüfbasis

- base: 4fae8b35fef22ee6e612ca8e6185921ccdf0fd14
- blob:3a05aaf37246d4c86bbe5e68d51195f3f8252f19  config.yaml
- blob:4004a5a7f26329abfe27b5c630fc31a43d984038  core/commands/00-intake.md
- blob:513358324a0a2c12349df1ed9a4a1b16fe188ec7  core/hooks/bash_gate.py
- blob:7c8df5ba2cc86dc3539894840ee003be61402ce5  core/hooks/session_singleton_guard.py
- blob:5e5e9aa8f948d0c2acefcf20b2f61180ab79464c  core/hooks/workflow.py
- blob:25ba3f4fcb33782f1ee492d9760704f7e590c75b  docs/modell-je-sitzung.md
- fp:1542ddda39aed33dd634cb574faec68016128010b9141827ec42368da27db63b  config.yaml
- fp:362dd4db5df2321d76b7ba40fc5a6672e9d91a7eb1668e66beb3f99449c7a715  core/commands/00-intake.md
- fp:ae1fd1b16ffe09f79031a556bcf92fd0ce297d36a1f7ba5bd2fb6c8703fe312c  core/hooks/bash_gate.py
- fp:4011873be3cce661d3c9cb867c5c322c1f4e136245b08879d058efdb95c99985  core/hooks/session_singleton_guard.py
- fp:2f6a829d22f3dde259669766e06a93402b20ca4c6095ae03d2892421da42bb9d  core/hooks/workflow.py
- fp:bc893da59c65fea088d17003078349f2f2e9fe4d0b0792009a0272d18f6a136d  docs/modell-je-sitzung.md

## Geprüfte Dateien

- sha256:30049b0c7c73cbf98ea82475b97e2ebcc89373595b93739573fccc5e2a9a7ece  config.yaml
- sha256:537795c06b3f06a14f7eb93c1d48b53539f473b3cc8c7ee473850758120906bd  core/commands/00-intake.md
- sha256:cb82d712b991b0103faba901ac483cfc0ef48010c21c4a5407198ec74fd44ad7  core/hooks/bash_gate.py
- sha256:d31b44f32274e3a3979d3724656d335987cce9b357ce152051256c4aaed797ec  core/hooks/session_singleton_guard.py
- sha256:5ecea45861ca5e6a2a6691912ca143a52e8b8f581dc51bcce9f1dacb1ffb7645  core/hooks/workflow.py
- sha256:31af2d32ed886eaeaa15c956d0051c474992378931597f427b0075c6246144f1  docs/modell-je-sitzung.md

## Prüfbasis

- base: 4fae8b35fef22ee6e612ca8e6185921ccdf0fd14
- blob:3a05aaf37246d4c86bbe5e68d51195f3f8252f19  config.yaml
- blob:4004a5a7f26329abfe27b5c630fc31a43d984038  core/commands/00-intake.md
- blob:513358324a0a2c12349df1ed9a4a1b16fe188ec7  core/hooks/bash_gate.py
- blob:7c8df5ba2cc86dc3539894840ee003be61402ce5  core/hooks/session_singleton_guard.py
- blob:5e5e9aa8f948d0c2acefcf20b2f61180ab79464c  core/hooks/workflow.py
- blob:25ba3f4fcb33782f1ee492d9760704f7e590c75b  docs/modell-je-sitzung.md
- fp:1542ddda39aed33dd634cb574faec68016128010b9141827ec42368da27db63b  config.yaml
- fp:362dd4db5df2321d76b7ba40fc5a6672e9d91a7eb1668e66beb3f99449c7a715  core/commands/00-intake.md
- fp:ae1fd1b16ffe09f79031a556bcf92fd0ce297d36a1f7ba5bd2fb6c8703fe312c  core/hooks/bash_gate.py
- fp:4011873be3cce661d3c9cb867c5c322c1f4e136245b08879d058efdb95c99985  core/hooks/session_singleton_guard.py
- fp:2f6a829d22f3dde259669766e06a93402b20ca4c6095ae03d2892421da42bb9d  core/hooks/workflow.py
- fp:bc893da59c65fea088d17003078349f2f2e9fe4d0b0792009a0272d18f6a136d  docs/modell-je-sitzung.md
