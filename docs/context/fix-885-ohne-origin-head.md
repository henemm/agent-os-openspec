# Context: fix-885-ohne-origin-head (#885, Epic #1060, Schritt 1, Nachbesserung)

## Problem
Die Korrektur aus 4.52.2 (PR #1067) wirkt nur, wenn im Haupt-Ordner `refs/remotes/origin/HEAD`
existiert. Fehlt der Verweis (belegt: `gregor_zwanzig`, `henemm-infra`, `henemm-n8n`,
`henemm-security`, `henemm-website` auf dem Server, zwei Repos auf dem Mac), liest eine
Worktree-Sitzung wieder die Config des womöglich veralteten Haupt-Ordners
(Abnahme-Kommentar in #885: nicht erreicht).

## Ursache
`merged_config_text()` (`core/hooks/config_loader.py`, ab Zeile 601): ohne `origin/HEAD`
liefert `symbolic-ref` nichts, die Funktion gibt `None` zurück, also Rückfall auf den
Haupt-Ordner. Das entspricht AC-4 der alten Spec, verfehlt aber das Ziel des Issues.

## Reproduktion (im Abnahme-Kommentar belegt)
Wegwerf-Repo, Haupt-Ordner alt ohne `qa_gate`, Wert auf `origin/main`, echter Worktree,
`git remote set-head origin --delete`: `qa_gate` = `None`, `Kein Testbefehl konfiguriert`.

## Empfehlung aus dem Intake
- Fehlt `origin/HEAD`: `refs/remotes/origin/main`, danach `refs/remotes/origin/master`.
  Reihenfolge wie `_default_branch()` (`core/hooks/session_banner.py:429`), dort allerdings
  gegen lokale Zweige.
- Zeigt `origin/HEAD` auf etwas außerhalb `refs/remotes/origin/`: Rückfall bleibt (F005,
  `test_origin_head_must_point_to_origin`).
- Nicht die Config des Worktree-Zweigs lesen: eine Sitzung könnte sonst ihre Grenzen selbst
  anheben (#153).
- Alternative (verworfen): `origin/HEAD` beim Sitzungsstart setzen
  (`git remote set-head origin -a`). Braucht Netz, ändert fremde Repos und wirkt erst ab
  der nächsten Sitzung.

## Betroffene Stellen
- `core/hooks/config_loader.py`: `merged_config_text` (Kern); Quellenangabe "origin/HEAD" in
  `config_source_note()` und `load_config()` mitziehen (stimmt beim Ersatzverweis nicht).
- Mitnutzer derselben Funktion: `effective_config_text`, `evidence_gate.py:44`,
  `workflow.py:2840`, `_merged_deploy_autonomous()` (`workflow.py:6459`; dort auch Docstring).
  Nebenwirkung: ein gemergtes `deploy.autonomous: true` wirkt künftig auch ohne `origin/HEAD`.
- Nicht Teil: `hook_utils.py:2686` und `bash_gate.py:2178` verhalten sich ohne `origin/HEAD`
  bewusst streng und lesen keine Config.

## Tests (`tests/test_worktree_config_885.py`)
- Erwartung dreht sich: `test_fallback_without_origin_head`,
  `test_deploy_autonomous_behaviour_unchanged` (Fall `no_origin_head`),
  `test_config_source_note_names_actual_source`.
- Zu beachten: `test_few_git_calls` (höchstens 5 git-Aufrufe; der Ersatzweg braucht bis zu
  zwei mehr) und `test_total_git_time_budget` (3 s gesamt für alle Aufrufe).
- Neu: `origin/HEAD` fehlt mit nur `origin/master`; fehlt ganz ohne beide Verweise.

## Specs
`docs/specs/fix-885-worktree-config.md`: AC-4, AC-11 und AC-12 werden überholt, ebenso der
Schritt "Fehlt er: `None`" der Implementierungsdetails.

## Vorgehen
Voller Prozess (Quelle der Gate-Einstellungen betroffen), Summe 2. Kein offener PR am selben
Thema (#1128 Dirigent, #1103 Wegwerf).

## Analysis

Typ: Bug. Ursache und Reproduktion: siehe oben (kein zweites Bug-Intake, Befund liegt belegt vor).

### Ansatz (gewählt)
Ein `git for-each-ref --format='%(refname) %(symref)'` über `origin/HEAD`, `origin/main`,
`origin/master` ersetzt den `symbolic-ref`-Aufruf in `merged_config_text`:
- `origin/HEAD` mit Ziel unter `refs/remotes/origin/`: dieses Ziel (wie bisher).
- Ziel außerhalb, oder `HEAD` vorhanden und nicht symbolisch: Rückfall Haupt-Ordner.
- `HEAD` fehlt oder zeigt ins Leere (belegt: wird ausgelassen, Exit 0): `origin/main`, dann
  `origin/master`; exakter Namensvergleich (Muster treffen auch `main/x`).
- Die gecachte innere Funktion liefert (Text, Verweis); Quellenangabe nennt den genutzten Verweis.

| Variante | git-Aufrufe | Produktivzeilen ca. | Urteil |
|---|---|---|---|
| A: ein `for-each-ref` | 5 wie heute | 20 | gewählt |
| B: `symbolic-ref` + `rev-parse` | bis 7 | 12 | reißt `test_few_git_calls` |
| C: `remote set-head -a` | Netzzugriff | 5 | ändert fremde Repos |

### Bekannte Grenzen (gehören in die Spec, PO-sichtbar)
- Ohne `origin/HEAD` und mit anderem Standardzweig als main/master kann ein veraltetes
  `origin/main` gelten.
- Ein gemergtes `deploy.autonomous: true` wirkt künftig auch ohne `origin/HEAD`.

### Dateien und Reihenfolge
Spec (AC-4, AC-11, AC-12 ablösen) → Tests rot → `core/hooks/config_loader.py` → Docstring
`core/hooks/workflow.py`, CHANGELOG, Version.

### Zusätzliche Testfälle
nur `origin/master`; beide, `main` gewinnt; keiner; nur `origin/main/x`; `HEAD` auf
`develop` bei abweichendem `main`; `HEAD` ins Leere; `HEAD` nicht symbolisch; anderer
Standardzweig ohne `HEAD`; Aufrufzahl ohne `HEAD`; Quellenangabe `origin/main`.
`test_origin_head_must_point_to_origin` zusätzlich auf `test_command is None` prüfen.
In Tests `origin/HEAD` erst nach dem letzten `fetch` löschen (git ≥ 2.48 legt es an).
