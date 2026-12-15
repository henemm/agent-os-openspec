# Mini-Spec: fix-600-teilschritt-nicht-fertig (Issue #600)

`workflow.py endstate`, Plan-Schluss und Seitenleiste melden „#N ist fertig", sobald der
Workflow in `phase8_complete` steht. Ist #N aber ein Epic oder Arbeitsplan mit noch offenen
Unter-Issues, ist nur ein Teilschritt fertig; die Meldung führt in die Irre.

## Entscheidung

`end_state` bleibt rein (kein Netz, kein Config-Zugriff). Neuer Parameter `partial`
(Text oder None) kommt wie `suggest` aus `queue_end_args`, und zwar nur aus dem Cache der
Vorschlags-Rohdaten (`raw["done"]` mit `state` und `sub_issues_summary`). `endstate` füllt
den Cache bei Bedarf einmalig per `gh api` (wie schon für den Vorschlag); `start` und `find`
bleiben netzfrei. Alternative „Warnung bei `start`/`find`" verworfen: dort fehlt das Netz, und
die falsche Zeile entsteht erst am Ende.

## Scope

- In: `core/hooks/next_suggestion.py` (`partial_note`), `core/hooks/workflow.py`
  (`_end_state_final`, `end_state`, `queue_end_args`, `cmd_endstate`), Test, CHANGELOG, Version.
- Out: Issue-Ohne-Epic, das nur OPEN ist (bleibt „fertig", wie heute); #927, #632.

## Acceptance Criteria

- **AC-1:** `end_state` mit `partial="2 Unter-Issues offen"` liefert in Phase 8 die Zeile
  „✅ Erledigt: Teilschritt von #N fertig, das Issue bleibt offen (2 Unter-Issues offen) …"
  statt „#N ist fertig"; mit Auslieferung bzw. Deploy bleibt „ausgeliefert"/„deployt" erhalten.
- **AC-2:** Ohne `partial` (None oder fehlend) ist die Ausgabe in allen Zuständen unverändert;
  abgebrochen und „ohne Code-Änderung" bleiben unberührt.
- **AC-3:** `next_suggestion.partial_note(raw)` liefert den Text nur, wenn das eigene Issue
  OPEN ist und `sub_issues_summary` mehr `total` als `completed` ausweist; sonst None
  (auch bei fehlenden oder kaputten Daten, ohne Ausnahme).
- **AC-4:** `queue_end_args` enthält den Schlüssel `partial` (aus dem Cache, kein Netz) in
  jedem Rückgabepfad, damit Plan-Pane, Seitenleiste und `endstate` dieselbe Zeile zeigen.
- **AC-5:** `workflow.py endstate` zeigt bei offenen Unter-Issues die Teilschritt-Zeile, auch
  wenn der Cache zuvor leer war (Rohdaten werden geholt); ohne Netz Verhalten wie heute.

## Test Plan

Datei `tests/test_endstate_teilschritt_600.py`, zuerst rot, dann grün:

- AC-1: `end_state(data_phase8, partial="2 Unter-Issues offen")` enthält „Teilschritt“ und
  „bleibt offen“, nicht „ist fertig“; Varianten `ship_status=done` und Deploy `done`.
- AC-2: gleiche Daten ohne `partial` ergeben exakt die bisherige Zeile; `abandoned` und
  `no_build_reason` ignorieren `partial`.
- AC-3: `partial_note` mit Fixture-Rohdaten: offen + 2 von 5 erledigt → Text; geschlossen,
  alles erledigt, `sub_issues_summary` fehlt oder kaputt, `raw=None` → None.
- AC-4: `queue_end_args` liefert in beiden Pfaden (mit/ohne Auftrag, Fehlerpfad) den Schlüssel
  `partial`, mit gepatchtem Cache den Text.
- AC-5: `cmd_endstate` mit gepatchtem `next_suggestion.fetch` (Rohdaten mit offenen
  Unter-Issues, leerer Cache) druckt `FOOTER=` mit Teilschritt; mit `fetch → None` die alte Zeile.
