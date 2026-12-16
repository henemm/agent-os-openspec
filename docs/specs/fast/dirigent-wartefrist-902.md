# Mini-Spec: Dirigent respektiert geplantes Warten mit Frist (#902)

Teil von #894, baut auf #913 (Token `wartet`, `anstossen`). Eine Sitzung, die bewusst auf einen Termin wartet,
wird heute nach der Hänger-Schwelle dauerhaft als `melden_steht`/`melden_haenger` gemeldet.

## Scope
- `core/hooks/workflow.py` (`cmd_waiting`), `core/hooks/herdr_bridge.py` (Token `wartet_bis`), `core/hooks/lage_uebersicht.py` (`parse_agents`), `core/hooks/dirigent.py`, `core/hooks/dirigent_dienst.py`, je eine Listenzeile in `dirigent_stoerung.py`, `dirigent_wiederholung.py`, `dirigent_po.py`; `core/commands/dirigent.md` (+ generiertes Skill), Tests, CHANGELOG, Version.
- Umfang: rund 80 Zeilen Code. Mehr als fünf Dateien, weil der Wert durch die vorhandene Kette gereicht wird.
- Nicht im Scope: Verhalten ohne Frist, Telegram/Claude MQ, Platzrechnung.

## Verhalten
1. `workflow.py waiting "<worauf>" --bis <ISO-Zeit>` speichert `waiting_until` = `{fuer: <Wartegrund>, bis: <ISO mit Zeitzone>}`. Zeit ohne Zone gilt als Ortszeit des Rechners. Ungültige oder vergangene Zeit: Exit 1, nichts wird geschrieben.
2. `--clear` und `waiting` ohne `--bis` entfernen `waiting_until`. Die Frist gilt nur, solange `fuer` gleich `waiting_on` ist; so verfällt sie bei Phasenwechsel, Handoff und Abgleich ohne weitere Änderungen.
3. `build_report` setzt Token `wartet_bis` (leer ohne gültige Frist); `parse_agents` und `_ist` reichen es durch.
4. Vor der Frist: Aktion `melden_geplant` (`issue`, `rechner`, `pane`, `bis`, keine Minuten), nie `anstossen`, `melden_steht`, `melden_haenger`. `blocked` bleibt `melden_wartet`, ein geschlossenes Issue bleibt `schliessen`.
5. Ab der Frist, Sitzung `idle`/`done`: einmal `wecken` je Sitzung und Frist. Der Dienst sendet per `herdr_bridge.prompt_pane` einen festen Satz („Die Wartefrist ist abgelaufen. Prüfe den Wartepunkt, hebe den Wartevermerk auf und setze die Arbeit fort.“) und vermerkt `{bis, ts}` unter `geweckt` in `zustand.json`. Steht sie 5 Minuten nach dem Wecken noch immer: `melden_haenger`.
6. Ab der Frist, Sitzung arbeitet: keine Weckaktion; die Schwelle zählt ab `max(seit, bis)`.
7. `melden_geplant` und `wecken` sind klare Arten (keine Fragesitzung). `wecken` zählt für die Wiederholungs-Erkennung wie `anstossen`, `melden_geplant` nie.
8. Der Fußzeilen-Hinweis, den jede Sitzung bekommt, nennt die Frist: bei geplantem Warten auf einen Termin `waiting "…" --bis <ISO-Zeit>`. Sonst nutzt keine Sitzung die Funktion.

## Test Plan
- Unit-Tests mit Attrappen für `cmd_waiting`, `build_report`, `parse_agents`, `plan`, `_ausfuehren`; Tests zu #881–#963 bleiben grün.
- Unit-Test zu AC-8: ein Plan mit `melden_geplant` und `wecken` erzeugt keine Störung (`dirigent_stoerung`); `dirigent_wiederholung.schluessel` liefert für `melden_geplant` nichts und zählt `wecken` wie `anstossen`.
- Unit-Test zu AC-9: der Hinweistext enthält `--bis`.
- Echtlauf nach Veröffentlichung: Beleg im Server-Protokoll `~/.openspec/dirigent/dirigent.log`.

## Acceptance Criteria
- **AC-1:** Given ein aktiver Workflow / When `waiting "x" --bis <künftige ISO-Zeit>` läuft / Then stehen `waiting_on` und `waiting_until` mit Zeitzone im State; bei ungültiger oder vergangener Zeit Exit 1 und unveränderter State.
- **AC-2:** Given eine Frist ist gesetzt / When `--clear`, `waiting` ohne `--bis` oder ein anderer Wartegrund folgt / Then ist Token `wartet_bis` leer.
- **AC-3:** Given eine Sitzung mit `wartet_bis` in der Zukunft, länger als die doppelte Schwelle unverändert / When `plan` läuft / Then gibt es nur `melden_geplant`, zwei Läufe liefern denselben Eintrag.
- **AC-4:** Given die Frist ist abgelaufen und die Sitzung steht / When `plan` und `_ausfuehren` laufen / Then wird genau einmal `wecken` gesendet und `{bis, ts}` vermerkt; ein Sendefehler wird protokolliert und im nächsten Lauf wiederholt.
- **AC-5:** Given geweckt, seit mindestens 5 Minuten, Sitzung steht weiter mit derselben Frist / When `plan` läuft / Then liefert er `melden_haenger` und kein zweites `wecken`.
- **AC-6:** Given die Frist ist vor Kurzem abgelaufen und die Sitzung arbeitet / When `plan` läuft / Then gibt es erst dann `melden_steht`, wenn die Schwelle seit Fristablauf überschritten ist.
- **AC-7:** Given eine Sitzung ohne `wartet_bis` oder mit unlesbarem Wert / When `plan` läuft / Then verhält sie sich wie bisher.
- **AC-8:** Given `melden_geplant` oder `wecken` im Plan / When Störungen und Wiederholungen geprüft werden / Then startet keine Fragesitzung und `melden_geplant` wird nie als Wiederholung gezählt.
- **AC-9:** Given eine Sitzung mit aktivem Workflow / When der Fußzeilen-Hinweis erzeugt wird / Then erklärt er, dass geplantes Warten auf einen Termin mit `--bis <ISO-Zeit>` vermerkt wird.

## Manuelle Test-Schritte
1. Test mit Attrappen: Frist in der Zukunft → nur `melden_geplant`.
2. Test: Frist abgelaufen → `wecken`, nach 5 Minuten `melden_haenger`.

## Definition of Done
- Tests grün, Version und CHANGELOG aktualisiert, ausgeliefert und Version veröffentlicht, Echtlauf im Server-Protokoll belegt, Issue geschlossen.
