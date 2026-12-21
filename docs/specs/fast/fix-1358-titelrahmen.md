# Mini-Spec: fix-1358-titelrahmen (Issue #1358)

Ruhende Sitzungen mit langem Sitzungstitel werden nicht nachgeladen: Die obere
Trennlinie der Eingabezeile lautet dann `<Titel>… ─` (kein Strich am Anfang, einer
am Ende). `_is_rule` in `core/hooks/plugin_refresh.py` erkennt sie nicht, die
Eingabezeile gilt als „unklar“ und die Sitzung bleibt für immer auf dem alten Stand.
Beleg: imac/t3s am 21.12.2026 (leere Eingabezeile, Status done).

## Scope

- In: Erkennung dieser Titel-Trennlinie in `core/hooks/plugin_refresh.py`, Test,
  Notizdatei `changes/1358-titelzeile.md`.
- Out: andere Leser des Schirms (`herdr_kontext.py`; hat er denselben Fehler, wird
  das nur gemeldet), Sende-Weg, Zeitplan des Nachladens.

## Acceptance Criteria

- **AC-1:** Given eine Eingabezeile mit leerem `❯`, deren obere Trennlinie aus gekürztem Titel, `… ─` besteht / When die Zeile geprüft wird / Then gilt sie als leer
- **AC-2:** Given dieselbe Titel-Trennlinie und getippter, nicht grauer Text hinter `❯` / When die Zeile geprüft wird / Then gilt sie nicht als leer und nichts wird gesendet
- **AC-3:** Given eine kurze Inhaltszeile (unter 20 Zeichen) oder eine Zeile mit `❯`, die auf `─` endet / When die Zeile geprüft wird / Then zählt sie nicht als Trennlinie

## Was darf sich nicht ändern

- Gesendet wird nur `/reload-plugins --force`, nie in die eigene Sitzung, nie bei Text
  in der Eingabezeile, je Sitzung und Version genau einmal.
- Nicht lesbare oder mehrzeilige Eingabezeilen bleiben „unklar“.

## Test Plan

- Fälle zu AC-1 bis AC-3 in `tests/test_plugin_refresh_746.py`, zuerst rot, dann grün
- Gesamte Datei `tests/test_plugin_refresh_746.py` läuft grün
- Nach der Veröffentlichung lädt die ruhende Sitzung imac/t3s von selbst nach

## Definition of Done

- AC-1 bis AC-3 durch Tests belegt
- Notizdatei `changes/1358-titelzeile.md` liegt im selben PR
- Version veröffentlicht, Nachladen ruhender Sitzungen im Issue belegt
