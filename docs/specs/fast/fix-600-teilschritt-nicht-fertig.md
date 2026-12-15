# Mini-Spec: fix-600-teilschritt-nicht-fertig (Issue #600)

`workflow.py endstate` meldet „✅ #N ist fertig“, auch wenn der Workflow nur einen Teil eines
offenen Epics oder Arbeitsplans erledigt hat. Die Fußzeile wird dem PO wörtlich vorgelegt und
täuscht damit Fertigstellung vor (gregor_zwanzig, wiederholt). Ursache: `_end_state_final` bildet
„{head} ist fertig“ allein aus der Issue-Nummer; `end_state` ist rein und kennt den Zustand des
Issues nicht.

## Scope

- In: `core/hooks/workflow.py` (`end_state`, `_end_state_final`, `queue_end_args`, `cmd_endstate`,
  Warnung in `cmd_start`/`cmd_find`), `core/hooks/next_suggestion.py` (Abruf und Cache der
  Issue-Fakten), Tests, CHANGELOG, Patch-Version.
- Out: #632 (andere Zeilen-Änderung), #927 (ändert parallel `cmd_endstate`; vor dem Ausliefern
  auf `origin/main` aufsetzen, eigene Änderung dort klein halten: ein Aufruf).

## Was ändert sich

- Neuer Abruf `issue_facts` (`gh api issues/N`, fail-open, eigener kleiner Cache
  `.claude/issue_facts.json` mit Zeitstempel): `state`, `labels`, offene Unter-Issues.
- „Teilschritt“ gilt, wenn das Issue **nicht geschlossen** ist und (Label `epic` ODER offene
  Unter-Issues ODER der Workflow ist bereits ausgeliefert, `ship_status == done`, das Issue
  aber noch offen). Ein offenes Issue ohne Epic und ohne Unter-Issues vor der Auslieferung ist
  normal und bleibt „#N ist fertig“.
- `end_state(..., partial=None)` bleibt rein; `partial` ist `{"title": ...}` und ändert nur die
  ✅-Zeile: „Teilschritt <Workflow-Titel> von #N ist fertig, #N bleibt offen“. Dasselbe Argument
  liefert `queue_end_args` (nur aus dem Cache, kein Netz), damit Plan-Pane und Seitenleiste nie
  von `endstate` abweichen. `cmd_endstate` füllt den Cache vorher per Netz (nur wenn Art `done`).
- Ohne Netz oder bei Fehler: Verhalten wie heute.
- `start --issue N` und `find N`: ist N offen mit Label `epic`, Warnzeile
  `EPIC_WARNUNG=#N ist ein Epic, bitte ein Kind-Issue verwenden` (nur Hinweis, kein Abbruch).

## Acceptance Criteria

- **AC-1:** Teil-Workflow an ein offenes Epic (Label `epic` oder offene Unter-Issues): der
  `FOOTER` von `endstate` enthält für die Epic-Nummer nicht „ist fertig“, sondern nennt den
  Teilschritt und „bleibt offen“.
- **AC-2:** Ist das Issue geschlossen oder ein normales offenes Issue ohne Epic und ohne
  Unter-Issues vor der Auslieferung, bleibt die Zeile „#N ist fertig“ unverändert.
- **AC-3:** Ohne Netz oder bei Abruffehler (gh fehlt, Zeitlimit) lautet die Zeile wie bisher
  und `endstate` bricht nicht ab.
- **AC-4:** `render_plan` und Seitenleiste (`queue_end_args`) zeigen bei vorhandenem Cache
  dieselbe Teilschritt-Zeile wie `endstate`; `end_state` greift auf kein Netz und keine Config zu.
- **AC-5:** `start --issue N` und `find N` geben bei einem offenen Epic-Issue die Zeile
  `EPIC_WARNUNG=` aus, sonst nichts Neues; `start` ohne Netz verhält sich wie heute.

## Test Plan

- Unit (neu, `tests/test_endstate_teilschritt_600.py`): `end_state` mit `partial` (AC-1), ohne
  `partial` unverändert (AC-2); Teilschritt-Entscheidung aus Fakten (Epic-Label, offene Kinder,
  ausgeliefert-aber-offen, geschlossen, normal offen); Abruf mit gefälschtem `gh` (Fehler, fehlt,
  Zeitlimit → `None`, AC-3); `queue_end_args` und `render_plan` gleiche Zeile wie `endstate`
  (AC-4); `start`/`find` mit gefälschtem `gh`: `EPIC_WARNUNG=` nur bei Epic (AC-5).
- Rot zuerst, dann grün; bestehende `endstate`-/Plan-Tests laufen unverändert grün.

## Definition of Done

- Alle neuen und bestehenden Tests grün (`pytest -n 4` im venv), Hook-Syntax geprüft.
- CHANGELOG und Patch-Version im selben PR, auf `origin/main` aufgesetzt (Abstimmung #927).
- Issue #600 mit PR geschlossen, Version veröffentlicht.
