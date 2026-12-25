# Mini-Spec: dirigent-abbau-5-1618 (Issue #1618)

Schritt 5/6 des Dirigent-Abbaus (Epic #1156, Zuschnitt #1161). Der Dirigent-Dienst ist seit 18.12. angehalten und
aus dem Code entfernt (#1617). Die Ticket-Spalte, die Leiste „Projekte“ und das Cockpit lesen aber noch Daten, die
nur er schrieb: `~/.openspec/dirigent/lagebild.json` (zuletzt 18.12. 15:20) und das Terminal-Label `openspec.dirigent`.

## Ist-Zustand ohne diese Daten (geprüft)

- **Ticket-Spalte:** unter den Karten steht der Abschnitt „LAGEBILD · Stand 15:20“ mit dem Stand vom 18.12.
  („Dienst steht, Stand vor N Min“, Epic-Zeilen von damals); fehlt die Datei, steht „Kein Lagebild vorhanden“.
  Außerdem klappt die Spalte bei einem gefundenen Epic die übrigen Karten hinter „N weitere Sitzungen“ ein.
- **Leiste „Projekte“:** gruppiert Sitzungen ab zwei Epics unter „Epic #N · x/y“ und „Ohne Epic“, ebenfalls aus dem
  alten Lagebild; ohne Datei entfällt die Gruppierung still.
- **Cockpit:** `beauftragt()` wertet neben dem Leitstand-Label (`openspec.rolle` + `openspec.stand`) das Label
  `openspec.dirigent` aus; das setzt seit dem Abbau niemand mehr. Der Pfad der Rechnerliste wird aus dem Pfad der
  Lagebild-Datei abgeleitet.

## Scope

- In: `core/herdr-app/openspec-tickets/lagebild.js` löschen; Ticket-Spalte (`main.js`, `modell.js`): Lagebild-Abschnitt,
  Lader, Epic-Einklappen (`teile`, `fokusKarte`, „N weitere Sitzungen“) entfernen; Leiste „Projekte“ (`modell.js`,
  `main.js`): keine Epic-Gruppierung, `gliedern` ohne Lagebild-Parameter, Pfad der Rechnerliste direkt
  `.openspec/dirigent/rechner.json`; Cockpit (`modell.js`, `main.js`): Label `openspec.dirigent` nicht mehr auswerten,
  Pfad der Rechnerliste direkt; Einrichte-Skripte (`herdr_app_leiste.py`, `herdr_app_projekte.py`, `herdr_app_cockpit.py`)
  kopieren kein `lagebild.js` mehr und tragen den Rechnerlisten-Pfad statt des Lagebild-Pfads ein; Tests auf die
  neuen Signaturen; `docs/bedienung.md`, `docs/architektur.md`; danach Ansichten auf diesem Rechner neu einrichten.
- Out: Rechnerliste (`rechner.json`), Auslastung, Leitstand-Mod, Leitstand-Labels (`openspec.rolle`, `.stand`,
  `.projekt`), Produkte-Ansicht der Ticket-Spalte, alte Werte in vorhandenen `installation.json` (werden weiter
  verstanden: ein Pfad auf `lagebild.json` wird zu `rechner.json` im selben Ordner), Datei `lagebild.json` selbst.

## Acceptance Criteria

- **AC-1:** `core/herdr-app/openspec-tickets/lagebild.js` existiert nicht; unter `core/herdr-app` und `scripts` kommt
  weder `lagebild.js` noch `LAGEBILD` noch der Lagebild-Pfad als Datei vor (der Ordnername `dirigent` bleibt).
- **AC-2:** Die Ticket-Spalte zeichnet keinen Abschnitt „LAGEBILD“, liest keine Datei vom Dirigenten und klappt keine
  Karten ein; Gruppen, Karten, Auswahl der Leiste (`nachAuswahl`) und Ansicht „Produkte“ verhalten sich unverändert.
- **AC-3:** `gliedern(sitzungen, rechnerJson, home, jetzt, repoVon)` der Leiste „Projekte“ liefert je Projekt
  Leitstand zuerst, dann Wartendes vor Laufendem, ohne Zeilen der Art `epic` oder `ohne-epic`.
- **AC-4:** `beauftragt()` des Cockpits zählt nur Leitstand-Sitzungen (Rolle + Stand); ein Terminal mit Label
  `openspec.dirigent` ergibt keinen Eintrag. Pfad der Rechnerliste: Standard `.openspec/dirigent/rechner.json`;
  ein gespeicherter Pfad auf `lagebild.json` führt weiter zu `rechner.json` im selben Ordner.
- **AC-5:** Die drei Einrichte-Skripte richten ihre Ansicht ohne `lagebild.js` ein; die installierten Mod-Ordner
  enthalten die Datei nicht; `herdr-app check` meldet für die drei Mods keinen Fehler.
- **AC-6:** `docs/bedienung.md` beschreibt keinen Lagebild-Abschnitt, keine Epic-Gruppierung der Leiste „Projekte“
  und kein Label `openspec.dirigent`; `docs/architektur.md` nennt `lagebild.js` nicht mehr.
- **AC-7:** Die gesamte Testsuite ist grün; die Ansicht ist im laufenden Fenster belegt (`herdr-app check`/`shot`,
  hell); die Version ist veröffentlicht (Notizdatei in `changes/`), die Ansichten sind auf diesem Rechner neu
  eingerichtet.

## Definition of Done

- Lagebild und Dirigent-Label aus Ticket-Spalte, Leiste und Cockpit entfernt; Leitstand-Funktionen unverändert.
- Anleitung angepasst, Ansichten neu eingerichtet, Bild im echten Fenster belegt.
- Suite grün, Version veröffentlicht, Issue geschlossen.

## Test Plan

- Neuer Test `tests/test_dirigent_abbau_1618.py` (zuerst rot): AC-1 bis AC-6 gegen Quelltext und die reinen Funktionen
  (`gliedern`, `beauftragt`) über Node, wie die bestehenden Herdr-App-Tests.
- Bestehende Tests, die `lagebild.js` kopieren oder `gliedern` mit Lagebild aufrufen, werden angepasst bzw. gelöscht
  (`test_herdr_app_lagebild_1118.py`, Epic-Fälle in `test_herdr_app_projekte_1207.py`).
- Lauf der gesamten Suite (`pytest -n 4`), dann Einrichten und `herdr-app check`/`shot`.
