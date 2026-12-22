# Mini-Spec: Herdr-App: Bilder groß öffnen, zoomen, verschieben, blättern (#1448)

PO-Wunsch (22.12.2026): Bilder aus der Sitzungsausgabe groß ansehen und zoomen. Der Entwurf „Entwurf A“
(Issue-Kommentar, hell) ist die Vorlage: große Ansicht mit Zoomleiste, Pfeilen und Zähler „2 / 7“.

Klärung (Issue-Kommentar 22.12.): Herdr zeichnet die Vorschaubilder selbst (Kitty-Grafik); ein Mod bekommt
keinen Klick auf das Bild, nur Ctrl/Cmd-Klicks auf erkannte Links. Darum öffnet in diesem Ticket der
Ctrl/Cmd-Klick auf einen **Bild-Dateipfad** (png/jpg/jpeg/gif/webp, z. B. in der `Read(…)`-Zeile) die große
Ansicht. Klick direkt aufs Vorschaubild braucht den Herdr-Kern und wird ein eigenes Ticket (Funktionswunsch).

Entscheidung Tech Lead: der Mod `openspec-bild` (#1311) wird erweitert, kein neuer Mod. Reine Logik (Zoom,
Verschieben, Blättern, Pfadsuche) in `bild.js` (testbar unter node), Bedienung in `main.js`
(`on_pinch`, `on_scroll_wheel`, `on_key_down`, Ziehen per `on_mouse_down`/`on_window_mouse_move`),
Dateipfad-Regel in `mod.json` (`kind: file`) und `link.js`. Lokale Dateien werden in den Zwischenspeicher
kopiert (Maße per `sips`, wie bei GitHub-Bildern); bei fernen Terminals (`link.path` null) gibt `link.js`
`"pass"` zurück. Blättern: Bildpfade aus `terminalRows(source.terminal, …)` (bis 128 Zeilen), relativ zu
`source.cwd`, nur lesbare Dateien. Alternative (verworfen): Klick aufs Vorschaubild über den Herdr-Kern, geht
nicht im Mod.

## Acceptance Criteria
- **AC-1:** Given Pfade wie `docs/a/entwurf.png`, `/x/y.JPG`, `bild.webp` und Nicht-Bilder (`a.md`, `b.pngx`) /
  When `istBildPfad` und die Datei-Regel in `mod.json` prüfen / Then treffen nur Bilddateien (ohne
  Groß-/Kleinschreibung), und JS-Regel und `mod.json`-Regel sind buchstabengleich.
- **AC-2:** Given Zoomstand, Schritt und Bildmaße / When `zoomen` rechnet / Then bleibt der Stand zwischen
  „passend“ (1,0) und 8,0, `0` setzt auf passend zurück; ungültige Werte ergeben einen sicheren Stand.
- **AC-3:** Given Zoomstand, Verschiebung, Bild- und Flächenmaße / When `verschieben` rechnet / Then bleibt das
  Bild im Sichtfeld (nie leere Fläche an einer Seite, wenn das Bild größer ist; bei passend zentriert, Versatz 0).
- **AC-4:** Given eine Bildliste und ein Index / When `blaettern` rechnet / Then wandert der Index mit ←/→
  und bleibt an den Enden stehen (kein Umlauf); leere oder einelementige Liste bleibt bei 0.
- **AC-5:** Given Terminalzeilen mit Pfaden, Duplikaten und Nicht-Bildern / When `bildpfade` sucht / Then
  kommt jede lesbare Bilddatei einmal, in Reihenfolge des ersten Auftretens, mit relativen Pfaden zu `cwd`
  aufgelöst; der geklickte Pfad ist immer enthalten (an seiner Stelle, sonst hinten).
- **AC-6:** Given `link.js` mit Attrappen / When ein Datei-Link auf ein Bild kommt / Then wird die Datei
  kopiert, die Ansicht mit Pfad, Maßen und Liste geöffnet und `"handled"` gegeben; bei `path` null, Nicht-Bild
  oder Fehler `"pass"` (bei Fehler mit Meldung wie #1311). GitHub-URL-Links verhalten sich wie bisher.
- **AC-7:** Given `main.js` / When `herdr-app check` und die Textprüfung laufen / Then bindet die Ansicht
  Pinch, Scrollen (mit Strg/Cmd = Zoom), `+`/`−`/`0`, Ziehen, ←/→ und Esc; Klick ohne Ziehen schließt nicht
  mehr beim Zoom > passend, bei passend schließt ein Klick wie bisher. Die Leiste zeigt Zoomstand und Zähler.
- **AC-8:** Given Bilder aus #1311/#1343 (GitHub-Links) / When geöffnet / Then gelten Zoom und Verschieben
  ebenfalls (Liste mit nur diesem Bild).

## Was darf sich nicht aendern
- Verhalten der GitHub-Bild-Links aus #1311 (Regeln, Ladeskript, Token-Schutz), `openspec-cockpit` (#1282).
- Keine neue Abhängigkeit; Zugangstoken nie in Datei, Argument oder Ausgabe.
- Handabnahme am Fenster läuft auf dem iMac über den Leitstand (Bildschirm gesperrt: Beleg später).

## Scope
`core/herdr-app/openspec-bild/{mod.json,bild.js,link.js,main.js}`, `tests/test_herdr_app_bild_zoom_1448.py`,
`docs/bedienung.md` (ein Absatz), Notiz `changes/1448-bild-zoom.md`. Rund 150 Zeilen App-Code.

## Definition of Done
AC-Tests erst rot, dann grün; bestehende #1311-Tests grün; `herdr-app check` auf dem Mod grün; ausgeliefert
und auf dem iMac eingerichtet (Leitstand), Fensterbeleg dort nachgereicht.

## Test Plan
pytest mit node (reine Logik: Zoom, Verschieben, Blättern, Pfadsuche), Textprüfung von `main.js`/`link.js`,
Regelgleichheit JS gegen `mod.json`, `link.js` mit Attrappen (`exec`, `openOverlay`, `notify`).
