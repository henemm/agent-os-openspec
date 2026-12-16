# Mini-Spec: dirigent-startsperre-960 (Issue #960, Epic #894)

Nach zwei Starts sperrt der Dirigent ein Issue (#938). Der gesperrte Versuch steht mit Ergebnis
`gesperrt` im Protokoll und wird in `dirigent_wiederholung.zaehlen` mitgezählt, `zuletzt` wird
erneuert: Die 60-Minuten-Sperre läuft nie ab. Außerdem enthält der Schlüssel `starten|<n>` kein
Repo, gleiche Nummern zweier Repos teilen sich Zählung und Sperre.

## Entscheidung

- Ein gesperrter Versuch lässt `anzahl`, `beginn` und `zuletzt` unverändert und setzt am Eintrag
  nur das Feld `gesperrt`. `stoerungen` meldet `wiederholung` ab der Schwelle **oder** bei
  `gesperrt` (sonst ginge die Störung aus #938 AC-3 verloren, weil `anzahl` bei 2 bleibt).
  Stehen im selben Lauf `ok`/`fehler` und `gesperrt` zum selben Schlüssel, zählt der echte Versuch.
  Alternative „gesperrte Zeile ganz ignorieren“ verworfen: ohne Störung bliebe die Sperre stumm.
- `dirigent.plan` liefert `starten` ohne Repo. `dirigent_dienst._ausfuehren` ergänzt es
  (`repos[n]`, ersatzweise `auftrag.repo`) vor Sperrprüfung und Protokoll. Schlüssel:
  `starten|<repo>#<n>`.
- Keine Umschreibung alter Einträge `starten|<n>`: sie verfallen nach 60 Minuten von selbst.

## Scope

In: `core/hooks/dirigent_wiederholung.py`, `core/hooks/dirigent_dienst.py` (`_ausfuehren`),
`tests/test_dirigent_startsperre_960.py`, CHANGELOG, Version. Out: `dirigent.plan`, andere
Zählschlüssel (`schliessen`, `anstossen`, `melden_rechner`, `fehler`), Ablauf der Fragesitzung.

## Acceptance Criteria

- **AC-1:** Nach zwei Starts und mehreren gesperrten Versuchen (bis Minute 59 nach dem zweiten Start) wird der Start 61 Minuten nach dem zweiten Start wieder ausgeführt.
- **AC-2:** Ein gesperrter Versuch ändert `anzahl` und `zuletzt` nicht, erzeugt aber weiterhin die Störung `wiederholung` für dieses Issue, solange die Zählung nicht verfallen ist.
- **AC-3:** Zwei Starts von Issue N in einem Repo sperren den Start von Issue N in einem anderen Repo nicht; Protokollzeile und Schlüssel nennen das Repo (`starten|<repo>#<n>`).
- **AC-4:** Alle bisherigen Dirigent-Tests bleiben grün, insbesondere die Startsperre aus #938 (dritter Start innerhalb der Frist wird nicht ausgeführt).

## Test Plan

Neue Datei `tests/test_dirigent_startsperre_960.py` auf der Welt aus
`tests/test_dirigent_epic_916.py`: Ablauf mit Start, Start, gesperrten Versuchen, Start nach
61 Minuten (AC-1, AC-2); zwei Repos mit gleicher Nummer (AC-3). Zuerst rot, dann grün.

## Known Limitations

- Scheitert eine Aufgabe dauerhaft, werden nun höchstens zwei Starts je Stunde wiederholt
  (statt: nie wieder), jeweils mit der Störung `wiederholung`.
- Unmittelbar nach der Auslieferung ist einmalig ein zusätzlicher Start möglich, weil alte
  Einträge ohne Repo nicht mehr greifen.

## Definition of Done

Neue und bestehende Dirigent-Tests grün, CHANGELOG und Version aktualisiert, ausgeliefert,
#960 mit Nachweis kommentiert.
