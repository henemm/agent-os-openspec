# Mini-Spec: fix-1035-dirigent-fehlstart-reste

Issue #1035 (Befunde F011–F013 aus #981). Regel ohne Modell.

## Verhalten

- **F011 (Befehlsname):** Zeigt der Bildschirm beim ersten Fehlstart, dass der Zielrechner den
  Befehl nicht kennt (`Unknown command` / `Unknown skill`), nutzt der zweite Start den
  Kurzbefehl `/00-intake`. Bei jedem anderen Fehlstart bleibt es beim vollen Namen.
- **F012 (Limit-Frist):** Ruht die Sitzung wegen des Nutzungslimits, wird wie bisher nur die Frist
  neu gesetzt. Ist der Rechner laut Dienst nicht (mehr) gesperrt und steht nur noch die Meldung
  oder ein Pauseneintrag, gilt das höchstens 6 Stunden; danach zählt es als Fehlstart.
- **F013 (Schreibsperre):** `fehlstart frei` nimmt dieselbe Sperre wie der Dienstlauf, wartet bis
  zu 120 Sekunden und meldet sonst einen Fehler, ohne etwas zu schreiben.

## Acceptance Criteria

- **AC-1:** Given ein Issue ohne früheren Fehlstart und ein eindeutiger Plugin-Schlüssel / When der Dienst startet / Then lautet der Startbefehl wie bisher `/agent-os-openspec:00-intake #N`
- **AC-2:** Given der erste Fehlstart zeigte auf dem Bildschirm einen unbekannten Befehl / When der Dienst den zweiten Start ausführt / Then lautet der Startbefehl `/00-intake #N`
- **AC-8:** Given der erste Fehlstart hatte eine andere Ursache (Bildschirm ohne diese Meldung oder unlesbar) / When der zweite Start läuft / Then bleibt es beim vollen Befehlsnamen
- **AC-9:** Given ein Pauseneintrag zur Sitzung, Rechner nicht gesperrt / When mehr als 6 Stunden seit der ersten Limit-Beobachtung vergangen sind / Then wird der Fehlstart gezählt
- **AC-3:** Given eine tokenlose ruhende Sitzung mit stehengebliebener Limit-Meldung, Rechner nicht gesperrt / When mehr als 6 Stunden seit der ersten Limit-Beobachtung vergangen sind / Then wird der Fehlstart gezählt und der Bereich geschlossen
- **AC-4:** Given dieselbe Sitzung innerhalb der 6 Stunden, oder der Rechner ist laut Dienst gesperrt (auch länger als 6 Stunden) / When der Dienstlauf prüft / Then wird nur die Frist neu gesetzt, nichts geschlossen
- **AC-5:** Given ein neuer Start desselben Issues / When der Vermerk geschrieben wird / Then beginnt die 6-Stunden-Zählung neu
- **AC-6:** Given der Dienstlauf hält die Sperre und gibt sie innerhalb der Wartezeit frei / When `fehlstart frei` läuft / Then wartet der Aufruf und hebt danach Vermerk und Zähler auf
- **AC-7:** Given die Sperre bleibt länger als die Wartezeit belegt / When `fehlstart frei` läuft / Then meldet der Aufruf einen Fehler mit Rückgabe 1 und ändert keine Datei

## Was darf sich nicht ändern

- Zwei Fehlstarts sperren weiterhin ohne Zeitablauf; ein gültiges Nutzungslimit zählt nicht (F009).
- `merken`, `gesperrt` und `pruefen` werfen nie.

## Manuelle Test-Schritte

Keine; alles automatisiert.

## Inline-Test (wird während Implementierung geschrieben)

- [ ] `tests/test_dirigent_fehlstart_reste_1035.py` zu AC-1 bis AC-9

## Scope

`core/hooks/dirigent_fehlstart.py`, `core/hooks/dirigent_dienst.py`, ein neuer Test, Doku/Version.
Nicht dabei: Erkennung installierter Plugins auf Zielrechnern.

## Test Plan

Neue Tests zu AC-1 bis AC-9 (erst rot, dann grün), danach die volle Testreihe mit `-n 4`.

## Definition of Done

Alle AC belegt, Testreihe grün, CHANGELOG und Version aktualisiert, ausgeliefert, Issue geschlossen.
