# Mini-Spec: Fertige Sitzung schließt sich auch ohne Auftrag und Registereintrag (#1247)

Ursache: `herdr_selbst_schliessen.handle` startet den Schließer nur, wenn `sitzungs_issues()` Nummern
liefert. Die kamen nur aus dem Auftrag. `/00-intake #N` legt keinen Auftrag an; der Claim ins
Sitzungsregister ist ein manueller Schritt, fehlte bei 4 von 5 Sitzungen und verfällt, sobald der
aktive Workflow endet oder wechselt (`_claim_holds`). Der Hook endete still.

Lösung: Beim Prompt (`UserPromptSubmit`) liest der Hook die Nummer direkt hinter `/00-intake` (nur am
Promptanfang) und legt sie je Terminal ab, zusammen mit der Erzeugungszeit des Terminals
(`hc get`, `created_ms`). Zum Schließen zählen Auftrag und diese Nummer; das Sitzungsregister nur als
Rückfall, wenn der Auftrag leer ist (dann gilt es zusammen mit der gemerkten Nummer; alle müssen CLOSED sein). Die Datei wird beim erfolgreichen Entfernen gelöscht.

## Scope
- `core/hooks/herdr_selbst_schliessen.py` (Datei < 5, ca. 80 Zeilen App-Code, Funktionen < 50 Zeilen)
- neue Testdatei, Anpassung der Stub-Signatur in `tests/test_herdr_selbst_schliessen_1214.py`, CHANGELOG, Versionsnummer

## Acceptance Criteria
- **AC-1:** Given Prompt `/00-intake #N` ohne Auftrag und ohne Registereintrag / When die Sitzung mit „✅ Erledigt“ endet, Issue N geschlossen und Workflow fertig / Then wird der Schließer gestartet.
- **AC-2:** Given dieselbe Lage, aber Issue N offen (oder Workflow nicht fertig) / When „✅ Erledigt“ / Then bleibt das Terminal stehen.
- **AC-3:** Given ein Prompt mit weiteren Nummern im Auftragstext oder `/00-intake` nicht am Anfang / When der Hook liest / Then zählt nur die Nummer direkt hinter `/00-intake` am Promptanfang; ein neuer `/00-intake` ersetzt die gemerkte Nummer.
- **AC-4:** Given eine später neu vergebene Terminal-Kennung (andere Erzeugungszeit oder `hc get` scheitert) / When „✅ Erledigt“ / Then erbt sie die Nummer nicht und es wird nichts geschlossen.
- **AC-5:** Given `/clear` im selben Terminal / When „✅ Erledigt“ / Then bleibt die Nummer erhalten (gleiche Erzeugungszeit).
- **AC-6:** Given erfolgreiches Entfernen des Terminals / Then ist die Datei mit der gemerkten Nummer gelöscht.
- **AC-7:** Given kein Auftrag, aber ein Registereintrag `issue` der eigenen Sitzung (Payload-`session_id`) / When „✅ Erledigt“ und Issue geschlossen / Then wird geschlossen; ohne jede Nummer nie.

## Was darf sich nicht ändern
- Alle Bedingungen aus #1214: „✅ Erledigt“ als letzte Fußzeile, Workflow `done`, alle Issues CLOSED, Marke je Terminal, nie der ganze Bereich.
- Keine Sitzung schließt sich bei offenem Issue, laufender Fortsetzung per `/clear` oder `handoff --same`.

## Manuelle Test-Schritte
1. Keine; alles automatisiert, dazu Beleg mit zwei Wegwerf-Terminals (Issue-Kommentar #1247).

## Inline-Test
- [x] `tests/test_selbst_schliessen_register_1247.py`: AC-1 bis AC-7; dazu `tests/test_herdr_selbst_schliessen_1214.py` unverändert grün

## Test Plan
- Tests zuerst rot (5 Fehlschläge), dann grün; 77 Tests in beiden Dateien.

## Definition of Done
- AC-1 bis AC-7 durch Tests belegt, Version veröffentlicht, #1247 geschlossen.
