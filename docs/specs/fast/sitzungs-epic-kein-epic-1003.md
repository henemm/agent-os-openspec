# Mini-Spec: Vorschlag nach Abschluss nennt kein Teil-Issue als Sammelaufgabe (#1003)

Befund: `workflow.py endstate` meldet `epic-leer` für die Nummer aus dem Namen des
Arbeitsbereichs, auch wenn diese Nummer keine Sammelaufgabe ist. `parse_session_scope`
(`herdr_bridge.py`) nimmt die erste `#N` im Label ungeprüft als Epic, `_fetch_session`
(`next_suggestion.py`) prüft das nicht.

N ist eine Sammelaufgabe, wenn N das Label `epic` trägt, Unter-Issues hat oder ein offenes
Issue „Teil von #N“ nennt.

## Acceptance Criteria
- **AC-1:** Given der Arbeitsbereich heißt „#N …“, N ist keine Sammelaufgabe und hat ein Eltern-Issue E im selben Repo / When `endstate` läuft / Then gilt E als Sitzungs-Epic: Vorschlag ist das erste freie Teil von E, ohne freies Teil nennt `SUGGEST_EPIC` die Nummer E, nie N.
- **AC-2:** Given der Arbeitsbereich heißt „#N …“, N ist keine Sammelaufgabe und hat kein Eltern-Issue im selben Repo / When `endstate` läuft / Then gilt die übliche Rangfolge ohne Sitzungs-Epic, und `epic-leer` erscheint nicht.
- **AC-3:** Given N hat keine Unter-Issues, trägt aber das Label `epic` oder wird von einem offenen Issue mit „Teil von #N“ genannt / When `endstate` läuft / Then bleibt N das Sitzungs-Epic wie bisher.
- **AC-4:** Given N hat keine Unter-Issues und lässt sich nicht lesen (404 oder Fehler beim Abruf von N oder seines Eltern-Issues) / When `endstate` läuft / Then bleibt das Verhalten wie bisher (N als Epic), der Lauf endet mit Exit 0.
- **AC-5:** Given eine andere Sitzung bearbeitet ein Teil-Issue / When N auf das Eltern-Epic E aufgelöst wird oder ohne Epic bleibt / Then wird dieses Teil weiterhin nicht vorgeschlagen.

## Was darf sich nicht ändern
- Arbeitsbereiche echter Sammelaufgaben (mit Unter-Issues) verhalten sich unverändert, auch ohne das Wort „Epic“ im Namen, und brauchen keinen zusätzlichen Abruf.
- Ohne herdr oder ohne `#N` im Namen: unverändert.

## Manuelle Test-Schritte
1. Im Arbeitsbereich „#1003“ `workflow.py endstate 989` ausführen: `SUGGEST_EPIC` ist nicht 1003.

## Inline-Test (wird während Implementierung geschrieben)
- [ ] `tests/test_sitzungs_backlog_613_610.py`: je ein Fall für AC-1 bis AC-5 mit dem `gh`-Stub

## Scope
- `core/hooks/next_suggestion.py`
- `tests/test_sitzungs_backlog_613_610.py`
- CHANGELOG, Version

## Definition of Done
- [ ] Tests grün (Unit, rot vor grün)
- [ ] Fall aus dem Issue nachgestellt: kein Teil-Issue mehr als Sammelaufgabe
- [ ] CHANGELOG und Version aktualisiert

## Test Plan
- Unit: `endstate` mit `gh`- und `herdr`-Stub je Fall AC-1 bis AC-5.
- Regression: bestehende Fälle in `tests/test_sitzungs_backlog_613_610.py` unverändert grün.
