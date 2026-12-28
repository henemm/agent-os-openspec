# Mini-Spec: Herdr-App: Bilder dieser Sitzung fenstergroß zeigen (#1693)

PO-Wunsch (27.12.2026, wörtlich): „Images als Popover in voller Applikationsgröße (nicht nur winzig klein in
der Spalte).“ Klärung (Issue-Kommentar 27.12.): Herdr zeichnet die Vorschaubilder selbst (Kitty-Grafik), ein
Mod bekommt keinen Klick aufs Bild; Claude Code fasst im Vollbild die `Read`-Zeilen zusammen („+9 images“),
die Pfade stehen dann nicht als Text auf dem Schirm.

Entscheidung Leitstand (macbook-pro/t1g7, 27.12., Weg A): Tastenkürzel und Eintrag „Bilder dieser Sitzung
groß zeigen“ in der Befehlssuche. Die Ansicht füllt das ganze Fenster, zeigt alle Bilder der gewählten
Sitzung, das neueste zuerst, mit Blättern und Zoom aus #1448; Esc oder Klick schließt. Verworfen: B (Knopf in
der Kopfzeile, Klick nicht selbst belegbar, #1683), C (Wunsch an den Herdr-Hersteller, Ausgang offen).
Zusätzlich: Stand aus #1448 auf beiden Macs einspielen (MacBook Pro hat noch #1311, iMac gar nichts).

Entscheidungen Tech Lead:
- **Kürzel `cmd-shift-i`** („I“ wie Images), Aktion `mod.open:openspec-bild`, Abschnitt `global` der
  `keys.json`; heute auf keinem der beiden Macs belegt. Ein zweiter Druck schließt die Ansicht (`mod.open`
  schaltet um). Befehlssuche: `"palette"` in `mod.json` mit `mod.open {name: "openspec-bild"}`.
- **Fenstergroß:** `mod.json` `"overlay": {"kind": "dialog", "width": 1, "height": 1}`; die Ctrl/Cmd-Klick-Wege
  aus #1311/#1448 öffnen ebenso mit `width: 1, height: 1` statt 0,9.
- **Welche Sitzung:** das Terminal mit Tastaturfokus beim Öffnen (`focused().terminal`, sonst das Terminal der
  fokussierten Pane aus `panes()`). Ohne Terminal: Meldung „Keine Sitzung gewählt“, Ansicht schließt.
- **Bildquelle:** der Claude-Verlauf der Sitzung, nicht der Bildschirm. Ein Python-Suchskript (als Text in
  `bild.js`, Lauf `python3 -I -c …` per `exec`, bei fernen Terminals mit `on: <Rechner>`) holt die Prozess-ID
  des Terminals (`hc get`), sucht unter ihren Nachfahren (`ps`) die Datei `~/.claude/sessions/<pid>.json`,
  daraus `sessionId`, liest `~/.claude/projects/*/<sessionId>.jsonl` und gibt die `file_path` aller
  `Read`-Aufrufe auf Bilddateien aus (Regel aus #1448), nur lesbare, je Pfad einmal, nach letztem Lesen,
  neuestes zuerst. Nach `/clear` gilt der neue Verlauf (so zeigt es auch der Bildschirm). Findet es nichts
  (keine Claude-Sitzung, älteres Programm), gilt als Rückfall die Pfadsuche im Terminaltext aus #1448
  (`bildpfade`, nur lokale Terminals). Nichts gefunden: Meldung „Keine Bilder in dieser Sitzung“, Ansicht schließt.
- **Ferne Sitzungen** (Adresse `<rechner>/<id>`): Bild per `hc exec --on <rechner> /bin/cat <pfad>` in den
  Zwischenspeicher (höchstens 10 MB, wie die Cockpit-Bilder aus #1394), Maße per `sips`; ein Bild, das nicht
  kommt, wird beim Blättern übersprungen.
- **Kürzel einrichten:** `scripts/herdr_app_bild.py einrichten` trägt das Kürzel in die vorhandene `keys.json`
  ein, wenn es frei ist; anders belegt bleibt die Datei unverändert, mit Hinweis. Ohne `keys.json` legt es
  keine an (eine neue Datei ersetzte alle Standardtasten), Hinweis auf die Befehlssuche. `entfernen` nimmt nur
  den eigenen Eintrag heraus. Folge: eine geänderte `keys.json` bekommt neue Standardtasten bei Updates nicht
  mehr von selbst (Herdr-Regel); auf beiden Macs ist sie schon persönlich.

Alternative (verworfen): Bildpfade nur aus dem Terminaltext wie #1448: im Vollbild von Claude Code stehen die
zusammengefassten Pfade nicht auf dem Schirm, das PO-Bild („+9 images“) zeigt genau diesen Fall. Kippen würde
das, wenn Herdr Mods Bildzellen meldet (Weg C).

## Acceptance Criteria
- **AC-1:** Given ein Wegwerf-HOME mit Prozessbaum Terminal → Shell → Programm, `~/.claude/sessions/<pid>.json`
  des Programms und einer Verlaufsdatei mit `Read`-Aufrufen auf Bilder, Nicht-Bilder, doppelte und gelöschte
  Dateien / When das Suchskript mit der Terminal-Kennung läuft (Attrappe `hc get` liefert die Shell-PID) /
  Then gibt es je lesbares Bild genau eine Zeile aus, neuestes (zuletzt gelesenes) zuerst, Exit 0.
- **AC-2:** Given kein Claude-Programm unter dem Terminal, eine fehlende Verlaufsdatei oder ein fehlschlagendes
  `hc get` / When das Suchskript läuft / Then gibt es nichts aus, Exit 0, ohne Ausnahme-Text.
- **AC-3:** Given `focused()`- und `panes()`-Attrappen (Terminal fokussiert, nur Pane fokussiert, Mod-Pane, nichts)
  und lokale wie ferne Adressen (`t5`, `imac/t5`) / When `zielTerminal` und `rechnerVon` rechnen / Then kommt
  das fokussierte Terminal (sonst das der fokussierten Pane, sonst null) und der Rechner (`imac` bzw. null).
- **AC-4:** Given `sammle` mit Attrappen (`exec`, `notify`) / When das Suchskript Bilder liefert / Then wird das
  erste Bild kopiert (lokal `cp`, fern `hc exec --on … /bin/cat`) und Pfad, Maße, Liste und Index 0
  zurückgegeben; liefert es nichts, gilt die Terminaltext-Suche aus #1448; ganz ohne Bild oder ohne Terminal
  kommt `null` mit der Meldung „Keine Bilder in dieser Sitzung“ bzw. „Keine Sitzung gewählt“.
- **AC-5:** Given ein fernes Bild über 10 MB oder ein fehlschlagender Abruf / When kopiert wird / Then kommt
  kein Bild in die Ansicht (beim ersten Bild das nächste der Liste, beim Blättern bleibt das alte stehen),
  und der Abruf bricht nach spätestens 25 Sekunden ab.
- **AC-6:** Given `mod.json` / When gelesen und `herdr-app check` läuft / Then gibt es den Eintrag „Bilder dieser
  Sitzung groß zeigen“ mit `mod.open {name: "openspec-bild"}` und Suchwörtern, `overlay` ist ein Dialog mit
  Breite und Höhe 1, die Link-Regeln aus #1311/#1448 sind unverändert, und `check` ist grün.
- **AC-7:** Given `main.js` und `bild.js` / When die Textprüfung läuft / Then öffnet die Ansicht ohne Startbild
  die Suche (`sammle`), zeigt bis dahin „Bilder werden gesucht …“, schließt ohne Ergebnis selbst, und alle
  `openOverlay`-Aufrufe der Klickwege nutzen `width: 1, height: 1`; Zoom, Verschieben, Blättern, Esc und
  Klick verhalten sich wie in #1448.
- **AC-8:** Given ein Wegwerf-`HERDR_APP_HOME` mit `keys.json` (Kürzel frei, Kürzel anders belegt, keine Datei)
  / When `herdr_app_bild.py einrichten` und danach `entfernen` laufen / Then steht `"cmd-shift-i":
  "mod.open:openspec-bild"` genau dann in `global`, wenn es frei war, sonst bleibt die Datei bytegleich mit
  Hinweis; ohne Datei entsteht keine; `entfernen` nimmt nur diesen Eintrag heraus, der Rest bleibt gleich.
- **AC-9 (nachgelagert):** Given der veröffentlichte Stand / When er auf dem MacBook Pro und dem iMac mit
  `herdr_app_bild.py einrichten` eingespielt ist / Then ist dort der Mod mit Zoom (#1448) und dieser Ansicht
  installiert, `herdr-app check` grün und das Kürzel in `keys.json`; auf dem MacBook Pro zeigt
  `herdr-app do mod.open {name: openspec-bild}` mit einer Sitzung mit Bildern das neueste Bild fenstergroß
  (Beleg `herdr-app shot`). Der echte Tastendruck ist belegt, wenn ein Tastendruck per System-Ereignis gelingt,
  sonst steht er im Issue als „Tastenbeleg ausstehend“ (#1683). iMac-Bild: bei gesperrtem Bildschirm später.

## Was darf sich nicht aendern
- Ctrl/Cmd-Klick-Wege aus #1311/#1448 (Regeln, Ladeskript, Token-Schutz, Blättern, Zoom), außer der Größe 1,0.
- `openspec-cockpit` und alle übrigen Tasten in `keys.json`; keine neue Abhängigkeit; kein zweites
  Herdr-Fenster (#1514); Zugangstoken nie in Datei, Argument oder Ausgabe.
- Der Verlauf wird nur gelesen, nie geändert; das Suchskript gibt nur Pfade aus, keine Inhalte.

## Scope
`core/herdr-app/openspec-bild/{mod.json,bild.js,main.js,link.js}` (link.js nur die Größe),
`scripts/herdr_app_bild.py` (Kürzel), Tests `tests/test_herdr_app_bilder_sitzung_1693.py`, `docs/bedienung.md`
(ein Absatz mit dem Kürzel ⇧⌘I wörtlich), Notiz `changes/1693-bilder-gross.md`. Rund 190 Zeilen App-Code in
5 Dateien (link.js nur eine Zeile).

## Definition of Done
AC-Tests erst rot, dann grün; bestehende Tests aus #1311/#1448 grün; `herdr-app check` grün; ausgeliefert,
auf MacBook Pro und iMac eingespielt, Kürzel wörtlich im Issue, Fensterbeleg auf dem MacBook Pro.

## Test Plan
pytest: Suchskript mit Wegwerf-HOME, echtem Kindprozess-Baum und `hc`-Attrappe im PATH; node für reine Logik
(`zielTerminal`, `rechnerVon`, `sammle` mit Attrappen, Größenprüfung fern); Textprüfung `main.js`/`link.js`/
`mod.json`; `herdr_app_bild.py einrichten/entfernen` gegen Wegwerf-`HERDR_APP_HOME`; `herdr-app check` auf
einer Kopie des Mods.
