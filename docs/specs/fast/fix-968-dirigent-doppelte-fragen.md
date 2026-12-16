# Mini-Spec: fix-968-dirigent-doppelte-fragen (Issue #968)

Sind mehrere Aufträge desselben Repos angemeldet, meldet jeder davon jede Sitzung des Repos, auch
die fremder Epics. `dirigent.plan()` wertet alle Sitzungen ohne Abgleich mit dem Soll aus
(`core/hooks/dirigent.py`), und der Störungsschlüssel beginnt mit dem Auftrag
(`core/hooks/dirigent_stoerung.py`). Ein Vorfall startet so mehrere Fragesitzungen.

## Scope

- In: `core/hooks/dirigent.py`, `core/hooks/dirigent_dienst.py`, `core/hooks/dirigent_stoerung.py`,
  neuer Test `tests/test_dirigent_doppelfragen_968.py`, CHANGELOG, Patch-Version.
- Out: Störungen ohne Sitzungsbezug (`fehler`, `stillstand` bleiben je Auftrag), Abnahme,
  Epic-Abnahme, Abschluss, `anstossen`, `schliessen`, `starten`, #966.

## Was ändert sich

1. **Nur eigene Sitzungen melden.** `plan()` erzeugt `melden_wartet`, `melden_steht` und
   `melden_haenger` nur für Sitzungen aus `ist["eigene"]` (Paare aus Repo und Issue). Fehlt der
   Schlüssel, gilt das bisherige Verhalten. Eigene Aufgaben sind das Soll des Auftrags und beim
   Epic-Auftrag zusätzlich das Epic selbst.
2. **Ein Issue, ein Zuständiger.** Gehört ein Issue zu mehreren Aufträgen, meldet es je Lauf nur
   der erste in der Auftragsliste.
3. **Keine zweite Fragesitzung.** Fällt der Zuständige in einem Lauf aus (Soll nicht ermittelbar),
   übernimmt der nächste Auftrag, startet aber keine Fragesitzung, wenn ein anderer angemeldeter
   Auftrag für dieselbe Art und dasselbe Issue (`repo#n`) schon eine offen hat.
4. **Belegung unverändert.** Fremde Sitzungen zählen weiter für Plätze und `belegt`.
5. **Altbestand.** `stoerungen.json` behält Format und Schlüssel; jeder Auftrag trägt weiterhin nur
   Einträge mit seinem eigenen Präfix aus. Alte Doppeleinträge ohne Pane fallen im nächsten Lauf
   weg, solche mit Pane werden wie jede erledigte Fragesitzung geschlossen.

Folge: Eine Sitzung, die zu keinem angemeldeten Auftrag gehört, wird vom Dirigenten nicht mehr als
wartend, stehend oder hängend gemeldet und erscheint nicht in `wartet.json`.

## Test Plan

- [ ] Zwei Aufträge desselben Repos, eine hängende Sitzung eines davon: genau eine Fragesitzung.
- [ ] Hängende Sitzung eines Issues, das in beiden Aufträgen steht: je Lauf genau eine
      Meldezeile im Protokoll und insgesamt genau eine Fragesitzung.
- [ ] Folgelauf, in dem das Soll des ersten Auftrags ausfällt: wieder genau eine Meldezeile (nun
      vom zweiten Auftrag, der erste meldet in diesem Lauf nur den Ausfall), keine neue
      Fragesitzung zu dem Issue.
- [ ] Sitzung außerhalb aller Aufträge: keine Meldung, zählt aber für die Belegung.
- [ ] Ein Auftrag trägt den Störungseintrag eines anderen nicht aus.

## Acceptance Criteria

- **AC-1:** Bei zwei Aufträgen desselben Repos und einer hängenden Sitzung startet ein Lauf genau
  eine Fragesitzung, und zwar für den Auftrag, zu dessen Aufgaben die Sitzung gehört.
- **AC-2:** Gehört das Issue der hängenden Sitzung zu beiden Aufträgen, entsteht je Lauf genau eine
  Meldezeile und insgesamt eine Fragesitzung; das gilt auch in Folgeläufen, in denen das Soll eines
  der beiden Aufträge nicht ermittelbar ist.
- **AC-3:** Sitzungen fremder Aufträge belegen weiterhin Plätze: ein Auftrag startet auf einem
  dadurch vollen Rechner nichts.
- **AC-4:** Störungseinträge in `stoerungen.json` werden nur vom Auftrag ausgetragen, dessen
  Präfix sie tragen; vorhandene Einträge bleiben ohne Umstellung lesbar.
- **AC-5:** Die volle Testsuite ist mit `pytest -n 4` grün.

## Definition of Done

- AC-1 bis AC-5 erfüllt, vor Umsetzung und Ausliefern mit `origin/main` abgeglichen (#966),
  CHANGELOG und Patch-Version, ausgeliefert, Version veröffentlicht.
- Im Betrieb zeigt `dirigent.log` mit mindestens zwei Aufträgen keine doppelte Fragesitzung; dann
  Issue #968 schließen.
