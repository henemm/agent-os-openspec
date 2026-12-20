# Mini-Spec: Herdr-App: Bild-Links aus GitHub-Issues in voller Größe öffnen (#1311)

PO-Wunsch (bestätigt 2026-12-20): Ein Ctrl/Cmd-Klick auf einen Bild-Link aus einem GitHub-Issue öffnet das
Bild in der Herdr-App in voller Größe (auch aus privaten Repos). Esc oder Klick schließt es. Andere Links
bleiben beim Browser; scheitert das Laden, öffnet der Browser wie bisher, dazu eine kurze Meldung.

Entscheidung Tech Lead: eigener Mod `openspec-bild` (`mod.json` mit Link-Regeln, `link.js` mit `handleLink`,
`main.js` als Ansicht im Dialog, `bild.js` mit der reinen Logik). Laden per Shell: `gh auth token` wird nur
über eine Pipe als Kopfzeile an `curl` gegeben (nie Datei, nie Argument, nie Ausgabe); das Bild landet im
Zwischenspeicher `openspec-bilder/`, die Maße kommen von `sips`. Einrichten über `scripts/herdr_app_bild.py`
(wie die anderen Mods: erst `herdr-app check`, dann kopieren; trägt den Mod in `link_handlers` des
gezeigten persönlichen Layouts ein). Die Cockpit-Dateien (#1282) bleiben unberührt.
Alternative (verworfen): `gh api` statt `curl`: `user-attachments`-Adressen sind keine API-Pfade.

## Acceptance Criteria
- **AC-1:** Given Links der Form `https://github.com/user-attachments/assets/<id>`,
  `https://private-user-images.githubusercontent.com/…` und `https://github.com/<owner>/<repo>/assets/…` /
  When die Link-Regeln in `mod.json` und `istBild` geprüft werden / Then treffen alle drei; andere Adressen
  (Issue-Seite, andere Hosts, `githubusercontent.com` ohne `private-user-images`, ähnlich klingende Hosts)
  treffen nicht.
- **AC-2:** Given ein Bild-Link / When das Ladekommando läuft (mit Attrappen für `gh`, `curl`, `sips`) /
  Then liegt das Bild im Zwischenspeicher unter einem festen, aus der Adresse abgeleiteten Dateinamen, die
  Maße werden ausgegeben, und das Zugangstoken taucht weder in der Ausgabe noch in einer Datei noch in den
  Argumenten auf; ein zweiter Aufruf lädt nicht erneut.
- **AC-3:** Given `curl` oder `gh` scheitert / When das Ladekommando läuft / Then endet es mit Fehlercode und
  hinterlässt keine halbe Datei im Zwischenspeicher (Browser-Rückfall im Mod).
- **AC-4:** Given Bildmaße und Fensterfläche / When `passt` rechnet / Then wird das Bild nie größer als seine
  Pixelmaße und nie größer als die Fläche, das Seitenverhältnis bleibt; ohne Fläche oder Maße ein sicherer Wert.
- **AC-5:** Given `link.js` / When `herdr-app check` und die Textprüfung laufen / Then exportiert es
  `handleLink`; bei Nicht-Treffer, Lade- oder Maßfehler gibt es `"pass"` (Browser) samt Meldung, sonst
  öffnet es den Dialog `openspec-bild` und gibt `"handled"`; `main.js` schließt mit Esc und Klick.
- **AC-6:** Given das Einrichtskript gegen einen Wegwerf-Ordner / When `einrichten` und `entfernen` laufen /
  Then wird der Mod kopiert und in `link_handlers` eines vorhandenen persönlichen Layouts ergänzt (einmalig),
  `entfernen` nimmt beides zurück; ein fremder gleichnamiger Ordner wird nicht überschrieben.

## Was darf sich nicht aendern
- `core/herdr-app/openspec-cockpit` (gehört #1282), bestehende Mods, Tests und Layouts.
- Kein Zugangstoken in Dateien, Logs, Nachrichten; keine neue Abhängigkeit.
- Handabnahme (Fenster, Foto) läuft auf dem iMac mit erfundenen Daten über den Leitstand, nicht hier.

## Scope
Neu: `core/herdr-app/openspec-bild/{mod.json,bild.js,link.js,main.js}`, `scripts/herdr_app_bild.py`,
`tests/test_herdr_app_bild_1311.py`, `docs/bedienung.md` (ein Absatz), CHANGELOG, Version. Rund 150 Zeilen App-Code.

## Definition of Done
Alle AC-Tests grün (erst rot), `herdr-app check` auf dem Mod grün, Ausliefern mit Version, Einrichten auf dem
iMac über den Leitstand; Fensternachweis dort mit erfundenen Daten.

## Test Plan
pytest mit node (reine Logik), Shell-Attrappen für `gh`/`curl`/`sips` (Ladekommando, Token-Abwesenheit),
Regex-Prüfung der Link-Regeln, Einrichtskript gegen Wegwerf-Ordner mit Attrappe `herdr-app`.
