# Mini-Spec: dirigent-doppelstart-cron (Issue #938, Nachbesserung nach Abnahme „nicht erreicht“)

Die erste Auslieferung (1d95ed61) und #943 (Rechnerliste unter Cron) sind drin. Die Abnahme
am laufenden Dienst fand zwei offene Lücken:

1. Eine lebende Sitzung ohne Token und ohne Titel (iMac wE6, Worktree `issue-926`) wird nur über
   den Pfad erkannt. Trägt weder Pfad noch Titel die Nummer, gilt das Issue als unbesetzt,
   obwohl das Label des Bereichs (`#938 …`) sie nennt.
2. Bei Ketten-Aufträgen wertet `_soll_von` den Vermerk `wartet auf <Ref>` / `blocked by <Ref>`
   im Issue-Text nicht aus (#919 lief als Kette und wartete auf henemm-infra#737).

## Entscheidung

- Label des Bereichs: `_herdr_agents` fragt je Rechner zusätzlich `workspace list` (ein Aufruf
  je Rechner, Fehler blockieren nicht) und ordnet das Label über `workspace_id` zu. Die
  Ersatz-Nummer nimmt Pfad, dann Titel, dann Label (`#<N>` am Anfang). Alternative „Pane beim
  Start merken“ bleibt verworfen: der Fernstart liefert keine Pane-ID.
- Kette: `issue_status` liefert den Issue-Text; `_soll_von` setzt `vorgaenger_extern_offen`,
  wenn ein Vorgänger-Vermerk auf ein noch offenes Issue zeigt (gleiche Regel wie beim Epic,
  gh-Fehler blockieren nicht).

## Scope

In: `core/hooks/lage_uebersicht.py`, `core/hooks/dirigent_dienst.py`,
`tests/test_dirigent_doppelstart_938.py`, CHANGELOG, Version. Out: Fernstart, Anzeige „Lage“.

## Acceptance Criteria

- **AC-1:** Eine lebende Sitzung ohne Token, ohne Nummer in Pfad und Titel, deren Bereich
  ein Label mit `#<N>` am Anfang trägt, macht Issue N im Plan „besetzt“ (kein `starten`).
- **AC-2:** Fällt `workspace list` aus oder liefert Unlesbares, bleibt `agent list` nutzbar
  (Sitzungen ohne Label-Ersatz), der Rechner gilt nicht als nicht erreichbar; Sitzungen mit
  Token oder Pfad-Nummer verhalten sich unverändert.
- **AC-3:** Ein Ketten-Glied, dessen Issue-Text `wartet auf <Ref>` auf ein offenes Issue
  nennt, startet nicht; ist es geschlossen oder nicht abfragbar, startet das Glied.
- **AC-4:** Alle bisherigen Dirigent-Tests bleiben grün.

## Test Plan

Ergänzung in `tests/test_dirigent_doppelstart_938.py`: Label-Ersatz über `parse_agents` mit
Label-Zuordnung und über `plan`, Ausfall von `workspace list`, Kette mit gestubptem `gh`.
Zuerst rot, dann grün. Nachweis nach Auslieferung: Trockenlauf im Cron-Verzeichnis (`~`) auf
dem Server zeigt wE6 als besetzt.

## Definition of Done

Neue und bestehende Dirigent-Tests grün, `qa_gate.py --run` grün, CHANGELOG und Version
aktualisiert, ausgeliefert, #938 mit Nachweis kommentiert.
