# Kontext: Weg „Direkt“ für Kleinstaufgaben (#781, Epic #734)

## Anfrage
Henning (2026-12-07): „Flexibilität wäre noch wichtig, dass kleine Aufgaben nicht mit einem großen Workflow umgesetzt werden.“
Dritter Weg „Direkt“ neben Fast Track (`feature-fast`) und vollem Prozess (`feature`): eine Sitzung, Änderung → Tests → PR/CI/Merge/Version,
ohne Spec, Briefing, Freigabe, RED-Artefakt, Adversary, Übergaben. Leitplanken (Secrets, Hauptstand/Rebase, Datenverlust, Stop-Lock) bleiben.
Hochstufen auf Fast Track ohne Arbeitsverlust. Token-Report zeigt den Weg je Issue.

## Betroffene Stellen
**Typ-Definition (core/hooks/workflow.py)**
- `PHASES` :117-160 (keine Sequenz je Typ, nur `if type == feature-fast`-Zweige).
- `cmd_start` :3714-3790, Typprüfung `("feature","feature-fast")` :3753, Fast-Setup :3771/:3787, `bug` abgelehnt :3749.
- `set-field workflow_type` :4367-4385 (Herabstufen auf fast ab phase4 verboten) → Ort für Hochstufen direct → feature-fast.
- `_validate_transition` :3262-3290, `_check_po_briefing` :3028-3060 (Skip für fast :3059).
- `next_step` :306/:328, `PLAN_STEPS_FAST` :777/:1118, Zeit-Defaults :869, Status-Anzeige :6086, Phase-Pfad :5994, `cmd_chain` :6522.

**Gates**
- `edit_gate.py`: Spec-Freeze :1069-1080 (nur ab phase4; ohne Spec wirkungslos), RED-Pflicht :1167-1182 (`fast_track.require_tdd`).
- `bash_gate.py`: QA-Lauf-Stempel :1859-1875, Merge-Riegel #444 :2204-2226 (Fast frei :2211), Adversary-Verdikt vor Commit :2580-2601 (Fast frei),
  Rebase-Gate :2567 (bleibt).
- `adversary_dialog.py` :1083 `_FAST_TRACK_TYPES`, :1174.
- `post_bash.py`, `phase_listener.py`: typunabhängig (Stop-Lock :380-462 bleibt automatisch).

**Befehlstexte**: `core/commands/00-intake.md` :7-25 Scoring/Track-Regel, :53 Vorschlag, :77-83 Start; `30-write-spec.md` :9; `skills/` per `scripts/sync_skills.py`.

**Token-Report**: `scripts/token_report.py` (collect_issues :265, report :353) — kennt `workflow_type` nicht; Zuordnung je Issue über Marker (#738/#745).

## Ähnliche Lösung
Fast Track (#254, #742) ist das Muster: Typ in `cmd_start`, gezielte Skip-Zweige in Gates mit `is_fast`. „Direkt“ = weitere Stufe dieses Musters.

## Tests
Flach in `tests/`. Wichtig: `test_intake_two_tracks_254.py` (prüft genau zwei Start-Typen → anzupassen), `test_fast_track_standard_742.py`,
`test_set_field_gate_keys_379.py`, `test_ci_nachweis_444.py`, `test_qa_run_require_404.py`, `test_adversary_coverage_gate_259.py`,
`test_po_briefing_gate.py`, `test_token_report.py`.

## Risiken
- Gate-Logik wird gelockert → Sicherheitsfrage Ja → voller Prozess für dieses Issue.
- Scoping-Limit (4–5 Dateien, ±250 LoC): workflow.py, edit_gate.py, bash_gate.py, adversary_dialog.py, token_report.py, 00-intake.md → knapp; ggf. Token-Report-Spalte als eigenes Issue.
- Bestehender Test „genau zwei Wege“ muss bewusst geändert werden.
- Missbrauch des Direkt-Wegs für große Aufgaben: Grenze messbar machen (Dateien/LoC im Diff), sonst Hochstufen.

## Analysis

### Varianten
| # | Variante | Dateien (App) | LoC App | Risiko | Bewertung |
|---|---|---|---|---|---|
| V1 | Erstentwurf (auch edit_gate, adversary_dialog, Pfadsperre core/hooks) | 6 | ~170 | mittel | über Dateigrenze; 2 Dateien ohne Wirkung; Pfadsperre = neue Abwehr (Leitlinie Punkt 4) |
| **V2** | **Neuer Typ `direct`, Phase-8-Grenze über `_final_loc`, `workflow.py upgrade`, 3 Tupel in bash_gate, Weg-Spalte im Token-Report** | **4** | **~120** | niedrig | passt in Grenzen, nutzt vorhandene Helfer, alle ACs in einem Issue |
| V3 | Gar kein Workflow, nur Intake-Entscheid + Ausnahme ohne aktiven Workflow | 3–4 | ~80 | hoch | Stop-Lock, QA-Stempel, base_commit, Report hängen am Workflow-Zustand → Leitplanken und Weg-Anzeige fallen weg |
| V4 | V2 ohne Report-Spalte (eigenes Issue) | 3 | ~85 | niedrig | AC 4 bliebe offen, Nachmessung #734 unmöglich |
| V5 | V2 + Frühwarnung über `loc_limit_override=30` beim Edit | 5 | ~125 | niedrig | früher, aber nur unkommittierte Änderungen; 5. Datei |

### Empfehlung: V2
Belegte Befunde:
- RED-Pflicht (edit_gate.py:1176) entfällt bereits über `red_test_done=True` beim Start (wie Fast, workflow.py:3771) → edit_gate unverändert.
- Ohne `spec_file` greifen AC-Check (edit_gate.py:821), Spec-Freeze und `_deferred_acs` (workflow.py:3375) nicht.
- `adversary_dialog._FAST_TRACK_TYPES` (:1083) wird nur im Adversary-Nachweis genutzt → unverändert.
- `_validate_transition` (:3262): Direkt-Zweig nur mit Phase-8-Schwanz des Fast-Zweigs (QA-Stempel, Evidence, Post-Merge) plus Größengrenze `_final_loc` (:3475) > 30 → „workflow.py upgrade“.
- bash_gate: QA-Stempel :1868, Merge-Riegel :2211, Verdikt vor Commit :2580 → `in ("feature-fast","direct")`.
- Grenze an Phase 8, nicht beim Commit: seit #612 kommen Commit/PR/Merge nach `phase8_complete`.
- Hochstufen: eigener Befehl `workflow.py upgrade` (Typ → feature-fast, Phase → phase3_spec, Arbeitsstand und base_commit bleiben); `set-field workflow_type direct` bleibt abgelehnt.
- Lücken: `next_step` in phase6 für direct (Tests → Phase 8), eigene Planansicht ohne Phase 3/4.
- Token-Report: Weg je Issue aus den Workflow-Zustandsdateien inkl. Archiv, neue Spalte „Weg“.
- Keine Pfadsperre für core/hooks: Gate-Logik ist laut Intake-Risikofrage „Sicherheit = Ja“ → voller Prozess; eine zusätzliche Sperre wäre neue Abwehr.

Alternative mit gekippter Entscheidung: V3 würde die Workflow-Pflicht für Code-Edits kippen — verworfen, weil die Leitplanken am Workflow-Zustand hängen.

Dateien: core/hooks/workflow.py (~65), core/hooks/bash_gate.py (~5), scripts/token_report.py (~35), core/commands/00-intake.md (~15) + Sync skills, CHANGELOG, plugin.json.
Tests: neue Testdatei Direkt-Durchlauf, Upgrade, Grenze, set-field-Ablehnung, Merge/Verdikt-Durchlass, Report-Spalte; `test_intake_two_tracks_254.py` bewusst anpassen.
