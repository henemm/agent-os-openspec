# Mini-Spec: fix-791-ship-ci-none (Issue #791)

`scripts/ship.py` liefert bei `CI=none` aus, sobald nach `CHECKS_GRACE_S` (90 s) keine Checks
im `statusCheckRollup` stehen. Läuft der Lauf zum neuen Kopf-Commit nur verspätet an
(Warteschlange), wird ungeprüfter Code gemergt (Restock PR 335, 2026-12-08). Teil von Epic #734.

## Scope

- In: `wait_ci` / `pr_view` in `scripts/ship.py`, neuer Test `tests/test_ship_ci_none_791.py`,
  CHANGELOG, Patch-Version.
- Out: Branch-Schutz, `CHECKS_GRACE_S`-Wert, alle anderen Zustände (`green`, `red`, `timeout`).

## Was ändert sich

Ein leerer Rollup nach der Wartezeit gilt nur dann als „wirklich keine Checks“ (`CI=none`),
wenn für den Branch des PR **kein einziger** Workflow-Lauf existiert
(`gh run list --branch <headRefName> --limit 1`). Gibt es einen Lauf (auch zu früheren Commits,
auch wartend) oder schlägt die Abfrage fehl, bleibt `wait_ci` im Wartezustand und endet
spätestens mit `CI=timeout` (kein Merge). Repos ohne jede Pipeline liefern weiter wie bisher aus.

## Acceptance Criteria

- **AC-1:** Leerer Rollup nach Ablauf der Wartezeit und ein vorhandener Workflow-Lauf für den
  Branch: `wait_ci` gibt nicht `none` zurück, sondern wartet weiter und endet mit `timeout`.
- **AC-2:** Leerer Rollup nach Ablauf der Wartezeit und kein Workflow-Lauf für den Branch:
  `wait_ci` gibt `none` zurück (Repo ohne Pipeline, Verhalten unverändert).
- **AC-3:** Schlägt die Lauf-Abfrage fehl oder liefert unlesbare Ausgabe, wird nicht als `none`
  akzeptiert (sicher statt ungeprüft), Ergebnis `timeout`.
- **AC-4:** Registriert sich der Lauf während des Wartens (Rollup wird `green`/`red`), liefert
  `wait_ci` dieses Ergebnis; `main()` merged bei `timeout` weiterhin nicht (`MERGED=no`).

## Test Plan

Neue Datei `tests/test_ship_ci_none_791.py`: `ship._gh` und `ship.time` (sleep/monotonic) per
monkeypatch ersetzt, kein Netz. Je ein Test pro AC (zuerst rot, dann grün). Zusätzlich die
bestehenden `tests/test_ship_*.py` unverändert grün.

## Definition of Done

Neue und bestehende Ship-Tests grün, Version erhöht, CHANGELOG ergänzt, Ablauf im Auftrag
`ship.py --merge squash` mit verspätetem Lauf als Test nachgestellt, Version veröffentlicht.

## Nebenwirkungen

Geänderte Dateien: `scripts/ship.py`, neuer Test, `CHANGELOG.md`, `.claude-plugin/plugin.json`.
Keine neuen Berechtigungen, keine neuen Abhängigkeiten, keine Konfigurationsschlüssel.
