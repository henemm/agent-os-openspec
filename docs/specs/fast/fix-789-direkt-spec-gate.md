# Fast Track: Direkt-PR scheitert am CI-Spec-Gate (#789)

## Problem

Der Direkt-Weg (`--type direct`, #781, 4.46.0) kommt ohne Spec aus. Die CI-Prüfung `spec-gate`
(`scripts/ci_spec_gate.py`) verlangt für jede Nicht-Doku-Änderung eine committete Spec unter
`docs/specs/` oder den Commit-Trailer `Spec-Gate: skip <Grund>` in `git log base..HEAD`.
Weder `DIRECT_STEP`, `/00-intake` noch `scripts/ship.py` setzen den Trailer. Folge: jeder Direkt-PR
mit Code-Änderung wird rot und braucht einen Handgriff.

## Lösung (Option a aus dem Issue)

`scripts/ship.py` setzt den Trailer selbst, bevor es pusht:

- Neue Funktion `ensure_direct_trailer(base)`: liest den Workflow-State, der ausgeliefert wird —
  zuerst den aktiven Workflow, sonst den jüngsten archivierten mit offener Auslieferung (gleiche
  Auflösung wie `workflow.py ship-status`; `complete` archiviert vor dem Push).
- Nur wenn `workflow_type == "direct"`: steht in `git log origin/<base>..HEAD` noch kein
  `Spec-Gate: skip`, legt sie einen leeren Commit an
  (`git commit --allow-empty`, Betreff `chore: Spec-Gate-Vermerk Direkt-Weg (#<N>)`, Trailer
  `Spec-Gate: skip Direkt-Weg #<N>`; ohne Issue-Nummer `Spec-Gate: skip Direkt-Weg <name>`).
  Beim Squash-Merge geht der Vermerk in die Commit-Beschreibung ein und bleibt nachvollziehbar.
- Fail-open: ohne Hooks, State, Base-Ref oder bei Git-Fehler passiert nichts außer einem Hinweis
  auf stderr; das Ausliefern läuft weiter. Bei `--dry-run` nur ein Hinweis, kein Commit.
- Feature-/Fast-Track-Workflows bleiben unberührt (sie haben eine Spec).

`ci_spec_gate.py` bleibt unverändert (Option b verworfen: größer, schwächt das Gate für alle).

## Akzeptanzkriterien

1. Aktiver Workflow `workflow_type: direct` mit Issue 42, Commits ohne Trailer → nach
   `ensure_direct_trailer` enthält `git log base..HEAD` `Spec-Gate: skip Direkt-Weg #42`, und
   `ci_spec_gate.TRAILER_RE` erkennt ihn.
2. Trailer schon vorhanden → kein zusätzlicher Commit.
3. Workflow `feature-fast` oder `feature` → kein Commit.
4. Kein aktiver, aber archivierter Direkt-Workflow mit `ship_status: open` → Trailer wird gesetzt.
5. Kein Workflow / kein Base-Ref → kein Commit, kein Abbruch.

## Dateien

- `scripts/ship.py` (≈40 Zeilen)
- `tests/test_ship_direct_trailer.py` (neu)
- `CHANGELOG.md`, `.claude-plugin/plugin.json` + Versionsmarker (Patch 4.46.2)

## Risiko

Datenverlust nein (nur ein zusätzlicher leerer Commit), Sicherheit gering (der Trailer ist der
vorgesehene, sichtbare Escape des CI-Gates und wird nur für den Weg gesetzt, der per Definition
ohne Spec arbeitet), Kundenwirkung nein.

## Implementation Details

Ergänzt nach der Gegenprüfung (Runde 1, BROKEN):

- **Bindung an den Branch (F002):** `complete` löscht den Aktiv-Zeiger, daher greift beim Ausliefern
  meist der Archiv-Rückfall. Ein Workflow (aktiv oder archiviert mit offener Auslieferung) zählt nur,
  wenn er zum aktuellen Branch passt: Branch `<name>`, `worktree-<name>` oder `…/<name>` (stark),
  sonst Issue-Nummer als eigene Zahl im Branchnamen (schwach). Nur ein eindeutiger bester Treffer
  zählt; ohne Treffer oder bei Gleichstand kein Vermerk (lieber CI rot als ein falsches Skip).
  Tests: `test_ac6_*`.
- **Keine eigenen Commits (F001):** Steht HEAD auf `origin/<base>`, setzt ship.py keinen Vermerk,
  damit kein PR entsteht, der nur aus dem leeren Vermerk besteht. Test: `test_ac7_no_own_commits_no_marker`.
- **Index unberührt:** Der Vermerk-Commit entsteht per `git commit-tree HEAD^{tree}` + `update-ref`;
  gestagte, nicht ausgelieferte Dateien bleiben gestagt. Test:
  `test_staged_changes_stay_staged_and_out_of_marker_commit`.
