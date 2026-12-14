# Mini-Spec: dirigent-belegung-891 (Issue #891)

Der Dirigent zählt sich selbst und abgeschlossene Sitzungen als belegten Platz; dadurch
startete im Server-Lauf vom 2026-12-13 zehn Minuten lang nichts. Zusätzlich schrieb
`dirigent_uebernehmen(None, …)` aus dem Plugin-Ordner heraus in den Plugin-Cache.

## Entscheidung

- `_ist` lässt die eigene Pane aus: `pane == HERDR_PANE_ID`, nur bei `machine == lage_uebersicht.LOCAL_MACHINE`.
- `phase_schluessel` erkennt „8 abgeschlossen“, „8/8“, `phase8_complete` als `phase8_complete`
  („8/8 SHIP“ bleibt `None`, die Sitzung liefert noch aus).
- Sitzung in `phase8_complete`: `_freie_rechner` zählt sie nicht als Platz; ihre Issue-Nummer
  bleibt in `belegt` (kein Doppelstart); `_sitzung_aktion` liefert nur `schliessen`, nie `melden_*`.
- `dirigent_uebernehmen`: ist `root` None und liefert `find_project_root()` einen Ordner ohne
  `.git`, aber mit `.claude-plugin/plugin.json` (Plugin-Cache), wird nichts geschrieben, Rückgabe False.

## Scope

- In: `core/hooks/dirigent.py`, `core/hooks/hook_utils.py`, `tests/test_dirigent.py`, CHANGELOG, Version.
- Out: Gates, übrige Dirigent-Logik, Neustart laufender Dirigent-Sitzungen.

## Was darf sich nicht ändern

- Plätze, Reihenfolge, Schwellen und Aktionen aller übrigen Sitzungen; Verhalten von
  `dirigent_uebernehmen` mit gesetztem `root` oder in einem normalen Projekt.

## Acceptance Criteria

- **AC-1:** Eine Sitzung der eigenen Pane (`HERDR_PANE_ID`) auf dem lokalen Rechner taucht in `_ist` nicht auf und belegt keinen Platz; fremde Panes und gleiche Pane-Kennung auf anderem Rechner bleiben erhalten.
- **AC-2:** `phase_schluessel` liefert für „8 abgeschlossen“, „8/8“ und „phase8_complete“ `phase8_complete`, für „8/8 SHIP“ weiterhin `None`.
- **AC-3:** Eine Sitzung in `phase8_complete` belegt in `_freie_rechner` keinen Platz, hält aber ihre Issue-Nummer belegt (kein Start desselben Issues).
- **AC-4:** Für eine Phase-8-Sitzung entsteht höchstens die Aktion `schliessen` (bei geschlossenem Issue), nie `melden_wartet`, `melden_steht` oder `melden_haenger`.
- **AC-5:** `dirigent_uebernehmen(None, …)` mit Projektwurzel ohne `.git` und mit `.claude-plugin/plugin.json` schreibt keine Datei und gibt False zurück; in einem normalen Projekt arbeitet sie unverändert.

## Test Plan

- `tests/test_dirigent.py`: je AC ein Test (RED zuerst), danach ganze Suite mit `pytest -n 4`.

## Definition of Done

AC-1 bis AC-5, Suite und CI grün, Version veröffentlicht; Kommentar mit Beleg im Issue,
Server-Sitzung „agent-os-openspec:dirigent Sitzungsprobleme“ benachrichtigt.
