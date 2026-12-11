# Kontext: feat-875-basiszweig (Issue #875)

## Ziel
Ein Basiszweig je Workflow (State-Feld `base_branch`, Vorgabe `origin/main`), beim Start gesetzt, danach nicht still änderbar. Commit-Sperre (bash_gate 5b) und Prüfbasis (adversary_dialog) verwenden ihn.

Fertig, wenn: (1) Commit mit Basis `origin/<zweig>` möglich, solange nicht dahinter; (2) Block hinter dem Zweig, richtiger Zweigname in der Meldung; (3) ohne Angabe alles wie bisher gegen `origin/main`; (4) nicht vorhandener Basiszweig blockiert; Tests decken diese vier Fälle ab.

## Auftrag (Nachtrag Vorgängerin w4M)
Ergebnis = veröffentlichte Plugin-Fassung. Danach per `herdr agent prompt` an w4K (Pane w4K:p1, Workflow fix-whatsapp-koppeln, Issue #100 in dbtr-digital/kahoa-messages) melden: nutzbar, ob Plugin-Update nötig, wie der Basiszweig gesetzt wird. w4K NICHT schließen. w4M schließen, falls offen. Zum Schluss eigenen Bereich w4N zeitversetzt schließen. Bei Handoff diesen Nachtrag mitgeben.
Wichtig: Der Workflow in w4K läuft bereits (Phase 2); ein reines Start-Argument hilft nicht ohne Neustart → entweder protokollierter Nachsetz-Befehl oder Neustart-Weg nennen.

## Fundstellen (origin/main fest)
- `core/hooks/bash_gate.py` 5b (~Z. 2528–2570): `git fetch origin main`, `rev-list HEAD..origin/main`, zwei Meldungen. Fehlgeschlagener fetch = stilles Überspringen; fehlender Basiszweig muss aber blockieren (Kriterium 4) → „kein Netz“ von „Zweig fehlt“ unterscheiden.
- `bash_gate.py` ~Z. 1838 (`_commit_change_set`): MERGE_HEAD-Prüfung gegen origin/main.
- `core/hooks/adversary_dialog.py`: `_review_base(top)` Z. 845 (kein wf), `_phase8_base(wf, top)` Z. 1534 (hat wf), Text Z. 1405.
- `core/hooks/workflow.py`: `cmd_start` Z. 3926 (Optionen, `START_USAGE` Z. 3727), `_start_base_commit` Z. 3591, Setzen von `base_commit` Z. 3983, `_SET_FIELD_PROTECTED` Z. 4524 (neues Feld schützen), `_reconcile_spec_in_main` Z. 5168.
- `core/hooks/hook_utils.py` `_observable_base` Z. 2540: kennt `base_branch` aus Config (`observable_surface.base_branch`), Muster für Helfer.
- `scripts/ship.py` Z. 461: `base = args.base or default_branch()` → bei anderem Basiszweig PR ins falsche Ziel; Basis aus State übernehmen.
- `core/commands/60-validate.md` Z. 26 (`git diff --stat origin/main...HEAD`), `70-deploy.md` Z. 18 nennen origin/main fest.
- `next_suggestion.py`/`klartext_gate.py`: nur Wortlisten, nicht betroffen.

## Vorhandene Tests (Muster, ggf. anpassen)
`tests/test_bash_gate_merge_head_352.py`, `test_adversary_rebase_289.py`, `test_adversary_coverage_gate_259.py`, `test_merge_continue_gate_355.py`, `test_banner_behind_origin_185.py`.

## Entwurf (Vorschlag, in /20-analyse zu entscheiden)
- `workflow.py start … --base origin/<zweig>`, Feld `base_branch` im State (geschützt in `_SET_FIELD_PROTECTED`), ein gemeinsamer Helfer `workflow_base_ref(wf)` mit Vorgabe `origin/main`, genutzt von 5b, `_commit_change_set`, `_review_base`, `_phase8_base`, ship.py.
- Nachsetzen für laufende Workflows: eigener protokollierter Befehl (z. B. `workflow.py set-base`), nicht still über set-field.
- Alternative (Issue): Basiszweig je Projekt in Config – kleiner, aber passt nicht bei parallelen Arbeiten auf main und Integrationszweig im selben Repo.

## Risiken
- Umfang: ≥ 5 Dateien möglich (bash_gate, adversary_dialog, workflow, ship, Commands) → Grenze 4–5 Dateien/±250 Zeilen beachten, ggf. Aufteilung in /20-analyse.
- Release: Plugin-Version/Release über `release.yml`, danach w4K melden.
- Hook-Dateien nicht per Bash schreiben; Gate-Edits laufen über den Developer-Agent.

## Analysis

**Art:** Feature, Risiko mittel (Gate-Logik, Commit-Sperre).

### Varianten (Zeilen geschätzt)
| Variante | Dateien | Zeilen | parallel main + Integrationszweig | Nachsetzen laufender Workflows | Risiko |
|---|---|---|---|---|---|
| A: Projekt-Config | 3 | 60–90 | nein | wirkt still auf alle | mittel |
| B: State-Feld + Helfer (Gate-Wirkung) | 4 | 160–200 | ja | `set-base` | niedrig |
| C: B + ship.py, Commands, reconcile | 7–8 | 230–290 | ja | wie B | Grenze 4–5 Dateien gerissen |
| D: B als Schritt 1, Nebenstellen als Schritt 2 | 4 + 3–4 | je < 200 | ja | `set-base` in Schritt 1 | niedrig, Zwischenzustand: ship.py/Commands kennen Basis noch nicht |

**Empfehlung: D.** Schritt 1 (dieses Issue #875) liefert alles, was der Konsument braucht; Schritt 2 (ship.py Z. 461, 60-validate.md Z. 26, 70-deploy.md Z. 18, `_reconcile_spec_in_main`) wird eigenes Issue (ein Schritt je Issue).
Alternative: Variante A (Config) – verworfen, weil parallele Arbeit auf main und Integrationszweig im selben Repo nicht abbildbar (Kippen nur, wenn PO nur einen Zweig je Repo will).

### Entscheidungen für die Spec
1. **State-Feld `base_branch`**, Vorgabe `origin/main` bei fehlendem Feld (alte States ohne Migration). Helfer `workflow_base_ref(wf)` und `normalize_base_ref(name)` in `hook_utils.py`.
2. **Eingabe:** `start --base <zweig>`; ergänzt zu `origin/<name>`; erlaubt `^origin/[A-Za-z0-9][A-Za-z0-9._/-]*$`, kein `..`, `//`, `@{`, Ende `/`/`.`/`.lock`, max. 200 Zeichen; zusätzlich `git check-ref-format --branch`; git-Aufrufe mit `--end-of-options`/voller Ref.
3. **Schutz:** `base_branch` in `_SET_FIELD_PROTECTED`. Nachsetzen nur über `workflow.py set-base origin/<zweig>` (prüft Existenz per `rev-parse --verify`, protokolliert alt/neu/Zeit im phase_log). Verweigert, wenn schon ein Adversary-Stempel existiert, außer `--force <grund>`. Neustart nur Notweg (verliert Phase, Freigabe, Aktivminuten).
4. **bash_gate 5b:** `git fetch origin <zweig>`; danach `rev-parse --verify -q refs/remotes/origin/<zweig>`. Ref fehlt (bei explizit gesetzter Basis) → BLOCK mit Zweigname; Ref da, fetch fehlgeschlagen/Timeout → mit lokaler Ref weiter (kein Netz = kein Block). Ohne `base_branch` altes Verhalten (keine neue Existenzprüfung). Alle Meldungen (Rückstand, Merge-Fall, Rebase-Hinweis) mit Zweignamen aus dem Helfer. Gleiches in `_commit_change_set` (Z. 1838).
5. **adversary_dialog:** `_review_base(top, wf=None)` (Aufrufer Z. 924/951 reichen wf durch), `_phase8_base` nutzt `workflow_base_ref(wf)`, Text Z. 1405. Offene Prüfung in Spec: `workflow.py` Z. 3676–3686 ruft `_phase8_base` ebenfalls.
6. **Tests (RED zuerst):** vier Kriterien (Basis `origin/<zweig>` committet; hinter Zweig blockt mit richtigem Namen; ohne Angabe = `origin/main`; fehlender Basiszweig blockt) plus Validierung, `set-base`-Schutz, altes State ohne Feld. Muster: `test_bash_gate_merge_head_352.py`, `test_adversary_rebase_289.py`.
7. **Ablauf nach Release:** Plugin-Release, dann per `herdr agent prompt` an w4K:p1 melden (Plugin-Update nötig, da Hooks im Plugin; Befehl `workflow.py set-base origin/<zweig>`); w4M schließen falls offen; w4K nicht schließen; zuletzt w4N zeitversetzt.

### Risiken
- Dateigrenze: Schritt 1 = 4 App-Dateien, ~160–200 Zeilen, an der Grenze; bei Überschreitung Rückfrage.
- Offline + nie gefetchter Basiszweig blockiert (gewollt, Meldung nennt das).
- Hook-Dateien nur über Developer-Agent ändern.
