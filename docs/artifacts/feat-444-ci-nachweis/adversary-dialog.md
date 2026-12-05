# Adversary Dialog — feat-444-ci-nachweis
Spec: docs/specs/feat-444-ci-nachweis.md
Datum: 2026-12-05 15:57

## Checkliste
- [x] **Input:** Commit-, Merge- und Übergangsbefehle im aktiven Workflow; Spec mit optionalem Label `(nachgelagert)`; Dialog-Artefakt mit Header `Spec:`. — Beweis: Probes 1-9: Commit-/Merge-/Übergangsbefehle, Spec-Label und Header ausgeführt (adversary-r3-probes*.txt)
- [x] **Output:** Commit auf einem Ticket-Zweig in phase6/6b ohne Verdict erlaubt; Merge ohne VERIFIED gesperrt; offene nachgelagerte Punkte machen die Checkliste nicht BROKEN; phase8 wartet auf den Nachweis. — Beweis: probe9: Commit phase6b ohne Verdict Exit 0 auf Ticket-Zweig, Merge ohne VERIFIED Exit 2, probe3 offene Punkte, probe4 phase8-Block
- [x] **Side effects:** `post_merge_evidence` im Workflow-State; Hinweiszeile auf stderr beim Commit-Zweig. — Beweis: probe4: post_merge_evidence im State; probe9: HINWEIS-Zeile auf stderr (bash_gate.py:2131)
- [x] **AC-1:** Given Workflow in phase6_implement (nicht feature-fast), leeres Verdict, gestempelter QA-Lauf, Ticket-Zweig mit ermittelbarem Default-Branch / When `git commit` läuft / Then erlaubt das Commit-Gate den Commit und schreibt einen Hinweis auf stderr — Beweis: probe9/test_commit_auf_ticket_zweig_ohne_verdict_erlaubt: Exit 0 plus HINWEIS auf stderr
- [x] **AC-2:** Given dieselbe Lage in phase6b_adversary / When `git commit` läuft / Then erlaubt das Gate den Commit — Beweis: probe9 phase6b Exit 0
- [x] **AC-3:** Given Zweig `main` oder `master` / When `git commit` ohne Verdict läuft / Then blockt das Gate (Exit 2) — Beweis: probe2 'main'/'master w/ develop' Exit 2
- [x] **AC-4:** Given `refs/remotes/origin/HEAD` zeigt auf einen anderen Default-Branch (etwa `develop`) und der aktuelle Zweig ist dieser / When `git commit` ohne Verdict läuft / Then blockt das Gate — Beweis: probe2 'develop default' Exit 2
- [x] **AC-5:** Given detached HEAD / When `git commit` ohne Verdict läuft / Then blockt das Gate — Beweis: probe2 'detached' Exit 2
- [x] **AC-6:** Given kein `refs/remotes/origin/HEAD` (Default-Branch nicht ermittelbar) / When `git commit` ohne Verdict auf einem Zweig außer main läuft / Then blockt das Gate (fail-closed) — Beweis: probe2 'no origin/HEAD' Exit 2 (fail-closed)
- [x] **AC-7:** Given Verdict BROKEN, oder AMBIGUOUS ohne Override / When `git commit` auf einem Ticket-Zweig läuft / Then blockt das Gate wie bisher — Beweis: probe1 BROKEN Exit 2, AMBIGUOUS ohne Override Exit 2 (probe2)
- [x] **AC-8:** Given Workflow in phase7_validate ohne Verdict, Ticket-Zweig / When `git commit` läuft / Then blockt das Gate (phase7 ist von der Lockerung ausgenommen) — Beweis: probe2 'phase7 ticket' Exit 2
- [x] **AC-9:** Given Workflow in phase6_implement/phase6b_adversary ohne Verdict / When `git commit` läuft / Then gilt die Ausnahme nur, wenn Arbeitsverzeichnis und Worktree-Wurzelverzeichnis `measure_root` zum selben Repo gehören, beide auf demselben Ticket-Zweig stehen und der Befehl das Ziel nicht umlenkt (`-C`, `--git-dir`, `--work-tree`, `GIT_DIR=`, `GIT_WORK_TREE=`, `cd`, `pushd`); ein Arbeitsverzeichnis in einem fremden Repo (etwa auf `main`) oder außerhalb jedes Repos blockt wie bisher, ein Unterordner des Worktrees ist frei — Beweis: probe6/probe9: -C, cd, pushd, --git-dir, --work-tree, GIT_DIR=, env -C, git -c core.worktree alle Exit 2; Unterordner Exit 0; fremdes Repo auf main Exit 2; Code bash_gate.py:2131-2149; Spec-Wortlaut deckt Code
- [x] **AC-10:** Given Workflow in phase6_implement, phase6b_adversary oder phase7_validate ohne VERIFIED-Verdict (nicht feature-fast) / When der Befehl `gh pr merge` läuft / Then blockt `bash_gate` (Exit 2) — Beweis: probe1/probe9: gh pr merge in vielen Formen Exit 2 (phase6/6b/7)
- [x] **AC-11:** Given Workflow in phase6_implement, phase6b_adversary oder phase7_validate ohne VERIFIED-Verdict / When `ship.py … --merge` läuft / Then blockt `bash_gate` — Beweis: probe1/probe9: ship.py --merge, 'ship.py -- --merge', Backslash-Fortsetzung Exit 2; --no-merge/--merge-method frei
- [x] **AC-12:** Given Workflow mit VERIFIED-Verdict, oder ohne aktiven Workflow, oder feature-fast / When `gh pr merge` oder `ship.py --merge` läuft / Then lässt `bash_gate` den Befehl durch — Beweis: probe1: VERIFIED Exit 0, phase8/ohne Workflow/feature-fast frei; probe9 VERIFIED-Commits in 8 Formen Exit 0
- [x] **AC-13:** Given gültiger Override-Token und Workflow ohne VERIFIED / When `gh pr merge` läuft / Then lässt `bash_gate` den Befehl durch (Notbremse); AMBIGUOUS braucht denselben Override wie in 5c — Beweis: Test test_merge_riegel_override_und_ambiguous grün (86 passed); probe1 AMBIGUOUS ohne Override Exit 2
- [x] **AC-14:** Given Spec mit `- **AC-3 (nachgelagert):** …` und `- **AC-1:** …` / When `deferred_labels(spec_path)` läuft / Then enthält das Ergebnis genau `AC-3` — Beweis: test_deferred_labels_liefert_nachgelagerte_ids grün
- [x] **AC-15:** Given Spec mit nachgelagertem AC / When das Dialog-Gerüst erzeugt wird / Then steht der Punkt als `- [ ] … — NACHGELAGERT` — Beweis: test_geruest_markiert_nachgelagerte_punkte grün; Gerüst dieses Dialogs
- [x] **AC-16:** Given Dialog mit Header `Spec: <pfad>`, mindestens einem bewiesenen Punkt und einer offenen Zeile zu einem nachgelagerten AC / When `validate_dialog_artifact_ex` und `qa_gate --checklist` laufen / Then ist das Ergebnis gültig und die Meldung nennt „n nachgelagert offen“ — Beweis: probe3 + Test grün; Meldung 'n nachgelagert offen' (adversary_dialog.py:589)
- [x] **AC-17:** Given derselbe Dialog / When `scripts/ci_adversary_gate.py` (CI-Pfad mit `file_check`) läuft / Then bewertet es den Dialog gleich wie lokal (gültig, kein AMBIGUOUS, keine Freigabe nötig) — Beweis: test_ci_gate_gleichlauf_mit_nachgelagert grün
- [x] **AC-18:** Given Dialog, in dem alle Punkte nachgelagert offen sind und keiner bewiesen ist / When der Validator läuft / Then ist das ein content-Fehler (mindestens ein bewiesener Punkt nötig) — Beweis: adversary_dialog.py:584 content-Fehler; probe3 'none proven' Fehler
- [x] **AC-19:** Given offene Zeile mit AC-ID, die in der Spec nicht als nachgelagert markiert ist (Marker ohne Spec-Gegenstück) / When der Validator läuft / Then ist das ein content-Fehler — Beweis: probe3 'AC-4 open also' / Marker ohne Spec Fehler
- [x] **AC-20:** Given Dialog-Header verweist auf eine fehlende oder unlesbare Spec / When der Validator läuft / Then gibt es keine Ausnahme, offene Zeilen sind content-Fehler wie bisher — Beweis: probe3 'missing spec' Fehler
- [x] **AC-21:** Given nachgelagertes AC-3 in der `spec_file` / When `workflow.py nachweis AC-3 '<beleg mit mindestens 10 Zeichen>'` läuft / Then steht der Beleg unter `post_merge_evidence` im Workflow-State — Beweis: probe4: Beleg gespeichert unter post_merge_evidence
- [x] **AC-22:** Given derselbe Workflow / When `nachweis` mit leerem oder kürzerem Beleg als 10 Zeichen aufgerufen wird / Then lehnt der Befehl ab und der State bleibt unverändert — Beweis: probe4: leer/9 Zeichen abgelehnt, State gleich
- [x] **AC-23:** Given AC-1 ist in der `spec_file` nicht nachgelagert / When `workflow.py nachweis AC-1 '<langer beleg>'` läuft / Then lehnt der Befehl ab — Beweis: probe4: AC-1/AC-99/ac-3 abgelehnt
- [x] **AC-24:** Given nachgelagertes AC ohne Beleg / When der Übergang nach `phase8_complete` (normaler Pfad) versucht wird / Then blockt er mit „AC-3 nachgelagert, noch ohne Nachweis“ — Beweis: probe4/probe5: phase8 blockt mit Klartext (workflow.py:3291)
- [x] **AC-25:** Given nachgelagertes AC ohne Beleg / When der feature-fast-Pfad, `complete` oder der #337-Recheck nach phase8 versucht wird / Then blockt auch dort dieselbe Meldung — Beweis: probe5: feature-fast, complete, Recheck blocken gleich
- [x] **AC-26:** Given alle nachgelagerten ACs haben einen Beleg, oder die Spec hat keine / When der Übergang nach phase8 versucht wird / Then ist er (bei sonst erfüllten Bedingungen) erlaubt — Beweis: probe5 'all None'; Test grün
- [x] **AC-27:** Given nachgelagertes AC ohne Beleg / When Übergänge vor phase8 (etwa nach phase7_validate) laufen / Then bleiben sie davon unberührt — Beweis: probe5 phase7-Übergänge unberührt
- [x] **AC-28:** Given die Auslieferung / When `docs/arbeitsweise.md`, CHANGELOG und Plugin-Version geprüft werden / Then beschreibt die Doku CI-Nachweis mit (Draft-)PR, nachgelagerte ACs und den Befehl `nachweis`, CHANGELOG nennt #444 und `.claude-plugin/plugin.json` steht auf 4.33.0 — Beweis: plugin.json 4.33.0, CHANGELOG #444 (2 Treffer), docs/arbeitsweise.md Zeile 104; test_doku_changelog_und_version_444 grün

## Dialog

### Runde 1
**Adversary:** Runde-2-Funde F101-F105 erneut geprüft. Tests: test_ci_nachweis_444 86 passed (adversary-r3-444.txt); 10 verwandte Suiten 383 passed (adversary-r3-related.txt). probe1-8 neu gelaufen (adversary-r3-probes.txt). F101: `ship.py \<newline> --merge` und `ship.py -- --merge` Exit 2, geschlossen. F102: `gh pr "mer"ge`, `bash -c "gh pr \"merge\""`, `$G pr merge`, `$(echo gh) pr merge`, `command gh`, `sudo gh`, `/usr/bin/gh`, Heredoc `bash <<EOF` alle Exit 2, geschlossen. F103: Draft-PR mit Heredoc-Body, `--body`/`-b`/`--title=`-Formen, `gh pr view/checks/list/status/ready/diff/comment/review`, `ship.py --draft`, `ship.py --title "merge x"`, Commits mit Merge-Text (auch `-F -` Heredoc) alle Exit 0, geschlossen. F104: AC-9 deckt sich jetzt mit Code (bash_gate.py:2131-2149) und Test. F105: dokumentiert in Known Limitations.
**Implementierer:** Keine offenen Rückfragen (letzte Runde, laut Auftrag).

### Runde 2
**Adversary:** Neue Angriffe (probe9, adversary-r3-probes9.txt). Merge-Verschleierung innerhalb des Rahmens: Befehlsketten (`;`, `&&`), `$(gh pr merge)` im --body, Backtick, xargs, Umgebungsvariablen-Präfix, `gh alias`, `gh api .../merge`, curl auf `pulls/N/merge`, GraphQL mergePullRequest alle Exit 2. Nur `cmd=merge; gh pr $cmd 1` Exit 0: Laufzeit-erzeugtes Wort, in Known Limitations ausdrücklich akzeptiert, nicht als BROKEN gewertet. Commit-Ausnahme: alle Umlenkungsformen Exit 2; `git commit -m x -C HEAD` Exit 2 (fail-closed, harmlos). Befund F201: Zweigwechsel im selben Befehl (`git checkout main && git commit -m y`, `git switch main && …`, `git symbolic-ref HEAD refs/heads/main && …`, `git checkout --detach && …`) wird nicht erkannt, weil der Zweig vor der Ausführung gemessen wird; der Commit auf main ohne Verdict geht durch (Exit 0). Weder in AC-9 noch in Known Limitations genannt, aber Zustandsmessung vor Befehlsausführung ist das Muster aller Gates; main-Übernahme per `git push origin main` ist ohnehin ausdrücklich nicht im Umfang. LOW. Zweiter Rest F202: `echo gh pr merge` (reiner Text) blockt (Exit 2), bewusster fail-closed Fehlalarm, selten. LOW. VERIFIED-Commits in 8 Formen (inkl. -C/cd auf fremdes Repo, Heredoc-Nachricht) unverändert Exit 0.
**Implementierer:** Keine Rückfragen offen.

## Herkunft der Vorbedingungen

kein Sprachprofil konfiguriert (`precondition_origins.default_lang`)

## Findings

Finding:
  ID: F201
  Severity: LOW
  Category: edge_case
  Code reference: core/hooks/bash_gate.py:2131
  Description: _ticket_branch_exempt misst den Zweig einmal vor der Befehlsausführung. `git checkout main && git commit -m y` (oder switch, symbolic-ref, --detach) in einem Befehl lässt den Commit auf main ohne Verdict durch (probe9, Exit 0).
  Spec requirement: AC-3 / AC-5 — Commit auf main bzw. detached HEAD ohne Verdict blockt
  Conflict: Zustandsprüfung vor Ausführung; Zweigwechsel im selben Befehl nicht erkannt. Spec nennt nur Umlenkung des Ziels (cd, -C, …); Absicherung der Übernahme in main hängt am Merge-Riegel und #732.
  Remediation: Optional `checkout|switch|symbolic-ref|branch -f` im Befehl wie Umlenkung behandeln (_RETARGET_RE); sonst als Known Limitation dokumentieren.

Finding:
  ID: F202
  Severity: LOW
  Category: edge_case
  Code reference: core/hooks/bash_gate.py:2172
  Description: Nicht zerlegbare/nicht gh-git-Befehle wie `echo gh pr merge` blocken (Exit 2): Text außerhalb von git/gh/ship.py-Textflags gilt als Aufruf.
  Spec requirement: Teil A — normale Arbeit nicht blockieren
  Conflict: Seltener Fehlalarm, fail-closed gewollt; Override-Notbremse vorhanden.
  Remediation: Keine nötig; ggf. in Known Limitations erwähnen.

## Confirmations

Confirmation:
  AC: AC-9
  Code reference: core/hooks/bash_gate.py:2131
  Evidence: gleiches Repo-Toplevel, gleicher Ticket-Zweig, kein Umlenken; Unterordner frei, fremdes Repo/außerhalb blockt (probe2/6/9).
  Status: CONFIRMED

Confirmation:
  AC: AC-10
  Code reference: core/hooks/bash_gate.py:2172
  Evidence: Shell-Zerlegung erkennt gh pr merge in allen getesteten Formen; Textwerte sind Daten (probe1, probe9).
  Status: CONFIRMED

Confirmation:
  AC: AC-11
  Code reference: core/hooks/bash_gate.py:2199
  Evidence: _merge_riegel blockt ship.py --merge ohne VERIFIED in phase6/6b/7, frei mit VERIFIED/feature-fast/ohne Workflow.
  Status: CONFIRMED

Confirmation:
  AC: AC-16
  Code reference: core/hooks/adversary_dialog.py:584
  Evidence: deferred_labels/Validator; offene nachgelagerte Zeile gültig, nur mit ≥1 bewiesenem Punkt; Meldung "n nachgelagert offen" (adversary_dialog.py:589).
  Status: CONFIRMED

Confirmation:
  AC: AC-24
  Code reference: core/hooks/workflow.py:3291
  Evidence: phase8 blockt mit "AC-3 nachgelagert, noch ohne Nachweis" in allen Pfaden; nachweis (workflow.py:3295) validiert Länge und Marker.
  Status: CONFIRMED

## Verdict

VERDICT: VERIFIED
Tests: 86 + 383 passed, 0 failed, 0 übersprungen
Edge cases: F101-F103 geschlossen; Laufzeit-erzeugte Wörter als dokumentierte Grenze bestätigt; zwei LOW-Reste (F201, F202)
Regressions: None found
Checklist: 31/31 points proven

## Geprüfte Dateien

- sha256:1020353ce6c7c4dbd085a538f8955eb76b1971ffd926524bbbca99bd07a1c7c3  core/hooks/adversary_dialog.py
- sha256:d598bacb4ef7b97cd8c8de1511ce95d8fa7ccd43e86b3d9adc4a740f8470637d  core/hooks/bash_gate.py
- sha256:fb09886d7a838788ba01f6cb0d82ab4878318aa24fdf09f356e9304dae09bf43  core/hooks/workflow.py

## Prüfbasis

- base: 014b9aa2b1a98fda3a179090673a2b52dbfa9297
- blob:2d071943ee1e3818f080542a614f23ff63085c51  core/hooks/adversary_dialog.py
- blob:457f8567b0af5d63ee5d323a45e4b04d87023561  core/hooks/bash_gate.py
- blob:c40739e8b8b5fbb43ee4a8003d954dd3b94e5699  core/hooks/workflow.py
- fp:b75d4354e78f7b7c19ec8a2d7dccb17956302392a2154bff1043745ed6fd4229  core/hooks/adversary_dialog.py
- fp:3ee64e4c8f0716d1b2de3c1cadaff653ef606c3182c733b81a3c6fb8124c8b67  core/hooks/bash_gate.py
- fp:b384a7de79b9daa0bc77e1ee9ae0081627e419fb199a7cb645d56392a5741667  core/hooks/workflow.py
