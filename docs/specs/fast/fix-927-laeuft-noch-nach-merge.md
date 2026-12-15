# Mini-Spec: fix-927-laeuft-noch-nach-merge (Issue #927)

`workflow.py endstate` zeigt ⏳ „läuft noch“, obwohl PR gemergt und Issue geschlossen sind,
wenn der Merge nicht über `scripts/ship.py` lief. Ursache: `cmd_endstate` liest nur den
gespeicherten `ship_status`; `done` setzt allein `ship.py` nach eigenem Merge.

## Entscheidung

Gewählt: `cmd_endstate` gleicht den Stand mit der Wirklichkeit ab, mit den vorhandenen
Prüfungen `_reconcile_issue_closed` und `_reconcile_pr_merged`. Verworfen: Fußzeile nennt nur
`closed-elsewhere` (verlangt einen Handgriff, wirkt nur auf den aktiven Workflow).

## Scope

- In: `core/hooks/workflow.py` (`cmd_endstate`, kleine Hilfsfunktion), neuer Test, CHANGELOG, Version.
- Out: `end_state`, `ship.py`, Gates, andere Befehle.

## Ablauf

Direkt nach `_status_target`: Ist der Workflow in `phase8_complete` oder archiviert und
`_ship_pending(data)` wahr, dann `_reconcile_issue_closed`; nur bei `ja` auch
`_reconcile_pr_merged`. Beide `ja` → `_ship_write(… "done" …)` mit Notiz, `_ship_finalize`
(archiviert, hakt Auftrag ab), `waiting_on` leeren, `path`/`archived`/Stand neu bestimmen,
danach Endzustand aus dem frischen Stand. Sonst unverändert. `ARCHIVED=` erscheint vor `ENDSTATE=`.

## Acceptance Criteria

- **AC-1:** Workflow in phase8_complete mit `ship_status: open`, Issue geschlossen und PR gemergt: `endstate` meldet danach `SHIP_STATUS=done`, keinen ⏳-Zustand, und der Workflow liegt im Archiv.
- **AC-2:** Ein altes `waiting_on` im Stand hält ⏳ nach dem Abgleich nicht fest; es ist geleert.
- **AC-3:** Bereits archivierter Stand mit offener Auslieferung (`running`/`failed`) wird bei geschlossenem Issue und gemergtem PR ebenfalls auf `done` gesetzt.
- **AC-4:** Issue offen, PR nicht gemergt oder Abfrage `unbekannt`: Ausgabe und gespeicherter Stand bleiben wie bisher, nichts wird geschrieben.
- **AC-5:** Vorgang ohne Issue-Nummer (`unbekannt`) und Workflow in anderer Phase als phase8_complete bleiben unverändert.
- **AC-6:** Ist der Auftrag schon mit `ship_status: done` gespeichert, werden keine `gh`-Abfragen gemacht (Verhalten wie heute).

## Test Plan

Neuer Test `tests/test_endstate_abgleich_927.py`: Subprozess gegen `workflow.py` mit
Fake-`gh` im PATH (Muster `tests/test_issue_claim_461.py`). Fälle gemäß AC-1 bis AC-6, zuerst rot.

## Definition of Done

Neuer Test und bestehende Ship-/Endstate-Tests grün, CHANGELOG-Eintrag, Version erhöht,
PR gemergt und veröffentlicht.
