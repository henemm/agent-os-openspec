# Mini-Spec: epic-verknuepfung-982 (Issue #982)

Anlass: #979 („Teil von Epic #894“) wurde nicht am Epic verknüpft. Der Dienst zählte das Epic als fertig und
startete die Epic-Abnahme, obwohl dieser Teil offen war.

## Scope

- In: `core/hooks/post_bash.py` (Erkennung, Ziel-Repo), `core/hooks/next_suggestion.py` (Textsuche, verschachtelte
  Unter-Issues), `core/hooks/dirigent.py` (`_soll`, `plan`), `core/hooks/dirigent_dienst.py` und
  `core/hooks/dirigent_abschluss.py` (Repo je Teil behalten), Tests, CHANGELOG, Patch-Version.
- Out: nachträgliches Verknüpfen bestehender Issues (außer Nachweis unten); Starten von Teilen aus fremden Repos.

## Acceptance Criteria

- **AC-1:** Given `gh issue create` mit „Teil von“ oder „Part of“, gefolgt von `#N`, `Epic #N` oder `epic #N` in
  Titel, `--body` oder `--body-file` / When der Befehl gelingt / Then wird das neue Issue unter #N im selben Repo gehängt.
- **AC-2:** Given „Teil von `repo#N`“ oder „Teil von `owner/repo#N`“ (auch mit „Epic “ davor) / When das neue Issue
  angelegt ist / Then wird es unter #N im genannten Repo gehängt (ohne Besitzer gilt der des neuen Issues);
  Erfolg und Fehlschlag werden mit dem Ziel-Repo gemeldet.
- **AC-3:** Given ein offenes Issue mit „Teil von Epic #E“ oder dem eigenen Repo als Präfix / When der Vorschlag
  „nächste Aufgabe“ über den Issue-Text sucht / Then zählt es zum Epic #E; ein Präfix eines anderen Repos zählt nicht.
- **AC-4:** Given ein Epic mit offenem Unter-Issue aus einem fremden Repo / When der Dienst Soll und Plan bildet /
  Then zählt es als offener Teil mit seinem eigenen Repo, das Epic gilt nicht als fertig, und es wird nicht gestartet.
- **AC-5:** Given ein Unter-Issue aus einem fremden Repo mit derselben Nummer wie ein eigenes Issue / When der Dienst
  plant / Then beeinflusst es weder Vorgänger noch Sitzungen des eigenen Issues (kein Schließen, keine Freigabe),
  und seine Unter-Issues werden nicht unter der Nummer im eigenen Repo abgefragt.

## Was darf sich nicht ändern

- Befehle ohne `gh issue create`, ohne „Teil von“ oder ohne Issue-URL lösen keinen API-Aufruf aus.
- Fehlschläge bleiben eine Meldung, der Exit-Code bleibt 0.
- Fehlen `repository_url` oder `parent_issue_url` in den Daten, gilt ein Teil wie bisher als eigener.

## Manuelle Test-Schritte

Keine. Nachweis nach der Veröffentlichung durch Claude: #979 bzw. ein neues echtes Issue mit „Teil von Epic #N“
erscheint ohne Nacharbeit am Epic.

## Inline-Test (wird während Implementierung geschrieben)

- [ ] `tests/test_epic_verknuepfung_982.py`: AC-1 bis AC-5 mit nachgebildeten `gh`-Antworten, zuerst rot, dann grün

## Test Plan

Unit-Tests in `tests/test_epic_verknuepfung_982.py` mit nachgebildeten `gh`-Antworten (AC-1 bis AC-5), zuerst rot,
dann grün; bestehende Tests zu #900, #610 und #938 bleiben grün.

## Definition of Done

`pytest -n 4` ohne neue Fehler, CHANGELOG und Patch-Version angehoben, PR gemergt, Version veröffentlicht, Nachweis
mit einem echten Issue am Epic erbracht.
