# Mini-Spec: dirigent-doppelstart-938 (Issue #938, Epic #894)

Der Dirigent-Dienst startete #919 zweimal (17:30 und 17:38 UTC), obwohl die erste Sitzung
lebte: Sie hatte ihren Workflow per `/99-reset` beendet und trug kein `tokens.issue`/`tokens.wf`
mehr, `dirigent._ist` sah sie nicht (`collect_sessions` filtert auf lesbare Nummer), nach
Ablauf des Startvermerks (5 min) galt das Issue als unbesetzt. Beide Sitzungen nutzten
denselben Worktree `issue-919`.

## Entscheidung

- Besetzt-Erkennung ohne Token über Nummer im Pfad des Worktrees (`.../issue-<N>`), ersatzweise
  `#<N>` am Anfang des Sitzungstitels. Alternative „Pane beim Start merken“ verworfen: der
  Fernstart (`start_session_remote`) liefert keine Pane-ID zurück, der Pfad ist ohne Umbau des
  Fernstarts verfügbar und beantwortet dieselbe Frage („lebt dort ein Agent für dieses Issue?“).
  Das Label des Bereichs würde einen weiteren `workspace list`-Aufruf je Rechner kosten.
- Begrenzung der Neustarts über die vorhandene Zählung `wiederholungen.json` (#916), kein
  neuer Speicher.
- Vorgänger außerhalb des Epics (`wartet auf owner/repo#N`, `repo#N`, `#N`) werden per `gh`
  auf offen/geschlossen geprüft (bisher bewusst ignoriert).

## Scope

- In: `core/hooks/lage_uebersicht.py` (Ersatz-Nummer, nur als Zusatzfeld), `core/hooks/dirigent.py`
  (`_ist`, `plan`/`_bereit`, `_soll`), `core/hooks/dirigent_wiederholung.py` und
  `core/hooks/dirigent_dienst.py` (Startsperre), Test `tests/test_dirigent_doppelstart_938.py`,
  CHANGELOG, Version.
- Out: Fernstart/herdr_bridge, Anzeige „Lage“ (Zusatzfeld ändert nichts), Seitenleiste.

## Acceptance Criteria

- **AC-1:** Eine lebende Sitzung ohne Token, deren Pfad auf `issue-<N>` endet, macht Issue N
  im Plan „besetzt“: nach Ablauf des Startvermerks (>5 min) erzeugt `plan` keine Aktion `starten`
  für N. Ohne lebende Sitzung (und ohne Startvermerk/Claim) startet N weiterhin.
- **AC-2:** Ersatzweise zählt `#<N>` am Anfang des Sitzungstitels; Sitzungen mit Token verhalten
  sich unverändert, Sitzungen anderer Repos zählen nicht.
- **AC-3:** Pro Issue erlaubt der Dienst nach dem ersten Start höchstens einen weiteren Start
  innerhalb der Zählfrist; der dritte Versuch wird nicht ausgeführt (Protokollzeile `gesperrt`)
  und es entsteht die Störung `wiederholung` für dieses Issue.
- **AC-4:** Ein offenes Issue mit Vermerk `wartet auf <Ref>` / `blocked by <Ref>`, dessen
  Vorgänger (im Epic oder außerhalb, auch `repo#N` oder `owner/repo#N`) noch offen ist, startet
  nicht; ist der Vorgänger geschlossen, startet es. Nicht abfragbarer Vorgänger (gh-Fehler)
  blockiert nicht (Dienst bleibt lauffähig).
- **AC-5:** Alle bisherigen Dirigent-Tests bleiben grün.

## Test Plan

Neue Datei `tests/test_dirigent_doppelstart_938.py`: reine Tests für `plan` (AC-1, AC-2, AC-4 mit
vorbereiteten `soll`/`ist`), `parse_agents`/Ersatz-Nummer, Startsperre in
`dirigent_wiederholung` (AC-3), `_soll` mit gestubptem `gh` (AC-4). Zuerst rot, dann grün.
Nachweis zusätzlich: nach Auslieferung kein zweites `starten` im echten `dirigent.log`.

## Definition of Done

Neue und bestehende Dirigent-Tests grün, `qa_gate.py --run` grün, CHANGELOG und Version
aktualisiert, PR gemergt und Version veröffentlicht, Issue #938 mit Nachweis kommentiert.
