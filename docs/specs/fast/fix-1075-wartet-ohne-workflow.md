# Mini-Spec: Sitzung ohne Workflow wird als wartend bzw. hängend gemeldet (#1075)

## Ursache
`dirigent._ist` legt Sitzungen ohne Issue-Token nur unter `besetzt` ab (`core/hooks/dirigent.py`);
`plan()` wertet `besetzt` nur zur Platzbelegung aus, `_sitzung_aktion` sieht sie nie.

## Lösung
- `besetzt`-Einträge mit bekannter Aufgabe bekommen dieselben Lesedaten wie andere Sitzungen
  (Status, `next`, `state`, Wartevermerk, Hintergrundlauf) und dieselbe Zustandsuhr.
- Aufgabe bekannt: Ersatz-Nummer (Pfad, Titel, Fenstername), sonst Start-Merker aus #1071
  (`dirigent_fenster.zuordnung()`, gleiches Repo).
- `plan()` erzeugt für sie ausschließlich Meldungen.
- `dirigent_dienst.ist_sammeln` gibt `besetzt`-Einträgen das Repo mit.

## Acceptance Criteria
- **AC-1:** Given eine Sitzung ohne Token mit offener Auswahlfrage und bekannter Aufgabe / When ein Takt plant / Then entsteht genau eine Meldung `melden_wartet` für diese Aufgabe.
- **AC-2:** Given eine arbeitende Sitzung ohne Token unterhalb der Obergrenze / When ein Takt plant / Then entsteht keine Meldung und keine Aktion für diese Sitzung.
- **AC-3:** Given eine Sitzung ohne Token, deren Stand länger als die für andere Sitzungen geltende Schwelle unverändert ist / When ein Takt plant / Then wird sie als `melden_steht` bzw. `melden_haenger` gemeldet.
- **AC-4:** Given eine Sitzung ohne Token in beliebigem Zustand / When ein Takt plant / Then entsteht nie `anstossen`, `wecken`, `schliessen` oder ein zweiter `starten` für ihre Aufgabe.
- **AC-5:** Given eine Sitzung ohne Token, deren Aufgabe nur über den Start-Merker bekannt ist / When der Ist-Stand gelesen wird / Then gilt die Aufgabe als belegt und die Frage wird gemeldet.
- **AC-6:** Given eine wartende Sitzung ohne Token eines eigenen Auftrags / When der Dienstlauf endet / Then stehen Protokollzeile und Eintrag in `wartet.json` mit `repo#nummer` da.

- **AC-7:** Given dieselbe wartende Sitzung ohne Token / When der Dienstlauf endet / Then führt auch `stand.json` sie beim Auftrag unter `wartet_auf_po`; aus diesen beiden Dateien lesen Übersicht und Leiste (`henemm-infra/scripts/lage.py`), dort ist nichts zu ändern.

## Was darf sich nicht ändern
- Sitzungen mit Token: gleiche Aktionen wie bisher.
- Das Schließen tokenloser Fenster bleibt allein bei `dirigent_fenster` (#1071).
- Frage-, Abnahme- und Abschlusssitzungen bleiben ohne Meldung; Sitzungen geschlossener Aufgaben ebenso.
- Anmelden und Doppelstart-Schutz (#1061) werden nicht angefasst.

## Manuelle Test-Schritte
1. Nach Auslieferung im Dienstprotokoll `dirigent.log` eine Zeile `melden_wartet` zu einer
   fragenden Sitzung ohne Workflow belegen (Nachweis am Issue #1075).

## Inline-Test (wird während Implementierung geschrieben)
- [ ] `tests/test_dirigent_wartet_ohne_workflow_1075.py`: je AC ein Test

## Scope
- `core/hooks/dirigent.py`, `core/hooks/dirigent_dienst.py`
- neuer Test `tests/test_dirigent_wartet_ohne_workflow_1075.py`
- `CHANGELOG.md`, `.claude-plugin/plugin.json`
- Nicht im Scope: #1061 (Anmelden, Doppelstarts), Änderungen am Schließen (#1071)

## Test Plan
- Unit-Tests gegen `plan()` und das Lesen des Ist-Stands mit erfundenen Sitzungen, ohne herdr und GitHub; zuerst rot, dann grün.
- Gesamte Testsuite mit `pytest -n 4`.

## Definition of Done
- Alle AC durch Tests belegt, Testsuite grün, Version veröffentlicht.
- Im Betrieb: Protokolleintrag zu einer fragenden Sitzung ohne Workflow am Issue #1075 belegt.
