# Mini-Spec: ausgang-nichts-bauen-926 (Issue #926)

Wer erst in der Spec-Phase merkt, dass nichts zu bauen ist, hat heute keinen Ausgang:
`workflow.py no-build` ist ab `phase3_spec` gesperrt, `endstate` nennt weiter `/30-write-spec`,
`finish` scheitert an „No execution log“, und der angesagte Schritt `/99-reset` ist für Claude
nicht aufrufbar (`disable-model-invocation: true`). Dieses Issue öffnet den Ausgang für alle
Phasen vor der Implementierung und macht ihn für Claude ausführbar.

## Scope

- In: `no-build` in `phase3_spec`, `phase4_approved`, `phase5_tdd_red` (zusätzlich zu Phase 1/2);
  `next_step` wertet den Marker in denselben Phasen aus; `/99-reset` ist per Skill aufrufbar;
  Befehlstexte `10-context`, `20-analyse`, `30-write-spec` nennen den Ausgang; README und
  `80-workflow`/`cmd_abandon`-Docstring stimmen mit dem Verhalten überein.
- Out: Übergabe-Datei nach `abandon` (#752), `--help` führt `abandon` aus (#928),
  Ausgang ab `phase6_implement` (dort gilt der normale Abschluss; Code liegt vor).

## Was ändert sich

- `core/hooks/workflow.py`: `_NO_BUILD_PHASES` um `phase3_spec`, `phase4_approved`,
  `phase5_tdd_red` erweitert; Fehlermeldung in `cmd_no_build` nennt die Phasen aus der Konstante.
  `next_step` bleibt in der Reihenfolge (step_override vor no_build_reason).
- `core/commands/99-reset.md` → generiert `skills/99-reset/SKILL.md` mit
  `disable-model-invocation: false` (Frontmatter in der SKILL.md, `sync_skills.py` erhält es).
- `core/commands/10-context.md`, `20-analyse.md`, `30-write-spec.md`: je ein Satz
  „Nichts zu bauen: `workflow.py no-build --reason "…"` (nur bis phase5), dann `/99-reset`“;
  Skills per `sync_skills.py` neu erzeugt.
- `README.md` Z. 217 und Docstring `cmd_abandon`/`80-workflow.md`: Phasenangabe und
  „nie in phase6_implement“ an das tatsächliche Verhalten angeglichen.
- Test `tests/test_no_build_exit_424.py` AC-7: Sperre gilt jetzt ab `phase6_implement`
  (Gegenprobe: phase3_spec wird angenommen).

## Was darf sich nicht ändern

- `no-build` bleibt ab `phase6_implement` gesperrt; kein Gate wird gelockert.
- `abandon` archiviert weiter ohne Löschen; `finish` und `complete` unverändert.
- Mit gesetztem `step_override` bleibt dieser maßgeblich.

## Acceptance Criteria

- **AC-1:** `workflow.py no-build --reason x` wird in `phase1_context`, `phase2_analyse`,
  `phase3_spec`, `phase4_approved` und `phase5_tdd_red` angenommen (Exit 0, Feld gesetzt).
- **AC-2:** In `phase6_implement` und später endet `no-build` mit Exit 1 und setzt kein Feld.
- **AC-3:** Nach `no-build` in `phase3_spec` liefert `next_step`/`expected_footer_command`
  `/99-reset` statt `/30-write-spec`, und der Fußzeilen-Gate akzeptiert `❗ Du: /99-reset #<N>`.
- **AC-4:** `skills/99-reset/SKILL.md` trägt `disable-model-invocation: false`, und
  `sync_skills.py --check` meldet keine Drift.
- **AC-5:** `10-context`, `20-analyse` und `30-write-spec` (Quelle und Skill) enthalten
  den Hinweis auf `workflow.py no-build`; README nennt die erweiterten Phasen.
- **AC-6:** Der End-zu-End-Ablauf im Wegwerf-Projekt (`start fast-x --type feature-fast`,
  Wechsel nach `phase3_spec`, `no-build`, `abandon --reason`) archiviert den Workflow mit
  Status `abandoned` ohne Fehler.

## Test Plan

- Neue Tests in `tests/test_no_build_exit_424.py`: Phasen-Matrix (AC-1/AC-2), Fußzeile nach
  `no-build` in `phase3_spec` (AC-3), Frontmatter und Drift (AC-4), Befehlstext-Hinweise (AC-5).
- Wegwerf-Projekt-Lauf als Subprozess-Test (AC-6), hermetisch wie die bestehenden Tests.
- Zuerst rot (Sperre noch aktiv), dann grün; `pytest -n 4` über die Suite.

## Definition of Done

- Build/Tests grün, `sync_skills.py --check` ohne Drift, CHANGELOG-Eintrag und
  Versions-Bump (4.48.57) im selben PR, Issue #926 nach Veröffentlichung geschlossen.
