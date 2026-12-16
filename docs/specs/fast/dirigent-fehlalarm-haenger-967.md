# Mini-Spec: Dirigent meldet arbeitende Sitzungen nicht mehr als Hänger (#967)

Teil von #881, baut auf #913 und #902. Heute misst der Dienst nur die Zeit seit dem letzten Wechsel von Zustand
oder Phase. Eine Sitzung mit laufendem Teilagenten, Testlauf oder Hintergrundlauf wird so nach 20 bis 60 Minuten
als Hänger gemeldet und löst eine Fragesitzung aus.

## Scope
- `core/hooks/dirigent.py` (`_sitzung_aktion`, `_anstoss_aktion`, `_seit`, `_ist`), `core/hooks/lage_uebersicht.py`
  (Hintergrundlauf aus der Sitzungsanzeige lesen), `core/commands/dirigent.md` (+ generiertes Skill), Tests,
  CHANGELOG, Version.
- Umfang: rund 40 Zeilen Code.
- Nicht im Scope: Wartefrist (#902), Schwellen je Phase, Fragesitzungen, Platzrechnung.

## Verhalten
1. Obergrenze `OBERGRENZE_S` = 180 Minuten.
2. Die Uhr `seit` beginnt auch beim Wechsel zwischen arbeitend (`working`) und ruhend (`idle`/`done`) neu;
   `idle` und `done` gelten als derselbe Zustand.
3. Arbeitende Sitzung (`agent_status` = `working`): `melden_haenger` erst nach der Obergrenze. Die bloße
   Information `melden_steht` bleibt ab der Phasen-Schwelle erhalten (löst keine Fragesitzung aus).
4. Hintergrundlauf: Für ruhende Sitzungen liest der Dienst den sichtbaren Bildschirm (`herdr pane read`). Als
   laufend gilt nur die Fußleiste (letzte Zeilen) mit „· N shell / local agent / monitor / background task“ oder
   „N … still running“. Verlaufszeilen wie „Ran 2 shell commands“ zählen nicht. Nicht lesbar: kein Hintergrundlauf.
5. Ruhend mit Hintergrundlauf: weder `anstossen` noch `melden_haenger` bis zur Obergrenze; `melden_steht` wie
   oben. Die Anstoß-Uhr `steht_seit` läuft erst, wenn der Lauf beendet ist. Nach der Obergrenze `melden_haenger`.
6. Ruhend ohne Hintergrundlauf: unverändert (anstoßen, dann Hänger).

## Test Plan
- Unit-Tests mit Attrappen für `plan`, `_seit`, `_ist` und das Erkennen der Fußleiste, neue Datei
  `tests/test_dirigent_fehlalarm_967.py`. Bestehende Dirigent-Tests bleiben grün; wo sie das alte Verhalten
  für arbeitende Sitzungen festschreiben, werden sie auf das neue angepasst.
- Echtlauf nach Veröffentlichung: `~/.openspec/dirigent/dirigent.log` über eine Nacht ohne Hänger für eine
  arbeitende Sitzung.

## Acceptance Criteria
- **AC-1:** Given eine arbeitende Sitzung mit unbekannter Phase seit 21 Minuten oder Phase 6 seit 61 Minuten mit Wartevermerk / When `plan` läuft / Then gibt es kein `melden_haenger`.
- **AC-2:** Given eine arbeitende Sitzung, seit mehr als 180 Minuten unverändert / When `plan` läuft / Then gibt es `melden_haenger`.
- **AC-3:** Given eine ruhende Sitzung mit Hintergrundlauf und nächstem Befehl, unter 180 Minuten / When `plan` läuft / Then gibt es weder `anstossen` noch `melden_haenger`.
- **AC-4:** Given eine ruhende Sitzung mit Hintergrundlauf seit mehr als 180 Minuten / When `plan` läuft / Then gibt es `melden_haenger`.
- **AC-5:** Given eine ruhende Sitzung ohne Hintergrundlauf über der Schwelle / When `plan` läuft / Then wird wie bisher angestoßen beziehungsweise `melden_haenger` geliefert.
- **AC-6:** Given eine Sitzung war lange arbeitend und wird ruhend / When der Dienst die Uhren fortschreibt / Then beginnen `seit` neu, und nach Ende eines Hintergrundlaufs beginnt auch `steht_seit` neu.
- **AC-7:** Given Bildschirmausgaben mit Fußleiste „· 1 shell ·“, mit „1 shell still running“, nur mit „Ran 2 shell commands“ oder ein Lesefehler / When der Hintergrundlauf erkannt wird / Then gilt er nur in den ersten beiden Fällen als laufend.

## Manuelle Test-Schritte
1. Test mit Attrappen: arbeitende Sitzung 61 Minuten → kein Hänger.
2. Test mit Attrappen: ruhend mit Hintergrundlauf → kein Anstoß; ohne → Anstoß.

## Definition of Done
- Tests grün, Version und CHANGELOG aktualisiert, ausgeliefert und Version veröffentlicht, Echtlauf im
  Server-Protokoll belegt, Issue geschlossen.
