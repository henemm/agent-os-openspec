# Mini-Spec: epic-teile-repo-nummer-989 (Issue #989)

Die Epic-Abnahme merkt sich die Teile eines Epics nur als Nummern. Ein neuer Teil aus einem
anderen Repo mit bereits bekannter Nummer löst nach `nicht_erreicht` keine neue Runde aus.
Zusätzlich setzt der Dienst für jedes Epic-Teil das Repo des Epics ein (`_soll_von`,
`dirigent_abschluss.anfordern`), ein fremdes Teil kommt also als `<epic-repo>#n` an.

## Scope

- In: `core/hooks/dirigent.py` (`_soll`), `dirigent_dienst.py` (`_soll_von`),
  `dirigent_epic.py`, `dirigent_abschluss.py`, neuer Test, CHANGELOG, Patch-Version.
- Out: gleicher Repo-Name bei anderem Besitzer (Punkt „Am Rand“ im Issue).

## Was ändert sich

1. `_soll` übernimmt je Sub-Issue das Repo aus `repository_url` (letztes Pfadstück; an echten
   Daten von #894 geprüft) als Feld `repo`. Fehlt die Angabe, bleibt das Feld weg.
2. `_soll_von` und `anfordern` setzen das Epic-Repo nur noch ein, wenn das Teil kein `repo` hat.
3. `teile` in `epic_abnahmen.json` wird als Liste `repo#n` geschrieben (beim Start der
   Epic-Abnahme und beim Start der Abschluss-Sitzung).
4. Bestehende Ablage: reine Zahlen gelten beim Lesen als `<Epic-Repo>#n`.

## Acceptance Criteria

- **AC-1:** Given ein Sub-Issue mit `repository_url` eines anderen Repos / When das Soll des Epic-Auftrags ermittelt wird / Then trägt das Teil dieses Repo, nicht das Repo des Epics.
- **AC-2:** Given Runde `nicht_erreicht` mit gemerktem Teil `<epic-repo>#5` und alle Teile fertig / When ein Teil `<anderes-repo>#5` dazukommt / Then startet eine neue Epic-Abnahme.
- **AC-3:** Given eine alte Ablage mit reinen Zahlen und unveränderte Teile des Epic-Repos / When der Dienst läuft / Then startet keine neue Epic-Abnahme.
- **AC-4:** Given ein Epic mit Teilen aus zwei Repos / When die Epic-Abnahme oder die Abschluss-Sitzung startet / Then steht `teile` als Liste `repo#n` in der Ablage.
- **AC-5:** Given ein Epic mit fremdem Teil, dessen Abnahme unter seinem Repo noch offen ist / When die Abschluss-Sitzung angefordert wird / Then wird die Anforderung mit „Teile nicht fertig“ abgelehnt.

## Was darf sich nicht ändern

- Epics, deren Teile alle im Epic-Repo liegen, verhalten sich wie bisher.
- `_soll` vergleicht intern weiterhin nur Nummern (Vorgänger, offene PRs).

## Known Limitations

- Offene PRs werden weiter nur im Epic-Repo gesucht; gleiche Nummern aus zwei Repos im selben
  Epic teilen sich die nummernbasierte Zuordnung in Planung und Stand.
- Liegt in einer alten Ablage `nicht_erreicht` mit fremdem Teil, startet einmalig eine
  zusätzliche Runde.
- Ein fremdes Teil braucht den gleichnamigen lokalen Ordner (wie bei Ketten).

## Test Plan

`tests/test_dirigent_teile_repo_989.py` (zuerst rot), je AC mindestens ein Verhaltenstest mit
Attrappen für `gh` und herdr; danach die volle Suite mit `pytest -n 4`. Keine manuellen Schritte.

## Definition of Done

- AC-1 bis AC-5 durch Tests belegt, volle Suite grün.
- CHANGELOG und Patch-Version aktualisiert, `.claude/agents` und `skills/` unverändert.
- Ausgeliefert (PR gemergt, Version veröffentlicht), Issue #989 geschlossen.
