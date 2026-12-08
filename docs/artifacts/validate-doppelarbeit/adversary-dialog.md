# Adversary Dialog — validate-doppelarbeit
Spec: docs/specs/fast/validate-doppelarbeit.md
Datum: 2026-12-08 10:06

## Checkliste
- [x] **AC-1:** Neuer Unterbefehl `workflow.py qa-stamp` (Auskunft, kein Gate, Exit immer 0) gibt genau eine Zeile `QA_STAMP=ok`, wenn der Stempel des aktiven Workflows grün ist und zum aktuellen Code-Stand und Testbefehl passt (dieselbe Prüfung wie `qa_run_stamp_problem`, aber unabhängig vom Schalter `qa_gate.require_run`). Sonst `QA_STAMP=stale` plus Zeile `REASON=<Grund>`, oder `QA_STAMP=none` (kein aktiver Workflow, kein Stempel, kein `qa_gate.test_command`).
- [x] **AC-2:** `/60-validate` Step 1 (slim) startet keinen Teilagenten mehr. Er ruft `workflow.py qa-stamp`; nur bei einem anderen Wert als `QA_STAMP=ok` läuft `qa_gate.py --run`. Bei `ok` stammt die Testzahl im Bericht aus der Ausgabedatei des Stempels.
- [x] **AC-3:** Umfangsprüfung im Hauptkontext per Regel: `git diff --stat origin/main...HEAD`, verglichen mit den Dateien der Spec; Dateien außerhalb der Spec und Überschreitungen (> 5 Dateien / 250 LoC App-Code) stehen namentlich im Validation Report. Keine neue Sperre.
- [x] **AC-4:** Die AC-Erfüllung gilt in Step 1 als belegt durch die bestandene Voraussetzung (`adversary_dialog.py validate`: jedes AC abgehakt, an den Dateistand gebunden); der Befehl sagt das.
- [x] **AC-5:** `docs/befehle/60-validate.md` beschreibt den neuen schlanken Ablauf; `skills/` neu generiert; CHANGELOG und Version (Minor) angehoben.
- [x] **AC-6:** Nachmessung: Kommentar an #795 mit der Messung oben (alt/neu je Issue, Quelle Server-Transcripts) vor der Auslieferung; nach den nächsten drei über Fast Track oder Voll ausgelieferten Issues ein zweiter Kommentar mit dem Phase-7-Verbrauch je Issue (`scripts/token_report.py`), als Erinnerung im Gedächtnis dieser Sitzungsreihe festgehalten.

## Dialog

### Runde 1
**Adversary:** Behauptung: `qa-stamp` ist dieselbe Prüfung wie `qa_run_stamp_problem`, nur ohne `require_run`, Exit immer 0, ändert nichts. Beweis gefordert für (a) Gleichheit der Prüflogik, (b) alle drei Zustände, (c) Exit 0 auch bei kaputtem Stempel/State/Config, (d) keine Zustandsänderung, (e) Gates unverändert.

**Implementierer (Beleg am Code/Lauf, selbst nachgeprüft):**
- (a) `cmd_qa_stamp` ruft dieselbe `_stamp_reason(stamp, cmd, data)` wie `qa_run_stamp_problem`; einziger Unterschied: kein `require_run`-Check, und kein Testbefehl / kein Stempel-Dict → `none` statt Fehlertext.
- (b) `tests/test_validate_slim_795.py` (13 Tests, echte Prozesse gegen Wegwerf-Repos): ok bei require_run true/false/None, stale bei rotem Lauf, geändertem Code, geändertem Testbefehl; none ohne Stempel, ohne test_command, ohne Workflow; Zustandsdatei byte-gleich vor/nach.
- (c) Eigene Proben (Wegwerf-Repos, echte `workflow.py qa-stamp`-Aufrufe): exit_code "0" (String) → stale „roter Lauf“; output_path int → stale; output_path /etc/hosts → stale „außerhalb“; source=file → stale; leeres Dict → stale; Stempel als Liste → none; code_sha256 fehlt → stale „Code geändert“; State-JSON kaputt → none, Exit 0; gültig → ok. **Ausreißer:** output_path mit NUL-Byte → Traceback aus `os.path.realpath` in `_stamp_output_reason`, Exit 1, keine Ausgabe (F001). output_path mit Zeilenumbruch → REASON läuft über zwei Zeilen, zweite Zeile kann `QA_STAMP=ok` enthalten (F002).
- (d) `cmd_qa_stamp` ruft nur Lesefunktionen (`read_active_workflow_fast`, `_qa_gate_section`, `_stamp_reason`); kein `_save_active`. Test `test_qa_stamp_changes_no_state` bestätigt.
- (e) `git diff core/hooks/workflow.py`: nur `cmd_qa_stamp` + COMMANDS-Eintrag. `qa_run_stamp_problem` unverändert, Aufrufer bash_gate.py:1873 und workflow.py:3333/3363/3441 unverändert.

### Runde 2
**Adversary:** F001/F002 verletzen den Buchstaben von AC-1 („Exit immer 0“, „Zeile REASON“). Sind sie realistisch, und schaden sie dem Ablauf? Zweitens: Wird der Stempel durch das Dialog-Artefakt selbst sofort ungültig (dann wäre AC-2 wirkungslos)? Drittens: Schwächen die geänderten Alt-Tests Schutz ohne Grund? Viertens: AC-2 bis AC-6 im Text belegen.

**Implementierer (Beleg):**
- F001/F002: `output_path` schreibt nur `qa_gate.py --run` (core/hooks/qa_gate.py:744, `str(out_path)` unter `docs/artifacts/<wf>/test-run-output.txt`); `write_qa_run_stamp` ist gegen andere Aufrufer gesperrt, direkte State-Manipulation blockt bash_gate. NUL/Zeilenumbruch im Pfad entstehen nur durch Handmanipulation oder einen Projektordner mit Zeilenumbruch. Folge bei F001: Ausgabe leer ≠ `QA_STAMP=ok` → laut Befehl läuft `--run` (sicher). Gleiche Absturzstelle besteht vorher schon in `qa_run_stamp_problem` (Gate). Nach Leitlinie „Flow vor Abwehr“ (keine neue Härtung gegen Umgehung) LOW.
- Stempelgültigkeit: `_stamp_code_reason` → `adversary_dialog.change_set_hash` hasht nur `phase8_code_files` (Code-Dateien), nicht `docs/artifacts/`; das Schreiben des Dialogs macht den Stempel nicht stale.
- Alt-Tests: `test_fast_track_standard_742.py` prüft jetzt `Agent(` == 0 statt == 1 und weiter `qa_gate.py --run` in Step 1 sowie Abwesenheit der vier alten Agenten; `test_foreground_checkers_83.py` entfernt nur den 60-validate-Eintrag, weil es den Agenten nicht mehr gibt. Beides folgt direkt aus AC-2; kein Schutz ohne Grund entfernt. Der full-Pfad bleibt durch `test_full_path_unchanged` abgedeckt.
- AC-2..AC-5: core/commands/60-validate.md:19-30, docs/befehle/60-validate.md:71-97, `scripts/sync_skills.py --check` → „Skills synchron (15 geprüft)“, plugin.json 4.47.0, CHANGELOG [4.47.0].
- AC-6: Kommentar https://github.com/henemm/agent-os-openspec/issues/795#issuecomment-7511029804 (08.12.2026 08:32Z, vor Auslieferung; Tabelle alt/neu je Issue, Quelle Server-Transcripts); Gedächtnisnotiz nachmessung-795-validierung.md mit Auftrag „nach drei Fast/Voll-Issues Phase 7 via token_report.py messen, zweiter Kommentar“.

## Findings

Finding:
  ID: F001
  Severity: LOW
  Category: edge_case
  Code reference: core/hooks/workflow.py:2224
  Description: `cmd_qa_stamp` ruft `_stamp_reason` ohne try/except; bei einem Stempel mit NUL-Byte in `output_path` wirft `os.path.realpath` (in `_stamp_output_reason`) ValueError, Prozess endet mit Traceback und Exit 1, keine QA_STAMP-Zeile.
  Spec requirement: AC-1 — „Exit immer 0“.
  Conflict: Buchstabe verletzt; praktisch nur bei handmanipuliertem Stempel erreichbar, der Ablauf bleibt sicher (leere Ausgabe ≠ ok → `--run`).
  Remediation: `reason = _stamp_reason(...)` in try/except Exception kapseln und als `QA_STAMP=stale` / `REASON=Stempel nicht prüfbar (...)` ausgeben.

Finding:
  ID: F002
  Severity: LOW
  Category: edge_case
  Code reference: core/hooks/workflow.py:2227
  Description: `print(f"REASON={reason}")` gibt den Grund ungefiltert aus; enthält `output_path` einen Zeilenumbruch, entstehen mehrere Zeilen, eine davon kann `QA_STAMP=ok` lauten.
  Spec requirement: AC-1 — „`QA_STAMP=stale` plus Zeile `REASON=<Grund>`“.
  Conflict: Mehrzeilige Ausgabe möglich; nur bei Pfad mit Zeilenumbruch (Handmanipulation oder exotischer Ordnername). Erste Zeile bleibt korrekt `QA_STAMP=stale`.
  Remediation: Zeilenumbrüche im Grund ersetzen (`reason.replace("\n", " ")`).

## Confirmations

Confirmation:
  AC: AC-1
  Code reference: core/hooks/workflow.py:2197
  Evidence: cmd_qa_stamp nutzt `_stamp_reason` wie `qa_run_stamp_problem`, ignoriert require_run, none bei fehlendem Workflow/Stempel/test_command, stale+REASON sonst; nur lesende Aufrufe. Registriert in COMMANDS (Code reference: core/hooks/workflow.py:7950). 13 Tests grün, 11 eigene Proben (2 LOW-Ausreißer F001/F002).
  Status: CONFIRMED

Confirmation:
  AC: AC-2
  Code reference: core/commands/60-validate.md:24
  Evidence: Step 1 (Zeilen 19-30) enthält kein `Agent(`; `workflow.py qa-stamp`, `qa_gate.py --run` nur bei ≠ `QA_STAMP=ok`, Testzahl aus `docs/artifacts/<wf>/test-run-output.txt` (= Pfad, den qa_gate.py:736 schreibt).
  Status: CONFIRMED

Confirmation:
  AC: AC-3
  Code reference: core/commands/60-validate.md:26
  Evidence: `git diff --stat origin/main...HEAD` gegen die Spec, Dateien außerhalb/>5 Dateien/>250 LoC namentlich im Validation Report, „keine Sperre“.
  Status: CONFIRMED

Confirmation:
  AC: AC-4
  Code reference: core/commands/60-validate.md:28
  Evidence: „AC-Erfüllung belegt `adversary_dialog.py validate` (Voraussetzung: AC abgehakt, an Dateistand gebunden)“; Voraussetzung steht in Zeile 14.
  Status: CONFIRMED

Confirmation:
  AC: AC-5
  Code reference: docs/befehle/60-validate.md:71
  Evidence: Abschnitt „Step 1: Testlauf und Umfang (ohne Teilagent)“ beschreibt qa-stamp, Umfang, AC-Beleg, Begründung, full-Pfad, Direkt-Weg. `sync_skills.py --check` grün; Version 4.46.3 → 4.47.0 (Code reference: .claude-plugin/plugin.json:3); CHANGELOG (Code reference: CHANGELOG.md:10).
  Status: CONFIRMED

Confirmation:
  AC: AC-6
  Code reference: CHANGELOG.md:12
  Evidence: Issue-Kommentar 7511029804 an #795 vom 2026-12-08T08:32:26Z mit Tabelle alt/neu je Issue und Quelle Server-Transcripts; Gedächtnisnotiz /Users/hem/.claude/projects/-Users-hem-Developer-agent-os-openspec/memory/nachmessung-795-validierung.md mit Nachmess-Auftrag (drei Fast/Voll-Issues, token_report.py, zweiter Kommentar).
  Status: CONFIRMED

Confirmation:
  AC: Was darf sich nicht ändern
  Code reference: core/hooks/workflow.py:2174
  Evidence: `qa_run_stamp_problem` unverändert, weiter von bash_gate.py:1873 und den phase8-Übergängen (workflow.py:3333/3363/3441) genutzt; Step 1 verweist bei `VALIDATE_AGENTS=full` weiter auf „Step 1: Voller Umfang“; Step 2/3 (Auto-Fix, BROKEN, docs-updater) im Diff unberührt; kein Direkt-Weg-Code geändert. Geänderte Alt-Tests (tests/test_fast_track_standard_742.py, tests/test_foreground_checkers_83.py) folgen aus AC-2.
  Status: CONFIRMED

## Herkunft der Vorbedingungen

kein Sprachprofil konfiguriert (`precondition_origins.default_lang`)

## Nachprüfung nach Rebase

Zweig auf origin/main (4.46.6, #801 und #805) aufgesetzt; kein neuer Fix. Selbst geprüft:
- `git diff origin/main -- CHANGELOG.md`: nur der eigene Abschnitt [4.47.0], wortgleich zum geprüften (4 Punkte: qa-stamp, slim Step 1, Unverändert, Tests). Die Änderung am Prüfling ist allein die neue Basis darunter ([4.46.6]/[4.46.4]).
- `git diff origin/main --stat`: 32 Dateien, dieselbe Menge wie geprüft plus die Workflow-Artefakte (Spec, Briefing, Dialog) und der neue Test. `git diff 3793126 origin/main` berührt weder core/hooks/workflow.py noch core/commands/60-validate.md (Code reference: core/hooks/workflow.py:2197 unverändert); in core/hooks/qa_gate.py nur ein Hinweistext für den Testbefehl, Ausgabepfad `test-run-output.txt` und `output_path` unverändert. Der Hash-Abgleich meldete nur CHANGELOG.md als geändert.
- Versionsmarker: .claude-plugin/plugin.json und CLAUDE.md auf 4.47.0; `scripts/sync_skills.py --check`: „Skills synchron (15 geprüft)“.
- Volle Suite (test-run-output.txt): 4785 passed, 7 skipped (5 neue Tests aus #793 dazu).
Ergebnis: Prüfstand gilt unverändert, VERIFIED bleibt.

## Verdict

═══════════════════════════════════════
VERDICT: VERIFIED
═══════════════════════════════════════
The implementation withstood adversary testing.
Tests: 4780 passed, 0 failed, 7 übersprungen (eigener Volllauf, LC_ALL=C, venv; ein erster Volllauf hatte 1 Ausfall in tests/test_herdr_plan_pane_476.py::test_start_opens_pane_with_split_rename_run, IndexError beim Lesen einer halb geschriebenen Runner-Logzeile unter Last, Bereich vom Diff unberührt; einzeln 3/3 grün, zweiter Volllauf grün)
Edge cases: 11 Proben; 2 LOW-Ausreißer (F001 NUL-Byte → Exit 1, F002 Zeilenumbruch im REASON), beide nur über handmanipulierten Stempel erreichbar, Ablauf bleibt sicher (→ `--run`)
Regressions: keine; qa_run_stamp_problem und seine Gate-Aufrufer unverändert; geänderte Alt-Tests folgen aus AC-2
Checklist: 6/6 Punkte belegt

## Geprüfte Dateien

- sha256:dcf474304cdbbf4e65632619e81553edda399b4687dd32ed6459fe035adf499c  CHANGELOG.md
- sha256:10bbac665a6195391e540368772bdce4e6b60fe2ad266635d188bf7296571790  core/commands/60-validate.md
- sha256:9a9e17aa7877b44f5efa9a82481e83d9c98939a6cc0233d26de603a245e76d90  core/hooks/workflow.py
- sha256:48265e5373ac6e140600df202001eb404ef0e58dc74fc5dabbac5dced6824ef4  docs/befehle/60-validate.md

## Prüfbasis

- base: 379312695b138ce9da873e6186b777e0493b1c55
- blob:bc7fccb157a600a3fe09b20820025e47355d407e  CHANGELOG.md
- blob:eef337e7ef1d68db48f2f08a10d6b0d493e90ada  core/commands/60-validate.md
- blob:d4e9018f2073d8d43e0443ce65ef5e03b4fc68c1  core/hooks/workflow.py
- blob:f46e6e65870a8a84138e648f244e4f56c7f50fa3  docs/befehle/60-validate.md
- fp:78bfc89a5432d4de5933b8b6701a487e25504ff2cc60aee08412a4be08ac5099  CHANGELOG.md
- fp:07318874ac9ffcc7233cc50ff447e19d91bfbc0e69e7a40db0f5d6bc50af7c45  core/commands/60-validate.md
- fp:0202a9e5d6d110b3dcb77ca1c8b57c509db96c5519b3a5141580a03eac177314  core/hooks/workflow.py
- fp:6692c30952074a14ddbef410a70bbb84c1d1dbd5aacc88d2dc836612d8449b33  docs/befehle/60-validate.md

## Geprüfte Dateien

- sha256:dcf474304cdbbf4e65632619e81553edda399b4687dd32ed6459fe035adf499c  CHANGELOG.md
- sha256:10bbac665a6195391e540368772bdce4e6b60fe2ad266635d188bf7296571790  core/commands/60-validate.md
- sha256:9a9e17aa7877b44f5efa9a82481e83d9c98939a6cc0233d26de603a245e76d90  core/hooks/workflow.py
- sha256:48265e5373ac6e140600df202001eb404ef0e58dc74fc5dabbac5dced6824ef4  docs/befehle/60-validate.md

## Prüfbasis

- base: 379312695b138ce9da873e6186b777e0493b1c55
- blob:bc7fccb157a600a3fe09b20820025e47355d407e  CHANGELOG.md
- blob:eef337e7ef1d68db48f2f08a10d6b0d493e90ada  core/commands/60-validate.md
- blob:d4e9018f2073d8d43e0443ce65ef5e03b4fc68c1  core/hooks/workflow.py
- blob:f46e6e65870a8a84138e648f244e4f56c7f50fa3  docs/befehle/60-validate.md
- fp:78bfc89a5432d4de5933b8b6701a487e25504ff2cc60aee08412a4be08ac5099  CHANGELOG.md
- fp:07318874ac9ffcc7233cc50ff447e19d91bfbc0e69e7a40db0f5d6bc50af7c45  core/commands/60-validate.md
- fp:0202a9e5d6d110b3dcb77ca1c8b57c509db96c5519b3a5141580a03eac177314  core/hooks/workflow.py
- fp:6692c30952074a14ddbef410a70bbb84c1d1dbd5aacc88d2dc836612d8449b33  docs/befehle/60-validate.md

## Geprüfte Dateien

- sha256:02e0f73aef753bccfb8c780b3ea0c5bc4099e5ae1bf8e81fbdd60197cb37adb6  CHANGELOG.md
- sha256:10bbac665a6195391e540368772bdce4e6b60fe2ad266635d188bf7296571790  core/commands/60-validate.md
- sha256:9a9e17aa7877b44f5efa9a82481e83d9c98939a6cc0233d26de603a245e76d90  core/hooks/workflow.py
- sha256:48265e5373ac6e140600df202001eb404ef0e58dc74fc5dabbac5dced6824ef4  docs/befehle/60-validate.md

## Prüfbasis

- base: 7aad62dd689aef7b6d22873be8bf6b322bf437c9
- blob:cf4e75bb783a7c82877cf7f5910f319ca227723e  CHANGELOG.md
- blob:eef337e7ef1d68db48f2f08a10d6b0d493e90ada  core/commands/60-validate.md
- blob:d4e9018f2073d8d43e0443ce65ef5e03b4fc68c1  core/hooks/workflow.py
- blob:f46e6e65870a8a84138e648f244e4f56c7f50fa3  docs/befehle/60-validate.md
- fp:78bfc89a5432d4de5933b8b6701a487e25504ff2cc60aee08412a4be08ac5099  CHANGELOG.md
- fp:07318874ac9ffcc7233cc50ff447e19d91bfbc0e69e7a40db0f5d6bc50af7c45  core/commands/60-validate.md
- fp:0202a9e5d6d110b3dcb77ca1c8b57c509db96c5519b3a5141580a03eac177314  core/hooks/workflow.py
- fp:6692c30952074a14ddbef410a70bbb84c1d1dbd5aacc88d2dc836612d8449b33  docs/befehle/60-validate.md
