# Mini-Spec: Leeren mit Fortsetzung hängt nicht mehr an Phantom-Hintergrundaufgaben (#1178)

Befund: Analyse-Kommentar in #1178 (21.12.2026). Der Stop-Hook in `core/hooks/herdr_kontext.py`
(`stop()`) bricht das automatische Leeren ab, sobald `background_tasks` nicht leer ist. Nach einem
`/clear` bleiben dort fertige Aufgaben mit ausstehender Meldung aus dem alten Gespräch stehen; das
neue Gespräch kennt sie nicht, wartet nicht auf sie, und das Leeren unterbleibt dauerhaft
(Meditationstimer t7p, dreimal am 21.12.).

## Scope
- `core/hooks/herdr_kontext.py`: `stop()` (Auswertung `background_tasks`), `_hintergrund_text`, `_leeren` (Fehlerprotokoll).
- `tests/test_herdr_kontext_1178.py`: neue Tests.
- `changes/1178-hintergrund-phantom.md`: Notizdatei.

## Acceptance Criteria
- **AC-1:** Given eine Bausitzung über der Schwelle / When `background_tasks` nur Einträge enthält, deren Status gesetzt und nicht `running` ist / Then hält das das Leeren nicht auf; die Einträge stehen im Fortsetzungsauftrag (wie beim Leitstand).
- **AC-2:** Given eine Bausitzung über der Schwelle / When ein Eintrag mit Status `running` (oder ohne Status) eine Kennung hat, die im aktuellen Gesprächsprotokoll (`transcript_path`) nicht vorkommt / Then hält er das Leeren nicht auf und steht im Fortsetzungsauftrag.
- **AC-3:** Given eine Bausitzung über der Schwelle / When ein Eintrag `running` (oder ohne Status) ist und seine Kennung im aktuellen Gesprächsprotokoll vorkommt / Then bleibt es beim bisherigen Verhalten: nicht geleert, Grund „Hintergrundbefehle laufen“.
- **AC-4:** Given `transcript_path` fehlt oder ist nicht lesbar, oder ein laufender Eintrag hat keine Kennung / When der Stop-Hook prüft / Then zählt der Eintrag vorsichtshalber als aufhaltend (bisheriges Verhalten).
- **AC-5:** Given das Leeren wird wegen Hintergrundaufgaben nicht gemacht / When die Protokollzeile geschrieben wird / Then nennt sie Art, Status und Kennung der aufhaltenden Aufgaben (höchstens fünf), z. B. `Hintergrundbefehle laufen (shell/running/b7y5ugb30)`.
- **AC-6:** Given `hc keys /clear` scheitert in `_leeren` / When die Protokollzeile geschrieben wird / Then enthält sie Exit-Code und Fehlertext (`hc keys /clear fehlgeschlagen (Exit N: …)`).

## Test Plan
- Unit-Tests mit Fake-`hc` und Fixture-Protokolldatei: je AC ein Test (rot vor dem Fix für AC-1, AC-2, AC-5, AC-6).
- Lauf `tests/test_herdr_kontext*.py` komplett grün.

## Definition of Done
- AC-1 bis AC-6 durch Tests belegt, betroffene Testdateien grün, Notizdatei vorhanden, ausgeliefert und veröffentlicht.

## Was darf sich nicht ändern
- Leitstand-Sitzungen leeren weiter auch bei laufenden Hintergrundaufgaben und listen sie im Auftrag.
- Echte laufende Aufgaben des aktuellen Gesprächs halten das Leeren weiter auf (t6y-Fall: nach Ende automatisch geleert).
- Alle übrigen Abbruchgründe von `stop()` unverändert.

## Manuelle Test-Schritte
1. Keine (automatisiert in `tests/test_herdr_kontext_1178.py`).

## Inline-Test (wird während Implementierung geschrieben)
- [ ] Test je AC-1 bis AC-6 in `tests/test_herdr_kontext_1178.py`
