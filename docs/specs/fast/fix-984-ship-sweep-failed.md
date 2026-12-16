# Mini-Spec: Ausgelieferte Workflows bleiben nicht auf „fehlgeschlagen“ stehen (#984)

## Ursache

`_ship_sweep_candidates` (`core/hooks/workflow.py`) nimmt nur `ship_status: open`.
`_endstate_reconcile` gleicht dagegen alle `SHIP_PENDING_VALUES` ab. Ein Stand auf `failed` oder
`running` heilt deshalb nur, wenn jemand `endstate` für genau dieses Issue aufruft.

## Änderung

1. **Kandidaten:** alle `SHIP_PENDING_VALUES` (`open`, `running`, `failed`).
2. **Eigener PR entscheidet:** Beginnt `ship_note` mit `PR <N>` (so schreibt `scripts/ship.py`),
   prüft `_endstate_outcome` genau diesen PR (`gh pr view <N> --json state`), vor allen anderen Regeln:
   - `OPEN` oder Abfrage nicht eindeutig: unverändert, auch wenn das Issue zu ist.
   - `MERGED` und `failed`: `done`, auch wenn das Issue wieder offen ist (Fall #970; die Nacharbeit
     bekommt einen eigenen Workflow).
   - sonst (`MERGED` bei `open`/`running`, `CLOSED`): bisherige Regeln.
3. **Wettlauf mit `ship.py`:** Der Sweep fasst `running` erst an, wenn `ship_at` älter als 3600 s ist
   (doppelter Standard-Timeout von `ship.py`) oder fehlt. Sonst könnte er zwischen Merge und
   `ship-status done` archivieren, und `_ship_fallback_target` träfe einen fremden Stand.
4. **Obergrenze:** Die Kandidaten werden nach `ship_at` absteigend sortiert (ohne `ship_at` zuletzt),
   erst dann greift `SHIP_SWEEP_LIMIT`. So verdrängen alte, unlösbare Stände keine neuen.
5. **Doku:** `docs/befehle/fusszeile.md`, `docs/befehle/60-validate.md`, CHANGELOG, Versions-Bump.

Verworfen: bei wieder offenem Issue `skipped` setzen (falsch, denn es wurde ausgeliefert).

## Acceptance Criteria

- **AC-1:** Given ein archivierter oder in phase8_complete liegender Stand auf `open`, `running` (älter als 3600 s) oder `failed`, Issue zu und PR gemergt / When `ship-sweep` läuft / Then steht der Stand auf `done`.
- **AC-2:** Given je ein Stand auf `open`, `running` und `failed`, dessen in `ship_note` genannter PR noch offen ist, Issue zu und ein älterer PR zum Issue gemergt / When `ship-sweep` oder `endstate` läuft / Then bleibt der Stand unverändert.
- **AC-3:** Given ein Stand auf `failed` mit Notiz `PR <N>: …`, PR N gemergt und Issue wieder geöffnet / When `ship-sweep` läuft / Then steht der Stand auf `done`.
- **AC-4:** Given ein Stand auf `open`, `running` oder `failed`, Issue offen, und entweder kein PR in `ship_note` oder (bei `open`/`running`) ein gemergter PR / When `ship-sweep` läuft / Then bleibt der Stand unverändert.
- **AC-5:** Given ein Stand auf `running` mit `ship_at` jünger als 3600 s, Issue zu und PR gemergt / When `ship-sweep` läuft / Then bleibt der Stand unverändert und wird nicht archiviert.
- **AC-6:** Given mehr als `SHIP_SWEEP_LIMIT` unlösbare Stände mit älterem `ship_at` und ein lösbarer neuerer Stand, der alphabetisch zuletzt kommt / When `ship-sweep` läuft / Then wird der neuere Stand abgeglichen.

## Was darf sich nicht ändern

- `ship-sweep` bleibt idempotent, fail-open und gibt nur Zähler aus (Exit 0).
- Die Regeln für `skipped` (#947: kein PR, keine ungesicherte Arbeit) bleiben unverändert.
- Ohne `PR <N>` in `ship_note` entscheidet der Abgleich wie bisher.

## Bekannte Grenze

`failed` ohne PR-Nummer in der Notiz (Push oder PR-Anlage gescheitert) bei wieder geöffnetem Issue
bleibt stehen: Es gibt keinen eindeutigen Beleg, dass dieser Lauf ausgeliefert wurde.

## Manuelle Test-Schritte

1. Nach der Veröffentlichung auf iMac und Server `workflow.py ship-sweep` im Haupt-Ordner laufen lassen
   (führt Claude aus).
2. Stand der Fälle #947, #960, #963, #966, #970 prüfen und im Issue belegen; erst dann schließen.

## Scope

- `core/hooks/workflow.py` (`_endstate_outcome`, `_ship_sweep_candidates`, etwa 35 Zeilen)
- `tests/test_ship_sweep_984.py` (neu)
- `docs/befehle/fusszeile.md`, `docs/befehle/60-validate.md`, `CHANGELOG.md`, Version in `.claude-plugin/plugin.json` samt Folgestellen
- Nicht im Scope: die Ursache von „Schließ-Vermerk fehlt“ (#912)

## Test Plan

`tests/test_ship_sweep_984.py`, Wegwerf-Repo mit Fake-`gh` (um `pr view` erweitert):

- `open`/`running`/`failed`, je mit gemergtem und offenem PR (AC-1, AC-2)
- `failed` mit gemergtem eigenem PR und wieder offenem Issue (AC-3), ohne Beleg unverändert (AC-4)
- frisches `running` bleibt liegen (AC-5); neuer Stand hinter mehr als 20 alten (AC-6)

## Definition of Done

- Neue Tests zuerst rot, dann grün; gesamte Suite grün
- Doku, CHANGELOG und Version nachgeführt, Version veröffentlicht
- Die fünf echten Fälle auf iMac und Server sind aufgeräumt und im Issue belegt
