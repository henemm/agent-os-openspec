# Context: feat-740-texte-kuerzen (Issue #740, Epic #734 Abschnitt B)

## Request Summary

Befehlstexte `core/commands/*.md` von 83 KB auf höchstens 50 KB kürzen (kein Text über 8 KB),
Begründungen und Sonderfälle nach `docs/befehle/` auslagern. Hook-Einblendungen je Prompt messen
(vorher/nachher) und senken, Wiederholungen in einer Sitzung vermeiden. Kein Ablaufschritt darf
verloren gehen (Gegenprüfung alt/neu).

## Ist-Stand (Bytes, 2026-12-06, Stand 4.37.0)

| Befehl | Bytes | | Befehl | Bytes |
|---|---|---|---|---|
| 60-validate | 16299 | | 80-workflow | 4754 |
| 50-implement | 15179 | | 70-deploy | 3782 |
| 30-write-spec | 8594 | | 90-retro | 1921 |
| 00-intake | 7907 | | 01-feature | 1767 |
| 20-analyse | 6426 | | 83-user-story | 1539 |
| 40-tdd-red | 5512 | | 81-add-artifact | 1510 |
| 10-context | 4989 | | 82-test | 1490 |
| | | | 99-reset | 1397 |

Summe 83066. Skills (`skills/*/SKILL.md`) 106 KB, weil `scripts/sync_skills.py` je Datei
Setup-Block (701 B, :47-62) und Fußzeilen-Abschnitt (rund 1110 B, :77-109) einsetzt.

## Related Files

- `core/commands/*.md` (Quelle), `skills/*/SKILL.md` (Generat, `scripts/sync_skills.py`),
  `.claude/commands/*.md` (Aliase; Vollkopie für 70/80/81/99 über `core/hooks/alias_sync.py:46,81`).
- `docs/befehle/<name>.md` (Hintergrund je Befehl, bereits vorhanden für 13 Befehle), `docs/befehle/fusszeile.md`.
- Hook-Einblendungen:
  - `core/hooks/phase_listener.py:684` (UserPromptSubmit, jeder Prompt): `status_note` aus
    `core/hooks/workflow.py:1514-1580`, rund 795 Zeichen (Kopf + 5 Regelzeilen inkl. `END_STATE_RULE`),
    dazu `auftrag_note_text` (`hook_utils.py:3437`) bei offenem Auftrag. Keine Entprellung.
  - `core/hooks/plugin_refresh.py:876` (bereits entprellt je Sitzung/Version).
  - `core/hooks/session_banner.py:566-612` (SessionStart, inkl. Übergabe-Datei bis 4000 B).
  - `core/hooks/post_bash.py:186-201` (Kontext-Schwelle, entprellt je Stufe).
  - Sperr-Meldungen der Gates (stderr, Exit 2): nur bei Sperre.
- Mess-Werkzeug für Einblendungen: keines. `scripts/token_report.py` (#738) zählt nur Nutzung je Phase/Issue.

## Größenwächter (müssen angepasst werden)

- `tests/test_commands_slim_674.py:17-33` Budget je Datei, :76 Link auf `docs/befehle/<cmd>.md` Pflicht.
- `tests/test_commands_slim_677.py:15-50` (00-intake 8192, 30-write-spec 8704, 80-workflow 5632).
- `tests/test_commands_slim_678.py` (`TOTAL_BUDGET = 84250`, 60-validate 16384).
- `tests/test_marker_slim_679.py` (`MARKER_BUDGET=1200`, `NOTE_BUDGET=900`).

## Wortlaut-Tests (festgeschriebene Zeichenketten)

Kein gemeinsamer Helfer „Befehl + docs/befehle“. Betroffen u. a.:
- 60: adversary_coverage_gate_259, auslieferung_schneller_640, auto_ship_525, nachpruefung_broken_561,
  nacharbeit_555, naechster_vorschlag_589, observable_surface_260, plan_kopf_612, ship_status_finalize_691,
  ship_default_branch_528, default_branch_fallback_530, testausgabe_275, handoff_workspace_743,
  kontext_haushalt, deploy_selbst_707, qa_run_require_404, agent_spawn_gate_578.
- 50: adversary_protokoll_278, adversary_risk_342, auto_green_471, guard_quote_276,
  precondition_section_gate, skill_stop_instruction, skill_path_resolution, no_tmp_paths.
- 30: ampel_kalibrierung_485, spec_ampel_470, config_additiv_622, intake_two_tracks_254.
- 00: auftrag_551, spur_591, zeitschaetzung_620, plan_kopf_612, session_register_120, intake_bugs_250a1.
- Mehrere (10-50): clear_checkpoint_blocks, context_stop_658, auto_chain_flat_662, kette_auto_clear_489,
  autonomy_kette_472, wakeup_blocks, vorlagen_klartext_597, skills_sync.

## Existing Patterns

- Auslagerung nach `docs/befehle/` mit Hintergrund-Satz im Befehl (#674, #677, #678).
- Frühere Linie (Specs docs-674/677/678): Checkpoint-Gerüst „bytegleich“, festgeschriebene Wortlaute
  nicht umschreiben. Mit dieser Linie sind 50 KB nicht erreichbar; #740 muss sie ausdrücklich aufheben
  (gedeckt durch Epic #734 „Flow vor Abwehr“, PO 2026-12-05).

## Größte Hebel

1. **Checkpoint-/Positiv-/Negativ-Blöcke und `/clear`-Marker** in 10/20/30/40/50: zusammen rund 14 KB,
   davon 6,9 KB wortgleich. Seit 4.23/4.24 (#662/#663) überflüssig: kein Hook verlangt sie mehr
   (`footer_gate.py:213-245`, `klartext_gate.py:184`), nur noch Tests und ein Hinweistext
   `hook_utils.py:2979`. Seit 4.37.0 (#739) trägt die Übergabe-Datei je Phase den Stand.
2. **CONTEXT_STOP-/CONTEXT_HANDOFF-Absätze** je rund 760 B ×5: auf eine Zeile + Verweis kürzen.
3. **60-validate „Auto-Modus prüfen“** 5982 B und „Endzustand“ 2559 B: Sonderfälle (Default-Branch,
   AUTO_SHIP=off, Bump-Regel) nach `docs/befehle/60-validate.md`.
4. **50-implement** Step 6, 8a-8c, Infra-Codeblock, Negativ-Block (1548 B).
5. **status_note je Prompt**: Regelzeilen nur einmal je Sitzung/Phase voll, danach nur Kopfzeile.

## Dependencies / Dependents

- Konsumenten laden nur `skills/*/SKILL.md`; nach Änderung `python3 scripts/sync_skills.py` und
  Aliase (`setup.py --refresh-aliases`) neu erzeugen.
- `docs/befehle/*.md` liegt im Plugin-Ordner und ist für Konsumenten lesbar.

## Risks

- Ein gekürzter Satz steuert real Verhalten (Gate-/Auslieferungsablauf): Gegenprüfung alt/neu je
  Ablaufschritt (workflow.py-Aufrufe, Agent-Aufrufe, Halte-Punkte) als automatischer Test.
- Viele Wortlaut-Tests brechen: je Test entscheiden, ob der Wortlaut im Befehl bleibt, in die Doku
  umzieht (Test liest dann Befehl + Doku) oder entfällt (Checkpoint-Blöcke).
- Entprellung der status_note darf nach `/clear`, Compact und Phasenwechsel nicht stumm bleiben.

## Analysis

**Type:** Feature (Kürzung von Anweisungstexten + kleine Hook-Änderung + Mess-Werkzeug)

**Scope/Risk:** rund 80 Dateien (15 Befehle, 15 Skills, 4 Aliase, rund 10 Doku-Dateien, 3 Hook-Dateien,
2 Skripte, rund 30 Tests). Risiko mittel: Anweisungstexte steuern den Ablauf aller Projekte.

### Technical Approach

1. **Phasenende als Code statt Prosa:** neues Unterkommando `workflow.py chain <nächster-skill>`.
   Fasst `autonomy`, `context` und `handoff --same --start` zusammen und druckt eine Zeile
   `CHAIN=call|stop|handoff|wait` (plus die bisherigen Felder). Im Befehl bleiben rund 250 B statt
   fünf Absätzen von je rund 1,6 KB. Kein per `sync_skills.py` eingesetzter Prosa-Baustein
   (würde den Kontext je Aufruf vergrößern).
2. **Checkpoint-Gerüst, Positiv-/Negativ-Block, „/clear gefahrlos“** in 10/20/30/40/50 entfallen
   ersatzlos (Zweck seit #662/#663 weg, Stand trägt die Übergabe-Datei aus #739). Die fachliche
   Zusammenfassung an den PO („Ausgabe: Zusammenfassung“) bleibt.
3. **Sonderfälle/Begründungen ziehen wörtlich nach `docs/befehle/<name>.md`** (60: Default-Branch,
   AUTO_SHIP=off, Bump-Regel, Endzustand-Details; 50: Step 6/8a-8c-Details, Infra-Codeblock;
   30/00/40: Sonderfälle, Common Mistakes).
4. **Einblendung je Prompt (`status_note`):** Regelzeilen nur beim ersten Prompt je
   Sitzung+Workflow+Phase+nächster Schritt, danach nur Kopfzeile (+ Auftragssatz). Marker im State wie
   `plugin_refresh.py:867` (begrenzte Liste). Ohne `session_id`: immer voll (fail-open). SessionStart
   (Quelle clear/compact/resume) löscht den Marker, damit die Regeln nach Kontextverlust wiederkommen.
   Regelzeilen zusätzlich straffen.
5. **Mess-Werkzeug:** `scripts/hook_report.py` (Funktion + CLI, Tabelle/JSON): Zeichen je Hook für
   ersten Prompt und Folge-Prompt je Phase; Test mit Obergrenzen (erster ≤ 800, Folge ≤ 200 Zeichen).
6. **Gegenprüfung alt/neu:** eingecheckte Baseline `tests/fixtures/ablauf_740.json` (aus dem Stand vor
   der Kürzung erzeugt): je Befehl Menge der `workflow.py`-Unterkommandos, `Agent(subagent_type=…)`,
   Skill-Selbstaufrufe, weitere Skript-Aufrufe. Neu muss Obermenge sein; Ausnahmen in expliziter
   Liste mit Begründung (z. B. `autonomy`/`context`/`handoff` → `chain`).
7. **Wortlaut-Tests:** verhaltenssteuernder Wortlaut bleibt im Befehl; ausgelagerter Wortlaut wird
   über gemeinsamen Helfer „Befehl + Doku“ geprüft; Tests für das entfallene Gerüst entfallen bzw.
   prüfen stattdessen den `chain`-Aufruf. Größenwächter 674/677/678 auf neue Grenzen
   (Summe ≤ 50 000, je Datei ≤ 8 000).

### Byte-Budget (Ziel, Summe 49 600)

60-validate 7900 · 50-implement 7700 · 30-write-spec 5000 · 00-intake 5200 · 20-analyse 3000 ·
40-tdd-red 2900 · 10-context 2500 · 80-workflow 3800 · 70-deploy 3200 · 90-retro 1700 ·
01-feature 1500 · 83/81/82 je 1300 · 99-reset 1200.

### Reihenfolge

Mess-Skript + Baseline (auf Ist-Stand) → `chain` → Entprellung → Befehle kürzen (60, 50, dann Rest)
→ Skills/Aliase erzeugen → Wortlaut-Tests → Größenwächter.

### Open Questions

Keine Produktfrage. Technisch entschieden: frühere Linie „bytegleich“ (Specs 674/677/678) wird
aufgehoben (Epic #734).

## Übergabe an die Umsetzung (Stand nach RED, 2026-12-06)

- RED: 12 failed, 3 passed (Wächter), Beleg `docs/artifacts/feat-740-texte-kuerzen/test-red-output.txt`.
- Testumgebung: `/tmp/claude-1000/s/254830337672/scratchpad/venv` (pytest, pyyaml); fehlt sie, neu anlegen.
- Schnittstelle für `workflow.py chain`, `status_note(data, session_id=None)`, Marker-Reset im
  SessionStart und `scripts/hook_report.py` (`measure()`, CLI, `--json`) steht in den Docstrings von
  `tests/test_chain_740.py` und `tests/test_hook_budget_740.py`.
- `chain`-Entscheidung: handoff (CONTEXT_HANDOFF=on und STARTED=yes/already) → stop (CONTEXT_STOP=on)
  → call (AUTONOMY=auto) → wait.
- Paritätstest ist streng: `workflow.py`-Unterkommandos, Agent-Typen, Skill-Aufrufe und Skriptnamen
  (z. B. `adversary_dialog`, `qa_gate`) bleiben im Befehl; nur Prosa zieht nach `docs/befehle/`.
  Ausnahmen (Ersatz `chain`): 10/20 autonomy, context, handoff; 30/40/50 context, handoff.
  `autonomy` bleibt in 50 (Step 6).
- `MOVED` in `tests/test_commands_slim_740.py`: je Befehl (60, 50, 30, 00, 40) muss mindestens einer
  der dort genannten Sätze wörtlich in `docs/befehle/<name>.md` stehen.
- Bestehende Wortlaut-Tests und Größenwächter (674/677/678/679) nach der Regel der Spec anpassen;
  Gesamtsuite muss grün sein.
- Abschlusskommentar an #740: Kontextgröße je Sitzung nennen (`workflow.py context`,
  `CONTEXT_TOKENS`); Sitzung 1 (Intake bis RED) endete bei 160131.
