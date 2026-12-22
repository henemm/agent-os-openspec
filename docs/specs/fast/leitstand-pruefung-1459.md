# Mini-Spec: leitstand-pruefung-1459 (Issue #1459)

Der Leitstand gibt veraltete Warte-Hinweise weiter („Sitzung X wartet auf dich“), obwohl die Sitzung
längst weiter ist. PO 22.12.: „Das funktioniert doch nie!!! Du musst etwas Grundsätzliches ändern.“
Ein Satz im Auftrag reicht nicht; die Sperre muss deterministisch sein.

## Scope

- In: Sperre im Stop-Hook gegen veraltete Warte-Hinweise in Leitstand-Antworten.
- Out: Prüffrage im Leitstand-Auftrag; Stand-Sicherung „Offen beim PO“ (#1466); Cockpit-Live-Zustand
  fremder Fragen (#1374/#1315); AMBIGUOUS-Weg (#1458). Zuschnitt vom Leitstand t13m bestätigt.

## Was ändert sich

Nennt die Antwort eines Leitstands (Rolle `leitstand`) ein Terminal (`tNN`) als wartend, in einer
`❗ Du:`-Zeile oder im Satz „wartet auf dich/deine Antwort/dein approved“, prüft der Stop-Hook
dessen Status per `hc get`. Wartet es nicht mehr (Status weder `blocked` noch `waiting`), hält er
die Antwort an: „Sitzung X wartet nicht mehr, Hinweis streichen“. Regelweg ohne Modell, fail-open
bei Fehlern, keine neuen Berechtigungen oder Schlüssel.

## Acceptance Criteria

- **AC-1:** Given eine Leitstand-Antwort, die ein Terminal als wartend nennt / When dessen Status nicht mehr wartend ist / Then hält der Stop-Hook die Antwort mit „wartet nicht mehr“ an.
- **AC-2:** Given dieselbe Antwort / When das Terminal noch wartet, der Status unlesbar ist oder die Rolle nicht `leitstand` ist / Then passiert nichts.

## Test Plan

Neuer Test `tests/test_leitstand_warte_hinweis_1459.py` mit gestubptem `hc get`: nicht wartend (angehalten), wartend, unlesbar, andere Rolle.

## Definition of Done

AC-1 und AC-2 erfüllt, Tests grün, Notizdatei `changes/1459-leitstand-pruefung.md` liegt bei (Version und CHANGELOG setzt `release.yml`, #1326).
