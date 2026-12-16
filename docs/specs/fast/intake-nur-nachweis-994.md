# Mini-Spec: Intake-Weg „nur der Nachweis fehlt“ (#994)

## Ausgangslage

Ein ausgeliefertes Issue ist nach der Abnahme wieder offen, weil nur der Nachweis im echten
Betrieb fehlt (Beleg: #982). `/00-intake` kennt nur Wege, die mit einer Code-Änderung enden.

## Lösung

- Die Abnahmesitzung schreibt bei „nicht erreicht“ als eigene Zeile `Fehlt: Nachweis` oder
  `Fehlt: Code` (fehlt beides: `Fehlt: Code`); Auftragstext in `core/hooks/dirigent_abnahme.py`.
- Neuer Befehl `workflow.py nachweis <N>` (neues Modul `core/hooks/nachweis.py`) wertet Issue,
  verknüpfte PRs und die jüngste gültige Abnahme aus und nennt den Weg:
  `WEG=nachweis`, `WEG=bau` oder `WEG=pruefen`, jeweils mit `GRUND=`.
- `core/commands/00-intake.md` ruft den Befehl vor der Bewertung auf (Skill neu generiert).

## Scope

- `core/hooks/nachweis.py` (neu), `core/hooks/workflow.py` (Befehl anmelden), `core/hooks/dirigent_abnahme.py` (Auftragstext)
- `core/commands/00-intake.md` samt generiertem Skill, Tests, CHANGELOG, Version
- Nicht enthalten: Deutung des Abnahme-Freitexts, Änderungen am Ablauf des Dirigenten.

## Acceptance Criteria

- **AC-1:** Given ein offenes Issue mit gemergtem PR und jüngster Abnahme „nicht erreicht“ samt Zeile `Fehlt: Nachweis` / When `workflow.py nachweis <N>` läuft / Then Ausgabe `WEG=nachweis` mit dem Befundtext der Abnahme, und es entsteht kein Workflow.
- **AC-2:** Given der Fall aus AC-1 / When der Befehl läuft / Then ist die Sitzung am Issue registriert; bei fremdem aktivem Eintrag bricht er mit Exit 1 ab, `--uebernehmen` übernimmt ihn.
- **AC-3:** Given eine registrierte Nachweis-Sitzung / When `workflow.py nachweis <N> --fertig` läuft / Then ist der eigene Eintrag am Issue freigegeben, ohne dass ein Workflow abgeschlossen werden muss.
- **AC-4:** Given die jüngste Abnahme enthält `Fehlt: Code` (auch zusammen mit `Fehlt: Nachweis`) / When der Befehl läuft / Then Ausgabe `WEG=bau` und es wird nichts am Issue registriert.
- **AC-5:** Given kein verknüpfter gemergter PR, keine gültige Abnahme, jüngste Abnahme „erreicht“ oder ein geschlossenes Issue / When der Befehl läuft / Then Ausgabe `WEG=bau` ohne Registrierung.
- **AC-6:** Given jüngste Abnahme „nicht erreicht“ ohne `Fehlt:`-Zeile (älterer Kommentar), sonst wie AC-1 / When der Befehl läuft / Then Ausgabe `WEG=pruefen` mit dem Befundtext; mit `--nur-nachweis` (die Sitzung hat den Text gelesen) gilt derselbe Weg wie in AC-1 und AC-2 samt Registrierung.
- **AC-7:** Given `gh` fehlt oder die Abfrage scheitert / When der Befehl läuft / Then Ausgabe `WEG=bau` mit Fehlergrund und Exit 0, der Intake läuft wie bisher weiter.
- **AC-8:** Given der Dirigent startet eine Abnahmesitzung / When er den Auftragstext baut / Then verlangt dieser bei „nicht erreicht“ die Zeile `Fehlt: Nachweis` oder `Fehlt: Code`.
- **AC-9:** Given `/00-intake #<N>` / When der Befehl `WEG=nachweis` ergibt, oder `WEG=pruefen` und der Befundtext nennt nur fehlende Nachweise (dann Aufruf mit `--nur-nachweis`) / Then nennt die Anweisung diese Nachweise als nächsten Schritt statt Track und `workflow.py start`; nennt der Text fehlenden Code oder bleibt es unklar, gilt der bisherige Weg.
- **AC-10:** Given die fehlenden Nachweise sind erbracht / When die Sitzung abschließt / Then schreibt sie den Beleg ans Issue, gibt mit `--fertig` die Registrierung frei und schließt das Issue, damit die Abnahme des Dirigenten erneut prüft.

## Was darf sich nicht ändern

- Die Auswertung der ersten Zeile `Abnahme: erreicht` / `Abnahme: nicht erreicht` im Dirigenten.
- Alle bisherigen Wege (Direkt, Fast Track, voller Prozess) und `workflow.py start`.
- Ohne eingeschaltete Registrierung (`issue_claim`) bleibt der Befehl rein lesend.

## Test Plan

Automatische Tests mit ersetzten `gh`-Abfragen, je ein Fall pro AC-1 bis AC-8 (zuerst rot);
AC-9 und AC-10 prüft ein Test auf Befehlstext und generierten Skill. Voller Testlauf vor dem Ausliefern.

## Definition of Done

- [ ] Fälle „nur Nachweis fehlt“ und „Code fehlt“ durch Tests belegt
- [ ] Voller Testlauf grün, CHANGELOG und Version aktualisiert, veröffentlicht

## Manuelle Test-Schritte

Keine für den PO. Abdeckung durch automatische Tests; zusätzlich ein lesender Lauf gegen ein
echtes Issue während der Umsetzung.

## Inline-Test (wird während Implementierung geschrieben)

- [ ] Fall „nur Nachweis fehlt“ und Fall „Code fehlt“ (Fertig-Kriterium des Issues)
- [ ] Randfälle AC-2, AC-3, AC-5 bis AC-8
