# Context: feat-444-ci-nachweis (Issue #444)

## Request Summary

Tickets, deren Nachweis nur die CI liefern kann (z. B. macOS-UI-Test auf dem
GitHub-Läufer), brauchen heute zweimal `override` vom PO:

1. **Commit vor Verdict:** Das Commit-Gate verlangt VERIFIED, VERIFIED verlangt
   den CI-Beleg, den CI-Beleg gibt es erst nach Commit + Push → zirkulär.
2. **AC nach Merge:** Ein AC „Lauf auf `main` liefert das Artefakt“ ist erst nach
   dem Merge belegbar; ein offener Checklistenpunkt macht `qa_gate --checklist`
   zu BROKEN.

Ziel (DoD): CI-only-Ticket kommt bis zum Merge ohne `override`; ein
Post-Merge-AC hält Phase 8 auf, nicht den Merge; Tests für beide Fälle.

## Related Files

| Datei | Stelle | Relevanz |
|-------|--------|----------|
| `core/hooks/bash_gate.py` | 2303 (Abschnitt 5, `_creates_commit`) | Commit-Gates 5a–5d |
| `core/hooks/bash_gate.py` | 2374–2401 (5c) | Verdict-Check in phase6/6b/7; feature-fast ausgenommen; Override-Token-Bypass; danach `_require_qa_run_stamp` |
| `core/hooks/bash_gate.py` | 1648–1660 `_creates_commit` | nur `git commit` und `git merge --continue` |
| `core/hooks/bash_gate.py` | 2183–2193 Git-Schnellweg | `git push` (auch auf main), `git merge`, alles ohne Commit → sofort `allow()` |
| `core/hooks/bash_gate.py` | 1855–1873, 1876ff. | `_require_qa_run_stamp`, `_require_dialog_evidence` |
| `core/hooks/adversary_dialog.py` | 126–140, 207–213, 251–253 | Checkliste: `- [x] … — Beweis:` / `- [ ] … — OFFEN`, „Offene Punkte: n / total“ |
| `core/hooks/adversary_dialog.py` | 63–123 `parse_spec_expected_behavior` | Punkte aus Expected Behavior + AC-N (`hook_utils.extract_ac_entries`) |
| `core/hooks/adversary_dialog.py` | 423–550 `validate_dialog_artifact_ex`, Schritt 2 (483–499) | jedes `- [ ]` → `content`-Fehler |
| `core/hooks/adversary_dialog.py` | 557–591 `dialog_verdict` | letztes Verdict gewinnt |
| `core/hooks/qa_gate.py` | 832–881 `_finish` | content-Fehler → `BROKEN:` + Exit 1; AMBIGUOUS über `dialog_verdict` |
| `core/hooks/hook_utils.py` | 726 | AC-Regex `^-\s+\*{0,2}AC-…[^:*]*\*{0,2}\s*:` — `- **AC-3 (nachgelagert):**` passt bereits |
| `core/hooks/workflow.py` | 3179–3194, 3225–3256, 4882–4889 | Übergangsprüfungen phase7/phase8 (Verdict, Dialog-Evidence, QA-Stempel, Evidence-Gate); #337 prüft beim Abschluss erneut |
| `scripts/ci_adversary_gate.py` + `.github/workflows/ci.yml` (Job `adversary-gate`) | | Serverseitig: jede geänderte Code-Datei eines PR braucht committeten, gestempelten Dialog → Merge-Schutz ohne VERIFIED existiert bereits in der CI |
| `scripts/ship.py` | 142/148, 268–330 | `current_branch()`, `default_branch()`; pusht nie auf Default-Branch ohne `--branch`; Merge per `gh pr merge` |
| `core/hooks/session_singleton_guard.py` 926, `hook_utils.py` 2490, `workflow.py` 5385 | | Branch- / origin/HEAD-Ermittlung (Wiederverwendung) |

## Existing Patterns

- Ausnahme vom Verdict-Check existiert schon für `feature-fast` (2379) → gleiche Stelle für die Ticket-Zweig-Lockerung.
- Override-Token (`override_token.has_valid_token`) ist der heutige Bypass — genau den will #444 vermeiden.
- `## Freigabe trotz AMBIGUOUS` (adversary_dialog 958–989) ist das Muster für „Pipeline nicht blockiert, aber markiert“.
- Phase-8-Prüfungen laufen zentral über `_validate_transition(data, "phase8_complete")`.

## Dependencies / Dependents

- Commit-Gate: alle Konsumenten-Projekte (Plugin-Hooks) — Änderung wirkt überall.
- Checklisten-Validator: lokal (`qa_gate`, `workflow.py phase`) **und** CI (`ci_adversary_gate.py`) — ein neuer Status muss in beiden gleich gelesen werden.
- Kein bestehendes Konzept „nachgelagert/post-merge/deferred“ im Code.

## Existing Specs

Keine Spec zum Thema; verwandt: #253 (Dialog-Evidence), #259 (Coverage-Gate), #325 (CI-Adversary-Gate), #337 (Abschluss-Recheck), #355 (merge --continue), #352 (MERGE_HEAD). #319 aus dem Issue ist ohne Bezug (Apostroph-Lücke in bash_gate).

## Tests (Muster)

- Schlank: `tests/test_merge_continue_gate_355.py:16-35` (tmp-Git-Repo, Workflow-JSON, Env `CLAUDE_PROJECT_DIR`/`OPENSPEC_ACTIVE_WORKFLOW`, bash_gate per Subprocess, Exit 2/0).
- Voll: `tests/test_adversary_evidence_gate_253.py:44-170` (`_make_worktree` mit echtem Branch `feat-253`, `_write_workflow(...)`, `_commit_gate`). Fixture-Repos ohne Remote → 5b überspringt still.
- Checkliste: `test_adversary_dialog_verdict.py`, `test_verdict_pipeline_77.py`, `test_qa_gate.py`, `test_ci_adversary_gate.py`, `test_complete_recheck_337.py`.

## Risks

1. **Aufweichen des Commit-Gates:** Commit ohne VERIFIED darf nie auf `main`/Default-Branch landen (auch nicht im Haupt-Ordner). Branch-Ermittlung muss bei detached HEAD / unbekanntem Default fail-closed sein.
2. **Merge-Lücke:** Lokal gated heute nichts `gh pr merge` oder `git push origin main`; der Schutz liegt allein in der CI (`adversary-gate`). Lockerung des lokalen Commits verschiebt die Last stärker auf diesen CI-Job → prüfen, ob ein lokaler Merge-Riegel (`gh pr merge` ohne VERIFIED) nötig ist.
3. **„nachgelagert“ als Schlupfloch:** Wenn jeder offene Punkt einfach „nachgelagert“ markiert wird, entfällt die Prüfung. Muss (a) nur aus der freigegebenen Spec stammen (AC-Label), nicht frei im Dialog setzbar sein, (b) beim Abschluss (phase8) hart abgehakt verlangt werden.
4. **Lokal/CI-Gleichlauf:** ci_adversary_gate darf einen PR mit nur nachgelagerten offenen Punkten nicht als BROKEN werten, sonst bleibt der Merge doch gesperrt.
5. Phase-8-Abschluss nach Merge: Workflow läuft nach Merge weiter bis zum Haken — Ablauf (`ship.py`, endstate) darf das nicht als „fertig“ melden.

## Analysis

**Type:** Feature (Gate-Änderung, hohes Risiko → Adversary mit 2 Dialog-Runden)

### Befunde, die den Plan prägen

1. Branch-Schutz von `main` in diesem Repo verlangt nur `tests`, `spec-gate`, `release-readiness` — **nicht** `adversary-gate`. Der CI-Job ist also kein Merge-Riegel. Wird der Commit ohne VERIFIED erlaubt, fehlt ohne Gegenmaßnahme jeder Riegel vor dem Merge → **lokaler Merge-Riegel gehört in den Umfang** (sonst wird die Lücke durch Teil A real; Konsumentenprojekte wie loose-ends haben ggf. gar keinen CI-Adversary-Job).
2. `ci.yml` läuft nur bei `pull_request` und Push auf main → CI-Nachweis braucht einen (Draft-)PR. Doku-Hinweis.
3. AMBIGUOUS für „nachgelagert“ scheidet aus: bash_gate 5c verlangt dann `adversary_ambiguous_override`, CI `## Freigabe trotz AMBIGUOUS` → wieder menschliche Freigabe.
4. `validate_dialog_artifact_ex` ist die gemeinsame Regelquelle für lokal und CI (`file_check`). CI kennt keinen Workflow-State → Spec über Dialog-Header `Spec: <pfad>` (render_dialog_artifact ~199) erreichen.
5. Dialogzeilen aus `parse_spec_expected_behavior` tragen den rohen AC-Text inkl. Label `AC-3 (nachgelagert)` → Abgleich ohne neuen Marker möglich.
6. 5b misst mit `os.getcwd()`; Branch-Prüfung muss `measure_root` (Worktree) nutzen.

### Varianten

| Variante | Prod-LoC | Dateien | Risiko | DoD |
|---|---|---|---|---|
| V1 nur A | ~45 | 1 | niedrig, öffnet Merge-Lücke | Teil 1 |
| V2 A + B per AMBIGUOUS | ~120 | 4 | braucht wieder Mensch | nein |
| V3 A + B VERIFIED-kompatibel + `nachweis` | ~220 | 4 | mittel | ja |
| **V3+R** V3 + lokaler Merge-Riegel (`gh pr merge`, `ship.py --merge`) | ~260 | 4 | mittel | ja, ohne neue Lücke |

**Entscheidung (Tech Lead): V3+R.** Begründung: Teil A ist nur sicher, wenn der Merge ohne VERIFIED an anderer Stelle gesperrt bleibt; der Server-Check ist hier nicht Pflicht und fehlt in Konsumentenprojekten. Der Riegel ist klein (Befehlserkennung in bash_gate, gleiche Verdict-Logik wie 5c). `adversary-gate` als Pflicht-Check auf GitHub ist ein eigenes Ticket (Einstellung, wirkt auf alle PRs, eigene Prüfung nötig).

### Technical Approach

**Teil A (bash_gate.py 5c):** neuer Zweig neben der feature-fast-Ausnahme: Phase ∈ {phase6_implement, phase6b_adversary}, Verdict leer (nicht BROKEN, nicht AMBIGUOUS), aktueller Zweig in `measure_root` ist Ticket-Zweig → kein Verdict-Block. Ticket-Zweig fail-closed: `git symbolic-ref -q --short HEAD` muss gelingen; Default-Branch aus `refs/remotes/origin/HEAD`; fehlt er → nur `main`/`master` gelten als geschützt? Nein: fehlt er → blocken (fail-closed). Zweig ≠ Default und ∉ {main, master}. `_require_qa_run_stamp` bleibt. Override-Token bleibt. Hinweiszeile auf stderr: „Commit ohne Adversary-Verdict auf Ticket-Zweig erlaubt (#444); Übernahme in main bleibt gesperrt“.

**Riegel (bash_gate):** Befehl enthält `gh pr merge` oder `ship.py` mit `--merge` → bei aktivem Workflow (nicht feature-fast) in phase ≤ phase6b_adversary bzw. ohne VERIFIED-Verdict blocken (Override-Token als Notbremse). Muss vor dem Git-Schnellweg greifen (gh ist kein git-Befehl, läuft ohnehin bis `allow()`; ship.py ebenso).

**Teil B:**
- `hook_utils`/`adversary_dialog`: `deferred_labels(spec_path)` → Menge der AC-IDs mit `(nachgelagert)` im Label.
- Gerüst (`scaffold_dialog_artifact`/`render_dialog_artifact`): nachgelagerte Punkte als `- [ ] … — NACHGELAGERT`.
- `validate_dialog_artifact_ex` Schritt 2: offene Zeilen, deren AC-ID in `deferred_labels(Spec aus Header)` liegt, zählen nicht als content-Fehler; mindestens ein bewiesener Punkt nötig; Meldung nennt „n nachgelagert offen“. Ohne Spec/unlesbar → keine Ausnahme. Rückgabetyp unverändert → qa_gate und ci_adversary_gate laufen gleich.
- `workflow.py nachweis AC-<n> '<beleg>'` → `post_merge_evidence` im State; leerer/zu kurzer Beleg und nicht-nachgelagerte AC abgelehnt.
- `_validate_transition(phase8_complete)` (beide Zweige, ~3179 und ~3253): `post_merge_problem(data)` blockt, solange ein nachgelagertes AC der `spec_file` keinen Beleg hat.

### Affected Files

| Datei | Change |
|---|---|
| core/hooks/bash_gate.py | MODIFY (5c-Ausnahme, Merge-Riegel) |
| core/hooks/adversary_dialog.py | MODIFY (deferred_labels, Gerüst, Validator) |
| core/hooks/workflow.py | MODIFY (`nachweis`, phase8-Prüfung) |
| core/hooks/hook_utils.py | MODIFY ggf. (Branch-Helfer) |
| tests/test_ci_nachweis_444.py | CREATE |
| docs/arbeitsweise.md o. ä., CHANGELOG.md, plugin.json | MODIFY |

### Dependencies

Wirkt in allen Konsumentenprojekten (Plugin-Hooks) und in der CI (gemeinsamer Validator).

### Open Questions

Keine Produktfrage. Folge-Ticket: `adversary-gate` als Pflicht-Check auf GitHub.
