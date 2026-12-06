# Mini-Spec: Phasen-Übergabe als eigener Arbeitsbereich, kein doppelter Start (#763)

## Was ändert sich
- **Phasengrenze (`workflow.py handoff --same --start`, auch über `chain`)** startet die frische Sitzung
  als **eigenen Arbeitsbereich** (Eintrag in der herdr-Seitenleiste, `workspace create`, Titel
  `#N Titel`), nicht mehr als Tab im Arbeitsbereich der Vorgängerin. Rückfall wie beim nächsten
  Issue: Tab, dann Split. Entscheidung (Tech Lead): eigener Arbeitsbereich mit gleichem Titel und
  anschließendem Schließen des alten, weil das Aufräumen für fremde Arbeitsbereiche schon
  existiert (#743) und danach garantiert nur ein Eintrag je Aufgabe übrig bleibt, ohne Tab-Reste.
- **Aufräumen** (`handoff-cleanup`) der Vorgängerin schließt deren ganzen Arbeitsbereich (inkl.
  Plan-Fenster), sobald dort nur sie und ihre Plan-Panes laufen. Sonst nur ihre Panes (unverändert).
- **Doppelstart-Schutz:** `workflow.py chain` und `handoff` starten nichts, wenn der Aufruf aus
  einem Teilagenten kommt (Hook-Eingabe der Bash-Prüfung trägt `agent_id`); Ausgabe
  `STARTED=no`, `REASON=Teilagent`. Zusätzlich bleibt: höchstens ein Start je Workflow, Phase
  und Folgebefehl (`handoff_same`-Vermerk, Ausgabe `already`).
- Befehlstexte/Doku („neuer Tab“ bei Phasenwechsel) → „eigener Eintrag in der Seitenleiste“;
  `skills/*/SKILL.md` per `sync_skills.py`. Version 4.42.0, CHANGELOG.

## Was darf sich nicht ändern
- `handoff --start` (nächstes Issue) wie bisher; Rückfall ohne herdr/Cloud/inline unverändert.
- Aufräumen schließt nie das eigene Pane/den eigenen Arbeitsbereich, nie fremde Sitzungen,
  nie bei Endmarke ❗ oder ‼ der Vorgängerin.
- Ohne `agent_id` in der Hook-Eingabe (ältere Claude-Code-Version) bleibt das Verhalten wie heute
  (fail-open).

## Manuelle Test-Schritte
1. Fake-herdr: drei aufeinanderfolgende `handoff --same --start` → je ein `workspace create`,
   kein `tab create`; nach den drei Aufräum-Läufen bleibt genau ein Arbeitsbereich mit einem Tab
   und einer Sitzung.
2. `workspace create` scheitert → Tab, dann Split (Log-Zeile).
3. `chain` mit `agent_id` in der Hook-Eingabe → kein Start; ohne `agent_id` → Start.

## Inline-Test (wird während Implementierung geschrieben)
- [ ] `test_same_start_uses_tab_not_workspace` (#743) auf neues Verhalten umgestellt
- [ ] Drei Übergaben → ein Arbeitsbereich, ein Tab, eine Sitzung (Fake-herdr)
- [ ] Teilagent-Aufruf von `chain`/`handoff` startet nichts
- [ ] Zweiter Aufruf für dieselbe Phase → `already`, kein zweiter `workspace create`

## Acceptance Criteria

- **AC-1:** Given `handoff --same --start` im Weg herdr, When die Sitzung gestartet wird, Then entsteht genau ein `workspace create` mit Titel `#N Titel` und kein `tab create`; scheitert es, folgt Tab, dann Split.
- **AC-2:** Given drei aufeinanderfolgende Phasenübergaben, When die Aufräum-Läufe fertig sind, Then bleibt genau ein Arbeitsbereich mit einem Tab und einer Sitzung.
- **AC-3:** Given ein Aufruf von `chain` oder `handoff --start` aus einem Teilagenten (Hook-Eingabe mit `agent_id`), When er ausgeführt wird, Then startet nichts (`STARTED=no`, `REASON=Teilagent`); ohne `agent_id` startet er wie bisher.
- **AC-4:** Given ein zweiter Aufruf für dieselbe Phase und denselben Folgebefehl, When er läuft, Then lautet die Ausgabe `already` und es gibt kein zweites `workspace create`.
