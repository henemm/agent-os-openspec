# Kontext: fusszeile-phase8-ohne-pr (#947, Nacharbeit nach Abnahme)

## Stand
PR #952 (4.48.69, veröffentlicht) behebt den Hauptfall: `endstate` setzt bei geschlossenem Issue ohne PR
`ship_status` auf `skipped` (`workflow.py` `_endstate_outcome` ~6210, `_reconcile_pr_any` ~5341).
Abnahme-Kommentar vom 2026-12-15 20:29 UTC: Issue bleibt offen, zwei Punkte fehlen.

## Offen 1: nicht gesicherter Code gilt als erledigt
- `_reconcile_unshipped_commits` (workflow.py ~5365): `git log --all --not origin/main --grep=#N`; findet nur Commits mit `#N` im Betreff.
- Nicht erkannt: geänderte, nicht committete Dateien im Arbeitsordner; Commit auf nicht gepushtem Zweig ohne `#N`.
- Folge: ✅ + `skipped` trotz ungesichertem Code. Vor 4.48.68 blieb der Stand auf `open`.
- Vorhandene Helfer für Dirty/Unpushed verteilt: `session_banner.py` `_blocker` (~410), `scripts/ship.py` (~494), `bash_gate.py` `_rebase_gate` (~1886); in workflow.py nur `_git_out` (~6142).

## Offen 2: Altfälle werden nie aufgeräumt
- Abgleich läuft ausschließlich in `cmd_endstate` (~6265), lazy. Kein Sweep (SessionStart `session_banner.py`, Dirigent kennen keinen).
- Server: 7 Stände `phase8_complete` + `ship_status: open`, Issues zu (5 mit gemergtem PR, 2 ohne PR); Server-Plugin steht auf 4.48.67 (ohne Fix).

## Tests / Doku
- `tests/test_endstate_abgleich_927.py`, `tests/test_endstate_ohne_pr_947.py` (gh per Bash-Stub `GH_ISSUE_STATE`, `GH_PRS`, `GH_FAIL`).
- Doku: `docs/befehle/60-validate.md` 140-158, 498-501; `fusszeile.md` kennt `skipped` nicht.

## Offene Fragen für die Analyse
- Was gilt als „gesichert“ (Arbeitsordner sauber, Zweig == origin, kein Zweig außerhalb origin/main mit Arbeit)? Welcher Ordner bei archivierten Workflows (Worktree weg)?
- Sweep: eigener Befehl (`workflow.py endstate --sweep`) und/oder beim Sitzungsstart, fail-open, pro Projekt; Ausführung auf dem Server nach Plugin-Update.
- Alternative: Altfälle einmalig per Skript bereinigen statt Dauer-Sweep (ADR-Frage: Aufwand vs. Wiederholung).

## Analysis

**Art:** Bugfix (Nacharbeit zu #947, 2 offene Abnahmepunkte). Risiko: voller Prozess (Datenverlust-Frage: `skipped` darf ungesicherte Arbeit nicht verdecken).

### Root Cause 1: ungesicherte Arbeit gilt als erledigt
`_endstate_outcome` (workflow.py ~6210) lässt `skipped` zu, sobald `_reconcile_unshipped_commits` (~5365) „nein“ sagt.
Dieser Helfer sieht nur Commits mit `#N` im Betreff (`git log --all --not origin/main --grep=#N`).
Nicht gesehen: (a) geänderte tracked Dateien im Arbeitsordner, (b) Zweig mit Commits außerhalb `origin/main`, dessen Betreff kein `#N` trägt.
Nachgestellt in der Abnahme: beide Fälle liefern ✅ + `skipped`.

### Root Cause 2: Altfälle
Der Abgleich hängt nur an `cmd_endstate` (~6265). Wer `endstate` nie ruft (Sitzung endet vor der Fußzeile), lässt `ship_status: open` ewig stehen. Kein Sweep vorhanden (SessionStart, Dirigent). Server-Plugin steht auf 4.48.67.

### Varianten Punkt 1 („gesichert“)
| Variante | Regel | Wirkung | Nachteil |
|---|---|---|---|
| A (empfohlen) | `unbekannt` (Stand bleibt `open`), wenn im Projektordner tracked Dateien geändert sind, der ausgecheckte Zweig ≠ Hauptzweig Commits außerhalb `origin/main` hat, oder ein lokaler Zweig mit der Issue-Nummer im Namen (ganze Zahl) Commits außerhalb `origin/main` hat | deckt beide Nachstellungen, kein Dauer-Block durch fremde Arbeit | Arbeit in fremdem Worktree ohne Nummer im Zweignamen bleibt unsichtbar (wie `#N`-Regel) |
| B | irgendein Worktree dirty oder irgendein Zweig voraus → `open` | maximal sicher | auf Entwicklerrechnern mit vielen Worktrees dauerhaft ❗/⏳, also der Ursprungsfehler |
| C | nie automatisch `skipped`, nur Fußzeile nennt `ship-status skipped` | trivial, nie falsch-✅ | Mensch/Claude muss immer von Hand; Altfälle nie automatisch weg |

Empfehlung A. Kippt, wenn ADR/Entscheidung „kein automatisches skipped“ gewünscht wird (→ C).
Hinweis: Dirty-Prüfung nur `status --porcelain --untracked-files=no` (wie `session_banner._blocker`), damit `.claude/*`-Artefakte nicht blockieren.

### Varianten Punkt 2 (Altfälle)
| Variante | Wirkung | Nachteil |
|---|---|---|
| A (empfohlen) | neuer Befehl `workflow.py ship-sweep` (alle `_ship_pending` in phase8/archiviert, je `_endstate_reconcile`, Ausgabe nur Zähler), beim SessionStart losgelöst im Hintergrund (fail-open, höchstens ~20 Stände je Lauf) + einmaliger Lauf auf dem Server nach Plugin-Update | heilt künftige Altfälle selbst | Netz-/gh-Aufrufe im Hintergrund |
| B | nur einmaliger Lauf auf dem Server | kein neuer Code | Altfälle entstehen wieder |

Empfehlung A. Der SessionStart-Hook startet nur einen losgelösten Prozess (kein Warten, kein Gate).

### Umfang (Schätzung, App-Code)
`workflow.py` +~70 Zeilen (Helfer `_reconcile_unsecured_work`, `cmd_ship_sweep`), `session_banner.py` +~10, Doku `60-validate.md`/`fusszeile.md`, Test `tests/test_ship_sweep_947.py` (neu), CHANGELOG, plugin.json. ≤5 Dateien.

### Akzeptanz (Vorschlag)
1. dirty tracked Datei / Zweig voraus ohne `#N` / Zweig mit `N` im Namen → Stand bleibt `open` (kein ✅).
2. sauberer Ordner, Issue zu, kein PR → weiter `skipped` (kein Rückschritt zu 4.48.69).
3. `ship-sweep` räumt `done` (PR gemergt) und `skipped` (kein PR, sauber) auf, lässt `open` bei offenem Issue/Netzfehler/ungesichert; idempotent.
4. SessionStart startet Sweep losgelöst, bricht nie ab.
5. Server: sieben Altfälle nach Release bereinigt (Beleg per Lauf).
