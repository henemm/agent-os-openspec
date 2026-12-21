# Mini-Spec: Fragen der Arbeitssitzungen gehen an den Leitstand (#1378)

## Acceptance Criteria
- **AC-1:** Given der aktive Workflow wartet (Endzustand `you`) und die letzte Antwort endet mit einer eigenen „❗ Du:“-Zeile / When die Sitzung anhält / Then meldet `herdr_needs_you.py` den Text dieser Zeile, nicht den Standardsatz des Workflows; ohne „❗ Du:“-Zeile bleibt der Standardsatz.
- **AC-2:** Given ein Projekt hat eine laufende Leitstand-Sitzung (Label `openspec.rolle=leitstand`) / When eine andere Sitzung dieses Projekts auf eine Rückfrage, Erlaubnis, Freigabe (`approved`, `go`) oder einen Arbeitsschritt wartet / Then erzeugt das Cockpit für sie in den ersten 15 Minuten des Wartens keine Karte beim PO (danach AC-8).
- **AC-3:** Given derselbe Aufbau / When die wartende Sitzung `override` oder „Test möglich“ braucht (Wörter, die nur der PO geben kann) / Then bleibt die Karte beim PO.
- **AC-4:** Given ein Projekt ohne Leitstand-Sitzung, oder die Karte gehört dem Leitstand selbst, oder sie wurde abgelegt (`openspec.frage.*`) / When das Cockpit den Stapel baut / Then bleibt die Karte wie bisher sichtbar; ein Leitstand eines anderen Projekts blendet nichts aus.
- **AC-5:** Given die Anleitung `core/agents/leitstand.md` / When der Leitstand eine Wartemeldung bekommt / Then verlangt sie: Technisches selbst entscheiden, Arbeitsschritte fortsetzen, an den PO nur Produktfragen (Richtung/Umfang, Entwurfsauswahl, Geräte, Kosten, Unumkehrbares) über `scripts/entscheidung.py ablegen`, unvollständige Fragen an den Absender zurück, nie `AskUserQuestion`, nie ein nacktes `hc label openspec.frage`.
- **AC-6:** Given eine Frage ohne Möglichkeiten mit Folgen, Empfehlung oder Grund / When `entscheidung.py ablegen` läuft / Then Exit 1, kein Label und keine Datei.
- **AC-7:** Given eine Arbeitssitzung wartet und hat ihre Frage gemeldet / When `leitstand_warten.py` die Sitzungen abgleicht / Then enthält die Weckmeldung an den Leitstand genau diesen Fragetext.
- **AC-8:** Given eine nach AC-2 ausgeblendete Sitzung wartet seit 15 Minuten oder länger (Leitstand reagiert nicht oder darf nicht freigeben), oder ihr Wartebeginn ist unbekannt / When das Cockpit den Stapel baut / Then erscheint die Karte wieder beim PO.
- **AC-9:** Given eine Wegwerf-Sitzung in einem Projekt mit laufendem Leitstand / When sie eine Frage stellt und wartet (echter Lauf, führt die Sitzung selbst aus) / Then liegt als Kommentar in #1378 ein Beleg: die Weckmeldung beim Leitstand enthält die Frage, der Cockpit-Stapel enthält keine Karte dieser Sitzung.

## Was darf sich nicht ändern
- Meldungen ohne wartende Sitzung, `SessionEnd`/`UserPromptSubmit`-Verhalten des Hooks, Zustellen von Antworten.
- Die Weckmeldung `leitstand_warten.py` (sie liest die gemeldete Frage bereits).

## Grenzen
- Automatisches Starten eines fehlenden Leitstands ist nicht Teil dieses Schritts (#1381); ohne Leitstand bleibt alles beim PO, es geht keine Frage verloren.
- `override` und „Test möglich“ bleiben beim PO (AC-3): Der Leitstand kann diese Wörter nicht selbst geben, eine ausgeblendete Karte würde die Arbeit festhalten.
- Keine neuen Ansichten (#1379, #1380).

## Manuelle Test-Schritte
1. Keine für den PO; den echten Lauf (AC-9) führt die Sitzung selbst aus.

## Inline-Test (wird während Implementierung geschrieben)
- [ ] `tests/test_leitstand_fragen_1378.py`: AC-1 bis AC-8 (AC-9 ist der echte Lauf)
