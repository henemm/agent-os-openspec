---
entity_id: feat-444-ci-nachweis
type: feature
created: 2026-12-05
updated: 2026-12-05
status: draft
version: "1.0"
workflow: feat-444-ci-nachweis
tags: [hooks, gate, commit-gate, adversary, ci, nachweis]
---

# CI-Nachweis ohne override: Commit auf Ticket-Zweig, Merge-Riegel, nachgelagerte ACs (#444)

## Approval

- [ ] Approved

## Purpose

Tickets, deren Nachweis nur die CI liefern kann (etwa ein macOS-UI-Test auf dem GitHub-Läufer), brauchen heute zweimal `override`: einmal für den Commit vor dem Verdict (das Verdict braucht den CI-Beleg, den es erst nach Commit und Push gibt) und einmal für ein AC, das erst nach dem Merge belegbar ist. Diese Änderung erlaubt den Commit ohne Verdict nur auf einem Ticket-Zweig, sperrt dafür den Merge ohne VERIFIED lokal ab und führt ein AC-Label `(nachgelagert)` ein, das erst Phase 8 aufhält, nicht den Merge.

## Source

- **File:** `core/hooks/bash_gate.py`, `core/hooks/adversary_dialog.py`, `core/hooks/workflow.py`
- **Identifier:** `bash_gate` Abschnitt 5c (Verdict-Prüfung beim Commit) plus neuer Merge-Riegel; `deferred_labels`, `render_dialog_artifact`, `validate_dialog_artifact_ex`; `workflow.py nachweis`, `_validate_transition` (Ziel `phase8_complete`)

## Dependencies

| Entity | Type | Purpose |
|--------|------|---------|
| `_creates_commit`, `_require_qa_run_stamp`, `override_token.has_valid_token` | bash_gate | Bleiben unverändert; Stempel-Prüfung und Notbremse gelten weiter |
| `hook_utils.extract_ac_entries` (AC-Regex) | function | Erkennt `- **AC-3 (nachgelagert):**` bereits; Basis für `deferred_labels` |
| `adversary_dialog.dialog_verdict`, `parse_spec_expected_behavior` | functions | Verdict-Lesen und Gerüst-Punkte; Gerüst bekommt den Zusatz NACHGELAGERT |
| `qa_gate.py --checklist`, `scripts/ci_adversary_gate.py` | scripts | Rufen `validate_dialog_artifact_ex` auf; Gleichlauf lokal und CI ohne eigene Änderung |
| `scripts/ship.py` | script | Merge per `gh pr merge`; Befehlsform `ship.py … --merge` wird vom Riegel erkannt |
| `git symbolic-ref`, `refs/remotes/origin/HEAD` | git | Zweig- und Default-Branch-Ermittlung (fail-closed) |
| `tests/test_adversary_evidence_gate_253.py`, `tests/test_merge_continue_gate_355.py` | tests | Muster für Worktree- und Gate-Tests; müssen grün bleiben |

## Scope

### Affected Files

| File | Change Type | Description |
|------|-------------|-------------|
| core/hooks/bash_gate.py | MODIFY | 5c-Ausnahme für Ticket-Zweige; Merge-Riegel für `gh pr merge` und `ship.py --merge` |
| core/hooks/adversary_dialog.py | MODIFY | `deferred_labels`; Gerüst mit NACHGELAGERT; Validator Schritt 2 |
| core/hooks/workflow.py | MODIFY | Befehl `nachweis`; phase8-Prüfung in beiden Zweigen von `_validate_transition` |
| core/hooks/hook_utils.py | MODIFY | Nur falls ein Branch-Helfer dort sauberer liegt (kein Zwang) |
| tests/test_ci_nachweis_444.py | CREATE | Neue Tests (RED vor der Umsetzung) |
| docs/arbeitsweise.md | MODIFY | Kurzabschnitt zu CI-Nachweis, nachgelagerten ACs und `nachweis` |
| CHANGELOG.md | MODIFY | Eintrag zu #444 |
| .claude-plugin/plugin.json | MODIFY | Minor-Version 4.32.5 auf 4.33.0 |

### Estimated Changes

- Files: 8
- LoC: +~260/-~5 Code, +~450 Tests

Nicht im Umfang: ein Riegel für `git push origin main`; `adversary-gate` als GitHub-Pflicht-Check (Folge-Ticket); Änderungen am Dialog nach dem Merge.

## Implementation Details

**Teil A, Commit ohne Verdict (bash_gate 5c).** Neben der bestehenden feature-fast-Ausnahme kommt ein Zweig: Ist die Phase `phase6_implement` oder `phase6b_adversary`, der Workflow nicht feature-fast und das Verdict leer, entfällt der Verdict-Block, wenn der aktuelle Zweig ein Ticket-Zweig ist. BROKEN und AMBIGUOUS verhalten sich wie bisher; `phase7_validate` ist ausgenommen. Ticket-Zweig heißt, ermittelt im Worktree-Wurzelverzeichnis `measure_root` (nicht `os.getcwd()`):

1. `git symbolic-ref -q --short HEAD` gelingt (detached HEAD: blocken).
2. Der Default-Branch ist aus `refs/remotes/origin/HEAD` ermittelbar (sonst blocken, fail-closed).
3. Der Zweig ist weder der Default-Branch noch `main` oder `master`.

`_require_qa_run_stamp` und der Override-Token bleiben unverändert. Beim Erlauben schreibt das Gate einen Hinweis auf stderr (Commit ohne Adversary-Verdict auf Ticket-Zweig erlaubt, Übernahme in main bleibt gesperrt).

**Riegel R, Merge.** Enthält der Befehl `gh pr merge` oder `ship.py` mit `--merge`, blockt `bash_gate`, solange ein aktiver Workflow (nicht feature-fast) in `phase6_implement`, `phase6b_adversary` oder `phase7_validate` steht und kein VERIFIED-Verdict hat (dieselben Phasen wie die Verdict-Prüfung in 5c; davor entsteht kein Code-Commit, danach ist VERIFIED Pflicht). AMBIGUOUS gilt nur mit Override wie in 5c. Der Override-Token ist die Notbremse. Ohne aktiven Workflow bleibt der Befehl frei. Hintergrund: Der Branch-Schutz verlangt den CI-Job `adversary-gate` nicht, und Konsumentenprojekte haben ihn womöglich gar nicht; ohne diesen Riegel würde Teil A eine echte Merge-Lücke öffnen.

**Teil B, nachgelagerte ACs.**

1. `deferred_labels(spec_path)` liefert die AC-IDs, deren Label `(nachgelagert)` enthält (Beispiel: `- **AC-3 (nachgelagert):** …`).
2. Das Dialog-Gerüst schreibt solche Punkte als `- [ ] … — NACHGELAGERT`.
3. `validate_dialog_artifact_ex`, Schritt 2: Eine offene Zeile, deren AC-ID in `deferred_labels` der Spec aus dem Dialog-Header `Spec:` liegt, ist kein content-Fehler. Mindestens ein bewiesener Punkt ist weiter nötig. Die Meldung nennt „n nachgelagert offen“. Fehlt die Spec, ist sie unlesbar oder hat die Zeile kein nachgelagertes Spec-Gegenstück, bleibt es ein content-Fehler wie bisher. Der Rückgabetyp bleibt gleich; `qa_gate --checklist` und `scripts/ci_adversary_gate.py` verhalten sich deshalb gleich, ohne AMBIGUOUS und ohne Freigabe.
4. `workflow.py nachweis AC-<n> '<beleg>'` schreibt `post_merge_evidence` in den Workflow-State. Abgelehnt wird bei leerem oder zu kurzem Beleg (unter 10 Zeichen) und wenn das AC in der `spec_file` nicht als nachgelagert markiert ist.
5. Der Übergang nach `phase8_complete` blockt in beiden Pfaden von `_validate_transition` (normal und feature-fast, auch `complete` und der #337-Recheck) mit dem Klartext „AC-3 nachgelagert, noch ohne Nachweis“, solange ein nachgelagertes AC der `spec_file` keinen Beleg hat. Übergänge vor phase8 bleiben unberührt.

**Doku.** `docs/arbeitsweise.md`: ein CI-Nachweis braucht einen (Draft-)PR, weil `ci.yml` nur bei Pull Requests und Pushes auf main läuft; nachgelagerte ACs; der Befehl `nachweis`.

## Expected Behavior

- **Input:** Commit-, Merge- und Übergangsbefehle im aktiven Workflow; Spec mit optionalem Label `(nachgelagert)`; Dialog-Artefakt mit Header `Spec:`.
- **Output:** Commit auf einem Ticket-Zweig in phase6/6b ohne Verdict erlaubt; Merge ohne VERIFIED gesperrt; offene nachgelagerte Punkte machen die Checkliste nicht BROKEN; phase8 wartet auf den Nachweis.
- **Side effects:** `post_merge_evidence` im Workflow-State; Hinweiszeile auf stderr beim Commit-Zweig.

## Known Limitations

- Der CI-Nachweis braucht einen (Draft-)PR; ohne PR läuft keine CI.
- `git push origin main` bleibt ungesperrt (eigenes Folge-Ticket, zusammen mit `adversary-gate` als GitHub-Pflicht-Check).
- Ohne `refs/remotes/origin/HEAD` (etwa Repo ohne Remote) bleibt der Commit ohne Verdict gesperrt (gewollt, fail-closed).
- Das Label `(nachgelagert)` zählt nur in der freigegebenen Spec; der Spec-Freeze (#230) verhindert nachträgliches Setzen.
- Der Merge-Riegel erkennt `gh pr merge` und `ship.py --merge` nach Shell-Zerlegung (Anführungszeichen, Escapes, Zeilenfortsetzung, `bash -c`/`sh -c`/`eval`, Variablen wie `$G pr merge`). Erzeugen Befehle das Wort erst zur Laufzeit (etwa `$(printf 'mer''ge')`), sieht der Riegel das nicht; vorsätzliche Umgehung ist nicht Ziel des Riegels (Absicherung serverseitig in #732).
- Fehlt die `spec_file` eines Alt-Workflows oder ist sie unlesbar, blockt der Abschluss (fail-closed); Ausweg: Spec wiederherstellen oder Workflow zurücksetzen.

## Test Plan

### Automated Tests (TDD RED)

Neue Datei `tests/test_ci_nachweis_444.py`. Gate-Tests mit echtem Git-Worktree und Workflow-JSON (Muster #253, #355); für den Default-Branch wird `refs/remotes/origin/HEAD` per `git symbolic-ref` auf einen lokalen Fake-Remote-Zweig gesetzt. Der CI-Gleichlauf läuft über `scripts/ci_adversary_gate.py` und `validate_dialog_artifact_ex` mit `file_check`.

- [ ] Test 1: GIVEN phase6, Ticket-Zweig, leeres Verdict WHEN `git commit` THEN erlaubt mit Hinweis auf stderr
- [ ] Test 2: GIVEN main, master, Default-Branch, detached HEAD oder kein origin/HEAD WHEN `git commit` THEN blockt
- [ ] Test 3: GIVEN BROKEN, AMBIGUOUS ohne Override oder phase7 WHEN `git commit` THEN blockt
- [ ] Test 4: GIVEN ein Workflow ohne VERIFIED WHEN `gh pr merge` oder `ship.py --merge` THEN blockt; mit VERIFIED, ohne Workflow oder feature-fast THEN frei
- [ ] Test 5: GIVEN Spec mit nachgelagertem AC WHEN Gerüst und Validator laufen (lokal und CI) THEN NACHGELAGERT-Zeile, kein content-Fehler, Meldung „n nachgelagert offen“
- [ ] Test 6: GIVEN Marker ohne Spec-Gegenstück oder fehlende Spec WHEN Validator THEN content-Fehler
- [ ] Test 7: GIVEN `workflow.py nachweis` WHEN gültig, zu kurz oder AC nicht nachgelagert THEN Beleg gespeichert bzw. abgelehnt
- [ ] Test 8: GIVEN offenes nachgelagertes AC WHEN Übergang nach phase8 (beide Pfade, `complete`, Recheck) THEN blockt mit Klartext; mit Beleg erlaubt; frühere Übergänge unberührt

Regressionslauf: `pytest tests/` (insbesondere #253, #355, #337, `test_ci_adversary_gate.py`, `test_qa_gate.py`).

## Definition of Done

Fertig ist diese Änderung, wenn:

- [ ] Jede Acceptance Criterion unten ist durch einen automatischen Test belegt
- [ ] Ein Ticket, dessen Nachweis nur die CI liefert, kommt ohne `override` bis zum Merge; ein Nachweis nach dem Merge hält Phase 8 auf, nicht den Merge
- [ ] Ein Merge ohne VERIFIED ist lokal weiter gesperrt
- [ ] Keine bestehende Funktion ist dabei kaputtgegangen (Regressionslauf grün)
- [ ] Version 4.33.0 veröffentlicht ist

## Acceptance Criteria

- **AC-1:** Given Workflow in phase6_implement (nicht feature-fast), leeres Verdict, gestempelter QA-Lauf, Ticket-Zweig mit ermittelbarem Default-Branch / When `git commit` läuft / Then erlaubt das Commit-Gate den Commit und schreibt einen Hinweis auf stderr
  - Test: tests/test_ci_nachweis_444.py::test_commit_auf_ticket_zweig_ohne_verdict_erlaubt
- **AC-2:** Given dieselbe Lage in phase6b_adversary / When `git commit` läuft / Then erlaubt das Gate den Commit
  - Test: tests/test_ci_nachweis_444.py::test_commit_in_phase6b_ohne_verdict_erlaubt
- **AC-3:** Given Zweig `main` oder `master` / When `git commit` ohne Verdict läuft / Then blockt das Gate (Exit 2)
  - Test: tests/test_ci_nachweis_444.py::test_commit_auf_main_und_master_blockt
- **AC-4:** Given `refs/remotes/origin/HEAD` zeigt auf einen anderen Default-Branch (etwa `develop`) und der aktuelle Zweig ist dieser / When `git commit` ohne Verdict läuft / Then blockt das Gate
  - Test: tests/test_ci_nachweis_444.py::test_commit_auf_default_branch_blockt
- **AC-5:** Given detached HEAD / When `git commit` ohne Verdict läuft / Then blockt das Gate
  - Test: tests/test_ci_nachweis_444.py::test_commit_bei_detached_head_blockt
- **AC-6:** Given kein `refs/remotes/origin/HEAD` (Default-Branch nicht ermittelbar) / When `git commit` ohne Verdict auf einem Zweig außer main läuft / Then blockt das Gate (fail-closed)
  - Test: tests/test_ci_nachweis_444.py::test_commit_ohne_origin_head_blockt
- **AC-7:** Given Verdict BROKEN, oder AMBIGUOUS ohne Override / When `git commit` auf einem Ticket-Zweig läuft / Then blockt das Gate wie bisher
  - Test: tests/test_ci_nachweis_444.py::test_commit_bei_broken_und_ambiguous_blockt
- **AC-8:** Given Workflow in phase7_validate ohne Verdict, Ticket-Zweig / When `git commit` läuft / Then blockt das Gate (phase7 ist von der Lockerung ausgenommen)
  - Test: tests/test_ci_nachweis_444.py::test_commit_in_phase7_ohne_verdict_blockt
- **AC-9:** Given Workflow in phase6_implement/phase6b_adversary ohne Verdict / When `git commit` läuft / Then gilt die Ausnahme nur, wenn Arbeitsverzeichnis und Worktree-Wurzelverzeichnis `measure_root` zum selben Repo gehören, beide auf demselben Ticket-Zweig stehen und der Befehl das Ziel nicht umlenkt (`-C`, `--git-dir`, `--work-tree`, `GIT_DIR=`, `GIT_WORK_TREE=`, `cd`, `pushd`); ein Arbeitsverzeichnis in einem fremden Repo (etwa auf `main`) oder außerhalb jedes Repos blockt wie bisher, ein Unterordner des Worktrees ist frei
  - Test: tests/test_ci_nachweis_444.py::test_zweig_wird_im_measure_root_ermittelt
- **AC-10:** Given Workflow in phase6_implement, phase6b_adversary oder phase7_validate ohne VERIFIED-Verdict (nicht feature-fast) / When der Befehl `gh pr merge` läuft / Then blockt `bash_gate` (Exit 2)
  - Test: tests/test_ci_nachweis_444.py::test_gh_pr_merge_ohne_verified_blockt
- **AC-11:** Given Workflow in phase6_implement, phase6b_adversary oder phase7_validate ohne VERIFIED-Verdict / When `ship.py … --merge` läuft / Then blockt `bash_gate`
  - Test: tests/test_ci_nachweis_444.py::test_ship_merge_ohne_verified_blockt
- **AC-12:** Given Workflow mit VERIFIED-Verdict, oder ohne aktiven Workflow, oder feature-fast / When `gh pr merge` oder `ship.py --merge` läuft / Then lässt `bash_gate` den Befehl durch
  - Test: tests/test_ci_nachweis_444.py::test_merge_mit_verified_ohne_workflow_und_feature_fast_frei
- **AC-13:** Given gültiger Override-Token und Workflow ohne VERIFIED / When `gh pr merge` läuft / Then lässt `bash_gate` den Befehl durch (Notbremse); AMBIGUOUS braucht denselben Override wie in 5c
  - Test: tests/test_ci_nachweis_444.py::test_merge_riegel_override_und_ambiguous
- **AC-14:** Given Spec mit `- **AC-3 (nachgelagert):** …` und `- **AC-1:** …` / When `deferred_labels(spec_path)` läuft / Then enthält das Ergebnis genau `AC-3`
  - Test: tests/test_ci_nachweis_444.py::test_deferred_labels_liefert_nachgelagerte_ids
- **AC-15:** Given Spec mit nachgelagertem AC / When das Dialog-Gerüst erzeugt wird / Then steht der Punkt als `- [ ] … — NACHGELAGERT`
  - Test: tests/test_ci_nachweis_444.py::test_geruest_markiert_nachgelagerte_punkte
- **AC-16:** Given Dialog mit Header `Spec: <pfad>`, mindestens einem bewiesenen Punkt und einer offenen Zeile zu einem nachgelagerten AC / When `validate_dialog_artifact_ex` und `qa_gate --checklist` laufen / Then ist das Ergebnis gültig und die Meldung nennt „n nachgelagert offen“
  - Test: tests/test_ci_nachweis_444.py::test_validator_nachgelagert_offen_ist_gueltig
- **AC-17:** Given derselbe Dialog / When `scripts/ci_adversary_gate.py` (CI-Pfad mit `file_check`) läuft / Then bewertet es den Dialog gleich wie lokal (gültig, kein AMBIGUOUS, keine Freigabe nötig)
  - Test: tests/test_ci_nachweis_444.py::test_ci_gate_gleichlauf_mit_nachgelagert
- **AC-18:** Given Dialog, in dem alle Punkte nachgelagert offen sind und keiner bewiesen ist / When der Validator läuft / Then ist das ein content-Fehler (mindestens ein bewiesener Punkt nötig)
  - Test: tests/test_ci_nachweis_444.py::test_validator_ohne_bewiesenen_punkt_ist_fehler
- **AC-19:** Given offene Zeile mit AC-ID, die in der Spec nicht als nachgelagert markiert ist (Marker ohne Spec-Gegenstück) / When der Validator läuft / Then ist das ein content-Fehler
  - Test: tests/test_ci_nachweis_444.py::test_marker_ohne_spec_gegenstueck_ist_fehler
- **AC-20:** Given Dialog-Header verweist auf eine fehlende oder unlesbare Spec / When der Validator läuft / Then gibt es keine Ausnahme, offene Zeilen sind content-Fehler wie bisher
  - Test: tests/test_ci_nachweis_444.py::test_fehlende_spec_keine_ausnahme
- **AC-21:** Given nachgelagertes AC-3 in der `spec_file` / When `workflow.py nachweis AC-3 '<beleg mit mindestens 10 Zeichen>'` läuft / Then steht der Beleg unter `post_merge_evidence` im Workflow-State
  - Test: tests/test_ci_nachweis_444.py::test_nachweis_speichert_beleg
- **AC-22:** Given derselbe Workflow / When `nachweis` mit leerem oder kürzerem Beleg als 10 Zeichen aufgerufen wird / Then lehnt der Befehl ab und der State bleibt unverändert
  - Test: tests/test_ci_nachweis_444.py::test_nachweis_lehnt_leeren_und_kurzen_beleg_ab
- **AC-23:** Given AC-1 ist in der `spec_file` nicht nachgelagert / When `workflow.py nachweis AC-1 '<langer beleg>'` läuft / Then lehnt der Befehl ab
  - Test: tests/test_ci_nachweis_444.py::test_nachweis_lehnt_nicht_nachgelagertes_ac_ab
- **AC-24:** Given nachgelagertes AC ohne Beleg / When der Übergang nach `phase8_complete` (normaler Pfad) versucht wird / Then blockt er mit „AC-3 nachgelagert, noch ohne Nachweis“
  - Test: tests/test_ci_nachweis_444.py::test_phase8_blockt_ohne_nachweis
- **AC-25:** Given nachgelagertes AC ohne Beleg / When der feature-fast-Pfad, `complete` oder der #337-Recheck nach phase8 versucht wird / Then blockt auch dort dieselbe Meldung
  - Test: tests/test_ci_nachweis_444.py::test_phase8_feature_fast_complete_und_recheck_blocken
- **AC-26:** Given alle nachgelagerten ACs haben einen Beleg, oder die Spec hat keine / When der Übergang nach phase8 versucht wird / Then ist er (bei sonst erfüllten Bedingungen) erlaubt
  - Test: tests/test_ci_nachweis_444.py::test_phase8_erlaubt_mit_nachweis_und_ohne_nachgelagerte
- **AC-27:** Given nachgelagertes AC ohne Beleg / When Übergänge vor phase8 (etwa nach phase7_validate) laufen / Then bleiben sie davon unberührt
  - Test: tests/test_ci_nachweis_444.py::test_fruehere_uebergaenge_unberuehrt
- **AC-28:** Given die Auslieferung / When `docs/arbeitsweise.md`, CHANGELOG und Plugin-Version geprüft werden / Then beschreibt die Doku CI-Nachweis mit (Draft-)PR, nachgelagerte ACs und den Befehl `nachweis`, CHANGELOG nennt #444 und `.claude-plugin/plugin.json` steht auf 4.33.0
  - Test: tests/test_ci_nachweis_444.py::test_doku_changelog_und_version_444

## Architektur-Entscheidung (ADR)

- **ADR-Nr.:** keine
- **Rationale:** Erweiterung bestehender Gates (5c, Validator, Übergangsprüfung) nach vorhandenem Muster; der Merge-Riegel nutzt dieselbe Verdict-Logik, keine neue Struktur- oder Technikentscheidung. Dass `adversary-gate` als GitHub-Pflicht-Check kommt, ist ein eigenes Folge-Ticket.

## Changelog

- 2026-12-05: Initial spec created
- 2026-12-05: AC-9 präzisiert (Ausnahme nur bei gleichem Repo, gleichem Ticket-Zweig, ohne Umlenkung; Befund F002/F104 der Gegenprüfung), Known Limitations ergänzt (Riegel-Grenze, fehlende Spec)
