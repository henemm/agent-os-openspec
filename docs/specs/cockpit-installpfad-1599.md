---
entity_id: cockpit-installpfad-1599
type: bugfix
created: 2026-12-25
updated: 2026-12-25
status: draft
version: "1.0"
workflow: cockpit-installpfad-1599
tags: [herdr-app, cockpit, installer]
---

# Cockpit-Installer schreibt keine Temp-Pfade in die echte Konfiguration (Issue #1599)

## Approval

- [ ] Approved

## Purpose

Lief `herdr_app_cockpit.py einrichten` aus einer temporären Kopie (Prüf- oder Release-Lauf) gegen die echte App-Konfiguration, stand in `installation.json` ein Pfad zur Messung `dirigent_auslastung.py` in einem später gelöschten Temp-Ordner. Das Cockpit zeigte dann keine Rechner-Auslastung. Neu verweigern die Installer der Herdr-App diesen Fall mit klarer Meldung; Tests und Prüfläufe setzen `HERDR_APP_HOME` und bleiben unberührt. Der Messpfad überlebt Plugin-Updates, und das Server-Symbol kommt aus der Messung statt aus festen Namen.

## Source

- **File:** siehe Scope

## Scope

- **Affected Files:** `scripts/herdr_app_leiste.py` (`quelle_pruefen`), `scripts/herdr_app_cockpit.py`, `scripts/herdr_app_projekte.py`, `core/hooks/plugin_refresh.py` (`sync_cockpit`), `core/hooks/dirigent_messung.py` + `dirigent_auslastung.py` (Rechnerart durchreichen), `core/herdr-app/openspec-cockpit/main.js` (`rechner`), Tests, Doku, Notizdatei
- **Estimated Changes:** ~45 LoC App-Code

## Acceptance Criteria

- **AC-1:** Ohne `HERDR_APP_HOME` und mit Skriptordner unter dem Temp-Verzeichnis (`tempfile.gettempdir()`, `/tmp`, `/var/folders`) beendet sich `einrichten` (Cockpit, Ticket-Spalte, Projekte) mit Fehler „Temp“ und ändert nichts in der Konfiguration.
- **AC-2:** Mit gesetztem `HERDR_APP_HOME` (Tests, isolierte Läufe) richtet `einrichten` weiter ein, auch aus einem Temp-Ordner; aus dem normalen Plugin- oder Repo-Ordner ohne `HERDR_APP_HOME` wie bisher.
- **AC-3:** Das Server-Symbol kommt aus der Messung, nicht aus festen Namen: `dirigent_messung.auswerten` liefert `system` (steht schon in der Ausgabe des Messskripts, das für den eigenen Rechner, per `ssh` und per `hc exec` läuft; jeder neue Rechner wird so ohne Codeänderung erfasst) (`linux`/`macos`), `dirigent_auslastung` reicht es je Rechner durch; `main.js` `rechner()` zeigt das Server-Symbol bei `linux`, sonst das Monitor-Symbol (auch ohne Messung). Neue Server brauchen keine Codeänderung.
- **AC-4:** Das Cockpit wird jetzt aus dem installierten Plugin neu eingerichtet (erledigt: `installation.json` zeigt auf `…/plugins/cache/…/4.118.0/…`); die Tabelle „Auslastung der Rechner“ ist im laufenden Fenster mit `herdr-app shot` belegt.
- **AC-5:** Nach Auslieferung ist das Cockpit erneut aus dem neuen Plugin eingerichtet und die Tabelle wieder per `herdr-app shot` im laufenden Fenster belegt.
- **AC-6:** Der Messpfad überlebt ein Plugin-Update: `plugin_refresh.sync_cockpit()` führt nach jeder Aktualisierung (neben `sync_leitstand`) `herdr_app_cockpit.py einrichten` aus der neuesten installierten Version aus, aber nur, wenn das Cockpit schon eingerichtet ist (`mods/openspec-cockpit/installation.json` unter `HERDR_APP_HOME` bzw. `~/.config/herdr-app` existiert); ohne Skript oder ohne eingerichtetes Cockpit passiert nichts und es wirft nie.


## Test Plan

| AC | Test |
|----|------|
| 1 | `tests/test_cockpit_installpfad_1599.py`: Kopie von `scripts/` + `core/` in `tmp_path`, `HOME=tmp_path/home`, kein `HERDR_APP_HOME` → Exit ≠ 0, Meldung „Temp“, keine Datei im Home |
| 2 | derselbe Test mit `HERDR_APP_HOME` → Exit 0 und `installation.json` geschrieben; Lauf aus dem Repo ohne `HERDR_APP_HOME` (Stub-`herdr-app`, `HOME` isoliert) → Exit 0 |
| 3 | Test auf `auswerten` (`system` linux/macos) und `auslastung` (Feld je Rechner); JS-Test (node) für `rechner()` Symbolwahl |
| 4, 5 | Beleg `herdr-app shot` im Issue (kein Automattest, Gerätelauf) |
| 6 | `tests/test_plugin_refresh_leitstand_1368.py`-Muster: Stub-Skript je `sync_cockpit`; Fälle: eingerichtet → Skript läuft mit `einrichten`; nicht eingerichtet → läuft nicht; kein Skript → False |

## Definition of Done

- Alle Tests des Test Plans grün, Gesamtlauf grün; Notizdatei `changes/1599-cockpit-installpfad.md` liegt bei.
- Doku (`docs/bedienung.md`) nennt die Installer-Sperre und das Nachziehen nach Plugin-Updates.
- Cockpit nach Veröffentlichung neu eingerichtet und Tabelle per `herdr-app shot` belegt.

## Known Limitations

Die Zeile „Es arbeiten:“ umbricht bei vier Rechnern und zeigt beide Zeilen vollständig (am laufenden Fenster belegt, keine feste Höhe); daran ändert dieser Fix nichts.
