bump: patch

### Fixed — Neue Version kommt auch bei belegter Nachlade-Sperre an (#1358, #1372)

- Läuft beim Veröffentlichen noch ein älterer Nachlade-Lauf, beendet sich der neue nicht mehr still: er hinterlässt einen Auftrag (`~/.claude/openspec/plugin_refresh.rerun`), den der laufende Lauf in der nächsten Runde übernimmt (neu installieren, bei Bedarf neu auf die anderen Rechner verteilen, volle Wiederholzeit).
- Auf andere Rechner wird `plugin_refresh.py` aus der höchsten installierten Version kopiert statt aus dem Stand der ausliefernden Sitzung.
- Neues kurzes Protokoll `~/.claude/openspec/plugin_refresh.log` (Start, Installieren, Verteilen, Senden, Sperre; höchstens rund 64 KB).
- Titel-Trennlinie über der Eingabezeile zählt nur mit höchstens einem führenden Leerzeichen; eingerückte Entwurfszeilen gelten nicht mehr als Trennlinie (#1372). `herdr_kontext` erkennt die Titel-Trennlinie jetzt ebenso.
