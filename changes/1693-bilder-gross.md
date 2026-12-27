bump: minor

### Added — Herdr-App: Bilder dieser Sitzung fenstergroß zeigen (#1693)

- Neues Kürzel ⇧⌘I (`cmd-shift-i`) und Eintrag „Bilder dieser Sitzung groß zeigen“ in der Befehlssuche: Die Ansicht füllt das ganze Fenster und zeigt alle Bilder, die Claude in der gewählten Sitzung gelesen hat, das neueste zuerst, mit Blättern und Zoom aus #1448. Die Bilder kommen aus dem Claude-Verlauf, so erscheinen sie auch, wenn Claude Code die Zeilen zu „+9 images“ zusammenfasst; ferne Sitzungen holen ihre Bilder über `hc exec`.
- Die Ctrl-/Cmd-Klick-Wege aus #1311/#1448 öffnen Bilder jetzt ebenfalls fenstergroß.
- `scripts/herdr_app_bild.py einrichten` trägt das Kürzel in eine vorhandene `keys.json` ein, wenn es dort frei ist; eine anders belegte oder fehlende Datei bleibt unverändert (Hinweis auf die Befehlssuche). `entfernen` nimmt nur diesen Eintrag heraus.
