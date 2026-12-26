# Adversary Dialog — edit-gate-merge-base-loc
Spec: docs/specs/fast/edit-gate-merge-base-loc.md
Datum: 2026-12-26 09:38

## Checkliste
- [x] **AC-1:** Während eines laufenden `git merge` mit hereingeholten main-Änderungen zählt `_check_loc_delta` nur die Zeilen, die der Arbeitsstand gegenüber `MERGE_HEAD` hinzufügt; die von main hereingeholten Zeilen erzeugen keine Blockade (echtes Git-Repo, Test belegt). — Beleg: git diff HEAD
- [x] **AC-2:** Während eines laufenden `git rebase` mit Konflikt erzeugen die hereingeholten main-Änderungen keine Blockade, und die Messung bleibt bei `HEAD` (Schutztest im echten Git-Repo; das Überzählen aus dem Issue ließ sich im Rebase nicht nachstellen). — Beleg: Basis bleibt HEAD
- [x] **AC-3:** Ohne laufenden Merge/Rebase bleibt das Verhalten unverändert: gezählt wird `git diff HEAD`, die bestehenden LoC-Gate-Tests (#94, #96, #153, #294) bleiben grün. — Beleg: test_normal_state_counts_uncommitted_against_head
- [x] **AC-4:** Überschreitet der eigene Beitrag des Arbeitsstands im Merge-Zustand die Grenze, blockiert das Gate weiterhin (die Messung wird nicht ausgehebelt). — Beleg: 300 eigene Zeilen blockieren

## Dialog

### Runde 1
**Adversary:** AC-1/AC-4: Zaehlt der Merge wirklich gegen MERGE_HEAD, auch bei Konfliktdatei und im git-Worktree (MERGE_HEAD liegt dort im Worktree-Gitdir)?
**Implementierer:** Eigene Probe (Scratchpad probe.py): echtes Repo, Worktree, Merge mit Konflikt in src/app.py, main +600. `_loc_diff_base` liefert die SHA von MERGE_HEAD; `git diff <sha> --numstat` = 23, `git diff HEAD` = 603. Tests test_merge_state_ignores_lines_brought_in_from_main (AC-1) und test_merge_state_still_blocks_own_oversize (AC-4, 300 eigene Zeilen blockieren, Meldung "Produktiv 300/250") gruen.
Code reference: core/hooks/edit_gate.py:867

### Runde 2
**Adversary:** AC-2/AC-3 und Fail-open: Rebase unveraendert HEAD? Normalfall? Git-Fehler?
**Implementierer:** test_rebase_conflict_ignores_lines_brought_in_from_main (echter Rebase mit Konflikt, rebase-merge existiert) gruen; im Rebase existiert kein MERGE_HEAD, Basis bleibt HEAD. test_normal_state_counts_uncommitted_against_head gruen. Kein Git-Repo / nicht existierendes Verzeichnis liefert "HEAD" (Probe), Timeout/OSError werden gefangen. Gezielter Lauf test_loc_gate_*, test_gate_coverage, test_edit_gate*: 112 passed. Gesamtsuite per qa_gate --run brach nach 540 s Timeout bei ca. 35 Prozent ab (kein Fehlschlag, Zeitlimit).
Beobachtung: Im Merge zaehlt auch bereits committete eigene Branch-Arbeit (diff gegen MERGE_HEAD = alles, was der Branch gegenueber main addiert); gross gewachsene Branches koennen Konflikte nur mit Override loesen. Das entspricht der Spec (AC-4), ist aber eine Spec-Klarstellung (LOW).
Code reference: core/hooks/edit_gate.py:913

## Herkunft der Vorbedingungen

<!-- vom Prüfer auszufüllen, siehe `precondition_origins.py` -->

kein Sprachprofil konfiguriert (`precondition_origins.default_lang`)

## Verdict
**VERIFIED**

AC-1..4 durch echte Git-Repo-Tests und eigene Worktree-/Konflikt-Probe belegt. Gesamtsuite lief in qa_gate in Timeout (540 s, 35 Prozent ohne Fehler); gezielte 112 Tests gruen. LOW: Spec-Klarstellung, dass im Merge committete eigene Branch-Arbeit mitzaehlt.

## Geprüfte Dateien

- sha256:bc02fe09f647cc54f037627f0b22b118719000d3b1dee8a34c86ae91f0cee0e1  core/hooks/edit_gate.py

## Prüfbasis

- base: dda7b25a205f38e4065fd1da8dd78c20ec11f331
- blob:39711b5c871adac977b43cace373a95392de4254  core/hooks/edit_gate.py
- fp:b85e0f1d45fc83b403042ae1b9899089814119ff731e96dcec931701e254ced8  core/hooks/edit_gate.py

## Geprüfte Dateien

- sha256:bc02fe09f647cc54f037627f0b22b118719000d3b1dee8a34c86ae91f0cee0e1  core/hooks/edit_gate.py

## Prüfbasis

- base: dda7b25a205f38e4065fd1da8dd78c20ec11f331
- blob:39711b5c871adac977b43cace373a95392de4254  core/hooks/edit_gate.py
- fp:b85e0f1d45fc83b403042ae1b9899089814119ff731e96dcec931701e254ced8  core/hooks/edit_gate.py
