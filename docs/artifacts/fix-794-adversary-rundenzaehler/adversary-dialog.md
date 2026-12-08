# Adversary Dialog — fix-794-adversary-rundenzaehler
Spec: docs/specs/fast/fix-794-adversary-rundenzaehler.md
Datum: 2026-12-08 10:03

## Checkliste

- [x] Inline 1: `next_step` liefert `ESCALATION_STEP` bei [BROKEN, BROKEN] in phase6_implement und phase6b_adversary — Beleg: core/hooks/workflow.py:333, Test `test_zweites_broken_liefert_eskalation` (4 Varianten gruen).
- [x] Inline 2: `next_step` unveraendert bei [], [BROKEN], [B,B,VERIFIED], [B,B,AMBIGUOUS] und in phase7_validate — Beleg: `_second_broken` verlangt letztes Ergebnis BROKEN (workflow.py:340ff), Tests `test_ohne_zweites_broken_unveraendert`, `test_andere_phasen_unveraendert` gruen.
- [x] Inline 3: Endzustand „you“ mit Warum-Text auch bei auto_mode/self_driven — Beleg: `_end_state_open` faellt fuer Freitext-Schritte auf workflow.py:627 durch; CLI-Lauf (selbst erhoben) zeigt nach 1 BROKEN `ENDSTATE=waiting`, nach 2 BROKEN `ENDSTATE=you`; kein „#794“ in der FOOTER-Zeile.
- [x] Inline 4: Zustand aus `set-verdict … --source adversary` (CLI, neuer Prozess) wird erkannt — Beleg: Wegwerf-Repo im Scratchpad, zweimal set-verdict → `FOOTER=❗ Du: PO-Entscheidung nach zweitem BROKEN …`.
- [x] Inline 5: 50-implement.md und Skill nennen `set-verdict BROKEN … --source adversary` vor dem Fix — Beleg: core/commands/50-implement.md:87, skills/50-implement/SKILL.md:103; Budget 7691/7700 Byte; `sync_skills.py --check` synchron.
- [x] Darf-nicht 1: agent_spawn_gate.py unveraendert — `git diff --quiet HEAD -- core/hooks/agent_spawn_gate.py` → UNCHANGED.
- [x] Darf-nicht 2: andere Phasen/Direkt-Weg/step_override/no_build unveraendert — override und no_build stehen vor der neuen Pruefung (workflow.py:318-322), Direkt-Weg ohne BROKEN liefert DIRECT_STEP (Test gruen).
- [x] Darf-nicht 3: `set-verdict` nimmt weiter nur BROKEN — selbst erhoben: VERIFIED, AMBIGUOUS, verified:x, „OK BROKEN“, „ ambiguous“ → alle rc=1, keine Eintraege.
- [x] herdr-Seitenleiste zeigt kein „approved“ bei Eskalation — core/hooks/herdr_bridge.py:266, Test `test_herdr_next_token_nicht_approved` gruen.
- [x] CHANGELOG 4.46.7 und Versionen konsistent — plugin.json, CLAUDE.md, README.md, Skill-Fusszeilen 4.46.7; kein 4.46.6 mehr in skills/.
- [x] Regression Ablauf /50-implement: ein einzelner BROKEN-Pruefllauf darf nicht schon eskalieren — nach Fix BEWIESEN (Runde 3): set-verdict --source adversary + qa_gate --checklist auf BROKEN-Artefakt → 1 Eintrag, kein ESCALATION_STEP, limit_reached None.
- [x] AC-1: zwei gezaehlte Prueflaeufe, letzter BROKEN → „PO-Entscheidung nach zweitem BROKEN …“, Endzustand „❗ Du“ auch im Auto-Modus — Beleg: core/hooks/workflow.py:333, :627; Wegwerf-Repo (Runde 3) mit record-spawn dazwischen → ENDSTATE=you, Eskalationszeile; Tests `test_zweites_broken_liefert_eskalation`, `test_endzustand_eskalation_ist_du` gruen.
- [x] AC-2: weniger als zwei BROKEN / VERIFIED-AMBIGUOUS zuletzt / andere Phase → unveraendert — Beleg: `_second_broken` (workflow.py:340) verlangt >=2 BROKEN und letztes BROKEN; Tests `test_ohne_zweites_broken_unveraendert`, `test_andere_phasen_unveraendert`, `test_phase7_nach_zwei_broken_bleibt_validate` gruen; Wegwerf-Repo nach 1 BROKEN kein Eskalationsschritt.
- [x] AC-3: derselbe Lauf (set-verdict --source adversary + qa_gate --checklist) zaehlt einmal; gleiche Quelle zweimal und Altbestand ohne spawn wie bisher — Beleg: core/hooks/workflow.py:4583-4596 (Runde 3, CLI-Nachstellung in beiden Reihenfolgen), Tests `test_f001_*` (5) gruen. Rest-Randfall F003 (LOW).
- [x] AC-4: /50-implement nennt zuerst `set-verdict BROKEN:<Grund> --source adversary`, dann den Fix — Beleg: core/commands/50-implement.md:87, skills/50-implement/SKILL.md:103, docs/befehle/50-implement.md:269.
- [x] Known Limitation F002 (Eskalation bleibt nach PO-„weiter“ stehen) ist in der Spec dokumentiert — kein Befund mehr.


## Dialog

### Runde 1
**Adversary:** Beweise, dass die Eskalation genau beim zweiten BROKEN greift und sonst nichts aendert.
**Implementierer:** (Belege selbst erhoben) `pytest tests/test_adversary_eskalation_794.py` → 44 passed; Nachbartests (agent_spawn_gate_578, herdr_sidebar_466, skills_sync, effort_budget, hook_budget, commands_slim_674/740, cloud_agents_577, coverage_gate_259) → 282 passed. Gesamtlauf test-run-output.txt: 4819 passed, 1 skipped. CLI im Wegwerf-Repo: Ablehnung aller Nicht-BROKEN-Verdicts, nach 1 BROKEN `/50-implement`, nach 2 BROKEN `ENDSTATE=you` mit Eskalationszeile.
**Bewertung:** Code-Pfad in `next_step`/`_second_broken` korrekt.

### Runde 2
**Adversary:** Der neue Schritt 8b schreibt ein BROKEN; schreibt der unveraenderte Schritt 8d (`qa_gate.py --checklist`) fuer denselben Lauf nicht ein zweites?
**Implementierer:** (selbst erhoben) Wegwerf-Repo, EIN Pruefllauf mit Dialog-Verdict BROKEN: `set-verdict BROKEN:F001 --source adversary` (Ergebnis 1), dann `qa_gate.py <out> --infra --no-visual … --checklist adversary-dialog.md` → „CHECKLIST FAILED — Verdict ist 'BROKEN'“ und Eintrag 2 (Quelle qa_gate). `workflow.py endstate` → `ENDSTATE=you`, „PO-Entscheidung nach zweitem BROKEN“. `agent_spawn_gate.limit_reached` auf denselben Ergebnissen → „Die Gegenpruefung endete bereits 2x mit BROKEN“. Die eigene Doku (docs/befehle/50-implement.md:269) bestaetigt, dass `qa_gate --checklist` BROKEN in den Zustand schreibt; der Befund der Spec (#781: BROKEN 21:49/22:01 „aus qa_gate --checklist“) zeigt, dass Orchestratoren 8d auch bei BROKEN laufen lassen.
**Bewertung:** F001 bestaetigt. Zusaetzlich F002 (Eskalation bleibt nach PO-„weiter“ stehen).

Finding:
  ID: F001
  Severity: HIGH
  Category: regression
  Code reference: core/commands/50-implement.md:87
  Description: 8b laesst bei BROKEN zuerst `set-verdict BROKEN --source adversary` schreiben; 8d (`qa_gate.py --checklist`, core/hooks/qa_gate.py:875) haengt fuer dasselbe BROKEN-Artefakt einen zweiten BROKEN-Eintrag an. Keine Deduplizierung in record_verdict (core/hooks/workflow.py:4577).
  Spec requirement: Was darf sich nicht ändern — „Mit weniger als zwei BROKEN … liefert next_step() dasselbe wie bisher“; Regel „nach BROKEN hoechstens eine weitere Runde“.
  Conflict: Ein einziger gescheiterter Pruefllauf erzeugt zwei BROKEN-Eintraege → next_step eskaliert schon nach Lauf 1 und agent_spawn_gate sperrt die erlaubte zweite Runde. Reproduziert im Wegwerf-Repo.
  Remediation: Je Pruefllauf genau ein Eintrag: z. B. in record_verdict die aktuelle `adversary_spawns`-Nummer mitschreiben und BROKEN pro Spawn nur einmal zaehlen (in `_second_broken` und, falls zulaessig, limit_reached), oder qa_gate haengt kein BROKEN an, wenn seit dem letzten Adversary-Start schon ein BROKEN mit Quelle `adversary` vorliegt; dazu ein Test „set-verdict + qa_gate --checklist auf demselben BROKEN-Artefakt = 1 Eintrag“.

Finding:
  ID: F002
  Severity: MEDIUM
  Category: edge_case
  Code reference: core/hooks/workflow.py:333
  Description: ESCALATION_STEP haengt nur an adversary_results; die PO-Entscheidung („weiter (override)“) wird nirgends vermerkt, das Override-Token wird nicht beruecksichtigt.
  Spec requirement: Was ändert sich — Eskalation „wenn adversary_results mindestens zwei Einträge mit BROKEN hat und der letzte Eintrag mit BROKEN beginnt“; Endzustand ❗ Du.
  Conflict: Nach „weiter (override)“ zeigen Endzustand, Statusvermerk und herdr weiter „❗ Du: PO-Entscheidung …“, waehrend Claude bereits fixt und die Zusatzrunde laeuft (bis qa_gate VERIFIED/AMBIGUOUS schreibt). Spec deckt den Fall nach der Entscheidung nicht ab — fachlich falsche ❗-Zeile, kein Datenverlust.
  Remediation: Bei gueltigem Override-Token (override_token.has_valid_token) oder einem Vermerk der PO-Entscheidung im State nicht mehr eskalieren; Test dafuer.

Confirmation:
  AC: Inline 1/2 (next_step)
  Code reference: core/hooks/workflow.py:340
  Evidence: `_second_broken` zaehlt nur dict-Eintraege mit str-verdict, verlangt >=2 BROKEN und letztes BROKEN; Aufruf nur in phase6_implement/phase6b_adversary nach step_override/no_build.
  Status: CONFIRMED

Confirmation:
  AC: Inline 3 (Endzustand you, auch Auto-Modus)
  Code reference: core/hooks/workflow.py:627
  Evidence: Freitext-Schritt umgeht den self_driven/auto_mode-Zweig (nur fuer „/…“), endet in `_end("you", …)`; CLI-Lauf zeigt ENDSTATE=you nach zweitem BROKEN, waehrend nach erstem BROKEN derselbe Lauf ENDSTATE=waiting (Auto) zeigt.
  Status: CONFIRMED

Confirmation:
  AC: herdr kein Freigabe-Wort
  Code reference: core/hooks/herdr_bridge.py:266
  Evidence: next-Token wird bei ESCALATION_STEP auf leer gesetzt; phase3_spec behaelt „approved“ (Test gruen).
  Status: CONFIRMED

Confirmation:
  AC: Inline 5 (Befehlstext)
  Code reference: skills/50-implement/SKILL.md:103
  Evidence: set-verdict steht vor „Developer Agent erneut“; Generat synchron, 50-implement.md 7691 Byte <= 7700.
  Status: CONFIRMED

### Runde 3
**Adversary:** F001 behoben? Beweise im Wegwerf-Repo ueber die echten CLIs (workflow.py set-verdict, qa_gate.py --checklist auf BROKEN-Artefakt, record-spawn), dass ein Lauf einmal und zwei Laeufe zweimal zaehlen, und dass agent_spawn_gate.limit_reached dazu passt.
**Implementierer:** (selbst erhoben, Scratchpad-Test /tmp/claude-1000/s/011900085354/scratchpad/r2/test_repro.py, 5 passed; State nur in tmp_path, nie im Repo)
- Ein Lauf (adversary_spawns=1): `set-verdict BROKEN:F001 --source adversary`, dann `qa_gate.py <out> --infra --no-visual … --checklist dialog.md` → „CHECKLIST FAILED“, Inhaltsfehler-Pfad (qa_gate.py:875 `_set_verdict(..., record=True)`) laeuft, `adversary_results` = 1 Eintrag `{verdict BROKEN:F001, source adversary, spawn 1}`, `limit_reached` → None, `endstate` ohne „zweitem BROKEN“.
- Umgekehrte Reihenfolge (qa_gate zuerst, dann set-verdict adversary) → ebenfalls 1 Eintrag.
- Zwei Laeufe: set-verdict+qa_gate, `record-spawn --adversary`, set-verdict+qa_gate → 2 Eintraege, spawn [1, 2]; `limit_reached` → „Die Gegenpruefung endete bereits 2x mit BROKEN“; `endstate` → ENDSTATE=you mit „PO-Entscheidung nach zweitem BROKEN“.
- VERIFIED dazwischen, dann `set-verdict --source validate` (gleiche Spawn-Nummer) → angehaengt (3 Eintraege), Validate-Pfad unveraendert.
**Bewertung:** F001 behoben. Code: record_verdict haengt `spawn` an und legt nur BROKEN+BROKEN bei gleicher Spawn-Nummer und verschiedener Quelle zusammen.

### Runde 4
**Adversary:** Regressionen und Randfaelle der Zusammenlegung: gleiche Quelle, Altbestand, VERIFIED/AMBIGUOUS ueber qa_gate, fehlgeschlagene Spawn-Zaehlung.
**Implementierer:** (selbst erhoben) `pytest tests/test_adversary_eskalation_794.py tests/test_agent_spawn_gate_578.py tests/test_qa_gate.py tests/test_verdict_pipeline_77.py tests/test_adversary_dialog_verdict.py tests/test_qa_gate_edge_cases_347.py tests/test_qa_gate_run_345.py tests/test_herdr_sidebar_466.py tests/test_skills_sync.py tests/test_skill_stop_instruction.py` → 230 passed. Gesamtlauf test-run-output.txt (10:28, nach letzter Codeaenderung 10:11): 4824 passed, 1 skipped, 0 failed. Gleiche Quelle zweimal → 2 Eintraege (`test_f001_gleiche_quelle_zweimal_zaehlt_doppelt`); Altbestand ohne `spawn` → nie zusammengelegt (`"spawn" in last`); VERIFIED/AMBIGUOUS werden nie zusammengelegt (Bedingung verlangt neues Verdict BROKEN). Randfall: zaehlt `record-spawn` nicht (best effort, agent_spawn_gate.py:97-103 verschluckt Fehler) UND schreibt Lauf 2 nur ueber qa_gate (ohne set-verdict aus 8b), wird dessen BROKEN mit dem adversary-Eintrag von Lauf 1 zusammengelegt (Scratchpad-Test `test_spawn_zaehler_fehlt_nur_qa_gate_im_zweiten_lauf`: 1 Eintrag).
**Bewertung:** Keine Regression. Randfall nur bei zwei gleichzeitigen Abweichungen (Zaehlfehler + uebersprungener 8b-Schritt) → F003 LOW, nicht blockierend.

Finding:
  ID: F003
  Severity: LOW
  Category: edge_case
  Code reference: core/hooks/workflow.py:4589
  Description: Die Zusammenlegung vertraut darauf, dass `adversary_spawns` je Prueflauf steigt. agent_spawn_gate zaehlt best effort; faellt die Zaehlung aus und schreibt Lauf 2 nur `qa_gate --checklist` (ohne den 8b-Schritt), verschwindet dessen BROKEN im Eintrag von Lauf 1.
  Spec requirement: AC-3 — Spawn-Nummer je Eintrag aus `adversary_spawns`.
  Conflict: Kein Spec-Verstoss (AC-3 legt die Spawn-Nummer als Kriterium fest); nur bei zwei gleichzeitigen Abweichungen zaehlt ein Lauf zu wenig, das Limit greift dann eine Runde spaeter.
  Remediation: Optional: keine Massnahme; bei Bedarf Warnung in `record_verdict`, wenn qa_gate auf einen adversary-Eintrag derselben Spawn-Nummer trifft, deren Zeitstempel weit zurueckliegt.

Confirmation:
  AC: AC-3
  Code reference: core/hooks/workflow.py:4583
  Evidence: `spawn = _as_count(adversary_spawns)`; `same_run` nur bei neuem BROKEN, letztem BROKEN-dict mit `spawn`-Schluessel, gleicher Spawn-Nummer und anderer Quelle; sonst Anhang mit `spawn`. CLI-Nachstellung: 1 Lauf → 1 Eintrag, 2 Laeufe → 2 Eintraege + Eskalation + limit_reached.
  Status: CONFIRMED

Confirmation:
  AC: AC-1
  Code reference: core/hooks/workflow.py:333
  Evidence: ESCALATION_STEP in phase6_implement/phase6b_adversary bei `_second_broken`; Freitext-Schritt endet in `_end("you", …)` (workflow.py:627), auch im Auto-Modus; CLI endstate nach zwei Laeufen → ENDSTATE=you.
  Status: CONFIRMED

Confirmation:
  AC: AC-2
  Code reference: core/hooks/workflow.py:340
  Evidence: `_second_broken` liefert False bei <2 BROKEN oder letztem VERIFIED/AMBIGUOUS; Aufruf nur in den zwei Phasen; Tests gruen.
  Status: CONFIRMED

Confirmation:
  AC: AC-4
  Code reference: core/commands/50-implement.md:87
  Evidence: „Bei BROKEN: zuerst … set-verdict BROKEN:<Kurzgrund> --source adversary, dann Developer Agent erneut“; Skill-Generat skills/50-implement/SKILL.md:103 gleichlautend, test_skills_sync gruen.
  Status: CONFIRMED

Confirmation:
  AC: herdr kein Freigabe-Wort bei Eskalation
  Code reference: core/hooks/herdr_bridge.py:266
  Evidence: next-Token wird bei ESCALATION_STEP geleert; test_herdr_next_token_nicht_approved gruen.
  Status: CONFIRMED

Confirmation:
  AC: Skill-Generat
  Code reference: skills/50-implement/SKILL.md:103
  Evidence: set-verdict mit --source adversary vor dem Fix.
  Status: CONFIRMED

## Herkunft der Vorbedingungen

kein Sprachprofil konfiguriert (`precondition_origins.default_lang`)

## Verdict

VERDICT: VERIFIED

F001 behoben (CLI-Nachstellung: ein BROKEN-Lauf = 1 Eintrag, zwei Laeufe = 2 Eintraege + Eskalation + Spawn-Sperre). F002 als Known Limitation in der Spec. F003 LOW (Randfall bei ausgefallener Spawn-Zaehlung), nicht blockierend.
Tests: 4824 passed, 0 failed, 1 übersprungen (Gesamtlauf); 230 betroffene Tests gruen; 5 Nachstellungs-Tests im Scratchpad gruen.
Checklist: AC-1..AC-4 und alle Inline-Punkte bewiesen.

## Geprüfte Dateien

- sha256:bea28b16293e2dd826704316dffe3698bb8cd7bb7ed4e8c03a010bdd5741510f  core/commands/50-implement.md
- sha256:33911a39d80c41f096cb7a3c3553419a34d646d7bb792e2efaaee68de0c12fed  core/hooks/herdr_bridge.py
- sha256:1e28ae90dd48cbe7ba3d18816f547e16950ad63a2e9ee17a2f8d353a967437a5  core/hooks/workflow.py
- sha256:d680fe0bf1bb99c25091d298dbcacabd5c3693160827e53ac49191e372f5f1f8  skills/50-implement/SKILL.md

## Prüfbasis

- base: 7aad62dd689aef7b6d22873be8bf6b322bf437c9
- blob:c611280544c985f8a92e7145276e5984cad02dc2  core/commands/50-implement.md
- blob:849edcba8ac3d09f37ba0f2249d7522c4aa35724  core/hooks/herdr_bridge.py
- blob:6aa03d0f9cc12ea8a27b7f24dcd862d230d109df  core/hooks/workflow.py
- blob:22b3a009ee6c2f304057eae15ec182db0a74009c  skills/50-implement/SKILL.md
- fp:7bcacfa098ec829337c556ef9fcbf879156317c4be234fe34aa08bcac69d284e  core/commands/50-implement.md
- fp:2655370f3b89a0b49bd5268ca71f1f9e3202a2c005c97150752c02a0eeddb207  core/hooks/herdr_bridge.py
- fp:eddda142bdb9522995029f368208a580a9dc0a7cd50b88f03f674876034ddf9b  core/hooks/workflow.py
- fp:70c1b5fdd8ff9afb95732e3bb9f14a81f5d34417a5a0eedf03fe538d6a049c0c  skills/50-implement/SKILL.md
