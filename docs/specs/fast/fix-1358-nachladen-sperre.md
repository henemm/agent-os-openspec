# Mini-Spec: fix-1358-nachladen-sperre (Issues #1358, #1372)

Eine neue Plugin-Version kommt auf iMac, Server und wild-server nicht von selbst an.
Beleg zu v4.104.0 (21.12.2026): Die Veröffentlichung von v4.103.3 (13:28 UTC) startete
auf dem MacBook Pro einen Lauf, der wegen einer arbeitenden Sitzung bis zu 30 Minuten
weiter wiederholte und dabei die Sperre `plugin_refresh.lock` hielt. Der Lauf zu
v4.104.0 (13:54 UTC, aus `ship.py`) fand die Sperre belegt und beendete sich still
(`main`: `if not acquire_lock(): return 0`). Folgen: auf dem MacBook Pro blieben die
Projekt-Einträge auf 4.103.3 (erst ein Lauf um 14:19 UTC hob sie an), das Ziel im
Zustand blieb 4.103.3, und `spread_to_machines` lief nicht: `plugin_refresh.py` auf
iMac und Server trägt weiter den Zeitstempel 13:29 UTC. Der laufende alte Lauf prüft nie
auf eine neuere Version. Zweiter Befund: auf andere Rechner wird `__file__` kopiert,
also der Stand der ausliefernden Sitzung (v4.104.0 wurde mit dem Code aus 4.103.1
ausgerollt), nicht der gerade installierte; daher der ältere Stand auf wild-server.

## Scope

- In: `core/hooks/plugin_refresh.py` (Übergabe bei belegter Sperre, neuester Stand beim
  Verteilen, kurzes Protokoll, Titel-Trennlinie nur mit höchstens einem führenden
  Leerzeichen, #1372 Punkt 1), `core/hooks/herdr_kontext.py` (`_trennlinie` erkennt die
  Titel-Trennlinie, #1372 Punkt 2), Tests, Notizdatei `changes/1358-nachladen-sperre.md`.
- Out: Sende-Weg und Leitplanken des Nachladens, Zeitplan (`check_interval_minutes`,
  `retry_minutes`), `ship.py`.

## Acceptance Criteria

- **AC-1:** Given ein Lauf hält die Sperre / When ein zweiter Lauf (`run` oder `update`) startet / Then beendet sich der zweite, hinterlässt aber einen Auftrag `plugin_refresh.rerun` (Inhalt `spread` bei `run` ohne `--local-only`, sonst `local`) und schreibt das ins Protokoll
- **AC-2:** Given ein laufender Lauf und ein hinterlegter Auftrag / When die nächste Runde beginnt (oder der Lauf enden würde) / Then löscht er den Auftrag, installiert neu (`do_update`), verteilt bei `spread` erneut auf die anderen Rechner und hat für das neue Ziel wieder die volle Wiederholzeit
- **AC-3:** Given eine installierte neuere Version / When auf andere Rechner verteilt wird / Then wird `core/hooks/plugin_refresh.py` aus dem Installationsordner der höchsten installierten Version kopiert; fehlt er, die eigene Datei
- **AC-4:** Given ein Lauf / When er startet, installiert, verteilt, sendet oder an der Sperre scheitert / Then steht je Schritt eine Zeile mit Uhrzeit in `~/.claude/openspec/plugin_refresh.log`; die Datei bleibt klein (höchstens rund 64 KB, ältere Zeilen fallen weg)
- **AC-5:** Given eine eingerückte Entwurfs-Folgezeile (zwei oder mehr führende Leerzeichen), die auf `… ─` endet / When `_is_rule` sie prüft / Then ist sie keine Trennlinie; die echte Titel-Trennlinie (höchstens ein führendes Leerzeichen) bleibt erkannt
- **AC-6:** Given eine Eingabezeile unter der Titel-Trennlinie `<Titel>… ─` / When `herdr_kontext` die Eingabezeile liest / Then erkennt es sie wie `plugin_refresh` (leer bzw. getippter Text)

## Was darf sich nicht ändern

- Gesendet wird nur `/reload-plugins --force`, nie in die eigene Sitzung, nie bei Text
  in der Eingabezeile, je Sitzung und Version genau einmal.
- Ohne belegte Sperre verhält sich ein Lauf wie bisher; der Zustand
  `plugin_refresh.json` bekommt keine neuen Felder.
- Fehler bleiben stumm (Hook bricht nie ab); das Protokoll darf fehlen oder unschreibbar sein.

## Test Plan

- Fälle zu AC-1 bis AC-6 in `tests/test_plugin_refresh_746.py` bzw.
  `tests/test_herdr_kontext_1178.py`, zuerst rot, dann grün
- Beide Testdateien laufen vollständig grün
- Nach der Veröffentlichung: ohne Eingriff binnen 15 Minuten neue Version auf iMac,
  Server und wild-server installiert, ruhende Sitzungen nachgeladen (Protokoll und `done`)

## Definition of Done

- AC-1 bis AC-6 durch Tests belegt
- Notizdatei `changes/1358-nachladen-sperre.md` liegt im selben PR
- Version veröffentlicht, Ankunft auf den Rechnern im Issue belegt
