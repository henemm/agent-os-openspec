# Adversary Dialog — no-build-ausgang-926
Spec: docs/specs/feat-926-no-build-ausgang.md
Datum: 2026-12-15 16:30

## Checkliste
- [x] **Input:** `workflow.py no-build --reason "<Grund>"` in phase1..phase7 (inkl. 6b)
- [x] **Output:** Marker gesetzt; `next_step` = `/99-reset`; Fußzeile (⏳ im Auto-Modus, sonst ❗ Du) nennt `/99-reset #N`; `/99-reset` ruft `abandon` auf und archiviert mit Status `abandoned` und sichtbarem Grund, ohne Verdict.
- [x] **Side effects:** keine; kein Abschluss über `no-build` möglich, in `phase8_complete`/`phase0_idle` bleibt es gesperrt (Exit 1, Feld ungesetzt).
- [x] **AC-1:** Given ein Workflow in phase6_implement, phase6b_adversary oder phase7_validate / When `no-build --reason` ausgeführt wird / Then Exit 0, `no_build_reason` gesetzt und `next_step` liefert `/99-reset`.
- [x] **AC-2:** Given ein Workflow in phase8_complete oder phase0_idle / When `no-build --reason` ausgeführt wird / Then Exit 1 und `no_build_reason` bleibt ungesetzt.
- [x] **AC-3:** Given `no_build_reason` gesetzt in jeder Phase phase1..phase7 (inkl. 6b) / When die Fußzeile erzeugt wird / Then nennt sie `/99-reset #N` als Ausgang.
- [x] **AC-4:** Given `no_build_reason` gesetzt in jeder Phase phase1..phase7 / When `abandon --reason` läuft / Then wird der Workflow mit Status `abandoned` archiviert und der Grund bleibt lesbar.
- [x] **AC-5:** Given der skill_gate-Hook / When Claude `99-reset` aufruft (auch im Auto-Modus) / Then wird der Aufruf nicht gesperrt.
- [x] **AC-6:** Given die Doku in core/commands und docs/befehle / When nach `abandon` und `no-build` gesucht wird / Then sagt keine Stelle mehr „nur bis phase5", und 10-context, 20-analyse, 30-write-spec und fusszeile nennen `no-build`.

## Dialog

### Runde 1
**Adversary:** Reale Probe in Wegwerf-Projekt (phase6b, phase7): `no-build` Exit 0, Schritt /99-reset; `complete`/`finish` bleiben mit "No execution log" blockiert (kein Abschluss ueber no-build); `abandon` archiviert nach `_archive/`. Gezielte Tests (no_build_exit_424, no_build_ausgang_926, skills_sync, endstate_abgleich_927): 71 passed. Doku-Grep nach "nur bis phase5|nie ab phase6|bis phase5" in core, docs/befehle, README, skills, CLAUDE.md: 0 Treffer; no-build in 10-context/20-analyse/30-write-spec/fusszeile/README vorhanden.
**Implementierer:** (nicht beteiligt)

### Runde 2
**Adversary:** Gesamtlauf `pytest -n 4`: 5577 passed, 10 failed (5 eindeutige Tests, Rest verschachtelter Doppelzaehler von test_wortlaut_proben_817). Ursache: `.claude/commands/{70-deploy,80-workflow,81-add-artifact}.md` (im Repo getrackt) wurden nicht per `setup.py . --refresh-aliases` nachgezogen (core/commands/80-workflow.md geaendert, Versions-Bump); ausserdem `30-write-spec` 5016 Zeichen bei Budget 5000. Beides vom Commit 704d31ae verursacht (Alias-Dateien seit Basis unveraendert).
**Implementierer:** (nicht beteiligt)

## Findings

Finding:
  ID: F001
  Severity: HIGH
  Category: regression
  Code reference: core/hooks/workflow.py:191
  Description: Aenderung der Konstante/Doku fuehrt zu geaenderten core/commands (80-workflow, 99-reset) und Versions-Bump; die getrackten Repo-Aliase unter .claude/commands/ wurden nicht refreshed.
  Spec requirement: Definition of Done — Regressionslauf gruen
  Conflict: tests/test_repo_own_aliases_147.py, test_deploy_selbst_707.py::test_committed_alias_not_stale, test_commands_slim_740.py::test_skills_and_aliases_in_sync, test_wortlaut_proben_817.py::test_ac4_... schlagen fehl (stale: 70-deploy, 80-workflow, 81-add-artifact).
  Remediation: python3 scripts/sync_skills.py, dann python3 setup.py . --refresh-aliases, committen.

Finding:
  ID: F002
  Severity: MEDIUM
  Category: regression
  Code reference: core/hooks/workflow.py:5635
  Description: core/commands/30-write-spec.md wuchs durch den no-build-Zusatz auf 5016 Zeichen.
  Spec requirement: Definition of Done — Regressionslauf gruen
  Conflict: tests/test_commands_slim_740.py::test_each_command_within_budget: {'30-write-spec': (5016, 5000)}.
  Remediation: Zeile in 30-write-spec.md um >=16 Zeichen kuerzen (Skill neu syncen).

Confirmation:
  AC: AC-1
  Code reference: core/hooks/workflow.py:191
  Evidence: _NO_BUILD_PHASES enthaelt phase6/6b/7; reale Probe Exit 0, next_step /99-reset (Test 3 Faelle gruen).
  Status: CONFIRMED

Confirmation:
  AC: AC-2
  Code reference: core/hooks/workflow.py:5648
  Evidence: phase not in _NO_BUILD_PHASES -> Exit 1; Tests phase8/phase0 gruen.
  Status: CONFIRMED

Confirmation:
  AC: AC-3
  Code reference: core/hooks/workflow.py:326
  Evidence: next_step liefert /99-reset; footer_gate akzeptiert /99-reset #424 in allen 8 Phasen.
  Status: CONFIRMED

Confirmation:
  AC: AC-4
  Code reference: core/hooks/workflow.py:5551
  Evidence: abandon archiviert status abandoned + abandon_reason; reale Probe in 6b/7.
  Status: CONFIRMED

Confirmation:
  AC: AC-5
  Code reference: core/hooks/workflow.py:5632
  Evidence: test_skill_gate_laesst_99_reset_durch gruen (beide Namensformen).
  Status: CONFIRMED

Confirmation:
  AC: AC-6
  Code reference: core/hooks/workflow.py:5551
  Evidence: Grep ohne Treffer; test_doku_widerspruchsfrei gruen.
  Status: CONFIRMED

## Herkunft der Vorbedingungen

kein Sprachprofil konfiguriert (`precondition_origins.default_lang`).

### Runde 3 (Nachpruefung nach Fix von F001/F002)
**Adversary:** F001 und F002 behoben (Alias-Dateien und Kuerzung liegen als uncommittete Aenderungen im Worktree, nicht in HEAD 704d31ae; der Koordinator muss sie mitcommitten). Gezielte Tests (no_build x2, skills_sync, endstate_927, commands_slim_740, repo_own_aliases_147, deploy_selbst_707): 122 passed. Gesamtlauf `pytest -n 4 -q`: 5587 passed, 0 failed, 9 skipped. Reale Probe: no-build in phase6/6b/7 Exit 0 und Marker gesetzt; phase8_complete/phase0_idle Exit 1, Feld ungesetzt. Doku-Grep "nur bis phase5|nie ab phase6|bis phase5": 0 Treffer. F001/F002: RESOLVED.
**Implementierer:** (nicht beteiligt)

## Verdict

VERDICT: VERIFIED
Alle 9 Checklistenpunkte belegt (Code reference core/hooks/workflow.py:191, :326, :5648). Tests: 5587 passed, 0 failed, 9 uebersprungen. Regressionen: keine. Hinweis: Fix-Dateien muessen noch committet werden.

## Geprüfte Dateien

- sha256:7625806ca9aee7e90fc55b744ba46d685642a267f18bb54cd4bacf5f91015536  core/hooks/workflow.py

## Prüfbasis

- base: f1b1dc7f293a9920fbeba9c74a3088cf7bffdfda
- blob:6ef6f114e53cfc6f50ad2d380259b9308f633188  core/hooks/workflow.py
- fp:5ddfd7f9000682c6a827914e281633642cf7c53cbdd8e1baee0cc0defb3dd608  core/hooks/workflow.py

## Geprüfte Dateien

- sha256:ed3fac658d29383bfd1037aeca79f07bc6cfd4ce04958d22d1d1c7841ebac95d  core/hooks/workflow.py

## Prüfbasis

- base: 6ff633047aa1470729301ddb9db5b74521ebc204
- blob:736f64a07758eeeabe7166451d9949c54e964409  core/hooks/workflow.py
- fp:5ddfd7f9000682c6a827914e281633642cf7c53cbdd8e1baee0cc0defb3dd608  core/hooks/workflow.py
