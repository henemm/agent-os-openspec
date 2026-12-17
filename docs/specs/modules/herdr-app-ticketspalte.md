---
entity_id: herdr-app-ticketspalte
type: module
created: 2026-12-17
updated: 2026-12-17
status: draft
version: "1.0"
tags: [herdr-app, epic-1112, issue-1117]
workflow: feat-1117-herdr-app-seitenleiste
---

# Ticket-Spalte rechts in der Herdr-App

## Approval

- [ ] Approved

## Purpose

Der Nutzer sieht in einer 268 px breiten Spalte rechts in der Herdr-App je Claude-Sitzung eine Karte mit Ticket, Schritt und der Angabe, wer am Zug ist; Wartendes steht zuerst. Das ist Schritt 5 von Epic #1112 (#1117). PO-Entscheidung 2026-12-17: Entwurf B, eigene Spalte rechts, linke Seite unverändert (verworfen: Entwurf A, der „Agents“ ersetzt).

Hintergrund: `docs/context/feat-1117-herdr-app-seitenleiste.md`.

## Source

- **File:** `core/herdr-app/openspec-tickets/modell.js`, `core/herdr-app/openspec-tickets/main.js`, `scripts/herdr_app_leiste.py`
- **Identifier:** Mod `openspec-tickets` (reine Modellfunktionen, View) und Skript `herdr_app_leiste.py` mit `einrichten | entfernen | status`

## Dependencies

| Entity | Type | Purpose |
|--------|------|---------|
| herdr-app (CLI, `herdr-app check`, `herdr-app shot`) | extern | Prüfung des Layouts und Beleg in der echten App |
| agents()/terminals()/spaces() der App | API | Live-Daten je Sitzung (Status, parent, Labels, Namen) |
| run("pane.focus", {pane}) | API | Klick auf eine Karte fokussiert die Sitzung |
| theme() | API | Alle Farben stammen ausschließlich daraus |
| Labels openspec.ticket, openspec.turn, openspec.next, Phase n/8 | Konvention | Quelle für Ticket, Zug, Freigabe und Schritt |
| layouts/main.json, settings.json (HERDR_APP_HOME, sonst ~/.config/herdr-app) | Datei | Ausgangslayout und Nutzeroptionen, werden nur gelesen |
| docs/bedienung.md, docs/architektur.md, CHANGELOG.md | Doku | Bedienung, Architektur, Änderungsprotokoll |
| node | Werkzeug | Tests des Modells |

## Scope

- **Affected Files:**
  - neu `core/herdr-app/openspec-tickets/modell.js`: reine Funktionen ohne Import (Zuordnung, Texte, Sortierung, Dauer, Projektname)
  - neu `core/herdr-app/openspec-tickets/main.js`: View, zeichnet nur; Daten live aus agents()/terminals()/spaces()
  - neu `core/herdr-app/openspec-tickets/mod.json`: `{ "place": "none" }`
  - neu `scripts/herdr_app_leiste.py`: einrichten | entfernen | status
  - neu `tests/test_herdr_app_ticketspalte_1117.py`: Modell über node, Skript gegen Wegwerf-Ordner und Stub herdr-app
  - geändert `docs/bedienung.md`, `docs/architektur.md`, `CHANGELOG.md`, Versionsangaben
- **Estimated Changes:** 4 App-Dateien, geschätzt 230 Zeilen App-Code (Grenze 250)

## Implementation Details

### Modell (modell.js)

- Karte je Agent mit app „claude-code“ oder mit Label openspec.turn. Ein Helfer (parent ist selbst gelistet, kein Label openspec.turn) bekommt keine eigene Karte; sein Zustand zählt zur obersten gelisteten Elternsitzung: blocked schlägt working, working schlägt done/idle.
- Gruppe: App-Status blocked → „Du bist dran“; working → „Claude arbeitet“; sonst (done, idle) Label openspec.turn: du → „Du bist dran“, claude → „Claude arbeitet“, wartet → „Wartet, nicht auf dich“; fehlend oder unbekannt → „Ohne Ticket“. Reihenfolge genau so; leere Gruppen entfallen; Kopf mit Anzahl. Innerhalb der Gruppe: kleinstes `since` zuerst, ohne `since` ans Ende.
- Zeile 1: Symbol, „#Nummer“ (wenn openspec.ticket), Titel, Dauer („<1m“, „12m“, „3h“, „2d“; leer ohne since). Titel: Pane-Name, sonst benannter Tab, sonst Space-Name, sonst Terminal-Titel; ein führendes „#<Ticket>“ wird nur entfernt, wenn es dieselbe Nummer ist.
- Zeile 2: bei „Du bist dran“ vorangestellt „Rückfrage“ (App-Status blocked) oder „Freigabe“ (openspec.next = approved), sonst kein Zusatz; dann Schritt und Zähler, z. B. „Freigabe · Spezifikation 3/8“. Schritte: CONTEXT Kontext, ANALYSE Analyse, SPEC Spezifikation, APPROVED Freigegeben, TDD-RED Tests, IMPLEMENT Umsetzung, ADVERSARY Gegenprüfung, VALIDATE Abnahme, SHIP Auslieferung, DEPLOY Deploy; ein unbekannter Schritt erscheint unverändert. In „Ohne Ticket“ steht „fertig“. Rechts der Projektname: Ordnername, bei Pfaden mit /.claude/worktrees/ der Ordner davor, Benutzerordner „~“.
- Balken mit 8 Abschnitten nur bei gültiger Phase n/8: davor grau, aktueller farbig (rot in „Du bist dran“, sonst Arbeitsfarbe), danach blass.
- Symbol: roter Punkt (du), drehender Ring nur wenn die App wirklich working meldet, Uhr (wartet, oder Label claude bei ruhender Sitzung), leerer Ring (ohne Ticket). „Du bist dran“-Karten rot hinterlegt mit rotem Rand links; die fokussierte Karte hervorgehoben. Farben nur aus theme().

### View (main.js)

- Klick: run("pane.focus", {pane}). Der Mod ruft setAgentOrder nicht auf, schreibt keine Labels, tippt nie in Sitzungen. Kein Abfragen; nur ein 30-s-Takt für die Dauer, pausiert bei unsichtbarem Fenster. Seit #1118 liest der Mod im selben Takt auch die Lagebild-Datei und filtert die Karten nach dem Epic der fokussierten Sitzung (siehe `herdr-app-lagebild.md`).

### Skript (herdr_app_leiste.py), HERDR_APP_HOME, sonst ~/.config/herdr-app

- einrichten: liest layouts/main.json, hängt an die oberste Zeile rechts einen Block openspec-tickets (268 px, min 200, max 420, Mod openspec-tickets) an und schreibt layouts/openspec.json mit title „OpenSpec“; alles andere bleibt gleich. Die gespeicherten Optionen des Nutzers aus settings.json layouts.main werden als Standardwerte der Optionen übernommen; settings.json und main.json werden nie geschrieben. Kopiert den Mod nach mods/openspec-tickets samt installation.json (Version, Prüfsumme des geschriebenen Layouts, vorher gezeigtes Layout). Danach herdr-app check; schlägt er fehl, wird der vorherige Stand wiederhergestellt, Exit 1. Läuft die App, wird auf das Layout openspec umgeschaltet, sonst Hinweis.
- Gehört ein vorhandenes layouts/openspec.json oder mods/openspec-tickets nicht uns (keine installation.json), Abbruch ohne Änderung, Exit 1. Fehlt main.json, ist es kein gültiges JSON oder ist die oberste Ebene keine Zeile: Abbruch ohne Änderung, Exit 1.
- Erneutes einrichten aktualisiert den Mod; das Layout wird nur neu abgeleitet, wenn es seit dem letzten Einrichten unverändert ist (Prüfsumme), sonst bleibt es und das Skript sagt es.
- entfernen: schaltet auf das vorher gezeigte Layout (Rückfall main) zurück, löscht nur layouts/openspec.json und mods/openspec-tickets; ohne installation.json nichts. Zweimal entfernen ist harmlos.
- status: eingerichtet ja/nein, Version, gezeigtes Layout.
- Bedienung: Henning tippt keinen Befehl, er sagt Claude „Richte die Ticket-Spalte in der Herdr-App ein“ bzw. „Entferne die Ticket-Spalte in der Herdr-App“ (docs/bedienung.md).

### Verworfene Alternative

Layout per Befehl layout.clone der App ableiten; verworfen, weil dafür ein laufendes Fenster nötig ist und settings.json dabei dauerhaft einen Eintrag bekommt.

## Expected Behavior

- **Input:** Live-Daten der App (Agents, Terminals, Spaces mit Status, parent, Labels, since); beim Skript ein Unterbefehl und HERDR_APP_HOME.
- **Output:** Rechte Spalte mit gruppierten Karten, Wartendes zuerst; Skript legt Layout openspec und Mod an oder entfernt sie.
- **Side effects:** Nur Skript: schreibt layouts/openspec.json, mods/openspec-tickets (mit installation.json) und schaltet das Layout um. Der Mod selbst schreibt nichts und tippt nie in Sitzungen. main.json und settings.json werden nie geschrieben.

## Known Limitations

- Links steht Wartendes weiter unter „Done“, das Gespräch wird schmaler (vom PO angenommen).
- Label claude bei ruhender Sitzung steht unter „Claude arbeitet“, erkennbar an der Uhr statt des drehenden Rings.
- Layout-Kopie und Mod folgen Updates erst nach erneutem Einrichten.
- Von Hand geänderte Optionen des Layouts openspec bleiben nach dem Entfernen als Eintrag in settings.json.
- Sitzungen auf Rechnern mit altem herdr tragen keine Labels.

## Definition of Done

Fertig ist diese Änderung, wenn:

- [ ] Jede Acceptance Criterion unten ist durch einen automatischen Test belegt
- [ ] `herdr-app shot` zeigt in der echten App echte Sitzungen mit richtigem Stand, und ein Phasenwechsel erscheint ohne Neuladen; ein veröffentlichtes Bild zeigt nur erfundene Sitzungen
- [ ] Keine bestehende Funktion ist dabei kaputtgegangen (Regressionslauf grün)

## Acceptance Criteria

- **AC-1:** Given Agents mit app claude-code, Labels und Helfern / When das Modell die Karten bildet / Then gibt es je Sitzung eine Karte und die Rangfolge blocked vor working vor done/idle gilt
  - Test: tests/test_herdr_app_ticketspalte_1117.py::test_zuordnung_und_rangfolge
- **AC-2:** Given Karten in allen Zuständen / When sortiert wird / Then stehen die Gruppen in der Reihenfolge „Du bist dran“, „Claude arbeitet“, „Wartet, nicht auf dich“, „Ohne Ticket“, leere entfallen, und innerhalb der Gruppe kommt die längste Wartezeit zuerst
  - Test: tests/test_herdr_app_ticketspalte_1117.py::test_gruppen_reihenfolge_und_wartezeit
- **AC-3:** Given Sitzungen mit Freigabe, Rückfrage, jedem Schritt und ohne Ticket / When die Texte gebildet werden / Then erscheinen „Freigabe“, „Rückfrage“, die zehn Schrittnamen mit Zähler und „fertig“ wörtlich
  - Test: tests/test_herdr_app_ticketspalte_1117.py::test_texte_freigabe_rueckfrage_schritte_fertig
- **AC-4:** Given ein Helfer mit gelistetem Elternteil / When Karten gebildet werden / Then hat der Helfer keine eigene Karte und sein Zustand zählt zur obersten Elternsitzung
  - Test: tests/test_herdr_app_ticketspalte_1117.py::test_helfer_zaehlt_zur_elternsitzung
- **AC-5:** Given Pane-, Tab-, Space-Namen, Pfade und since-Werte / When Titel, Projekt und Dauer gebildet werden / Then gilt die Titelreihenfolge, „#<Ticket>“ wird nur bei gleicher Nummer entfernt, der Projektname folgt den Pfadregeln und die Dauer ist „<1m“, „12m“, „3h“ oder „2d“
  - Test: tests/test_herdr_app_ticketspalte_1117.py::test_titel_projekt_dauer
- **AC-6:** Given ein Wegwerf-Ordner mit main.json und settings.json / When einrichten läuft / Then entsteht layouts/openspec.json mit Block openspec-tickets, main.json und settings.json sind bytegleich und die Nutzeroptionen sind als Standardwerte übernommen
  - Test: tests/test_herdr_app_ticketspalte_1117.py::test_einrichten_leitet_ab_und_laesst_original_unberuehrt
- **AC-7:** Given fremdes layouts/openspec.json oder mods/openspec-tickets ohne installation.json, fehlendes oder ungültiges main.json, oberste Ebene keine Zeile / When einrichten läuft / Then Abbruch ohne Änderung mit Exit 1
  - Test: tests/test_herdr_app_ticketspalte_1117.py::test_fremdes_und_ungueltiges_main_json
- **AC-8:** Given ein Stub herdr-app, dessen check fehlschlägt / When einrichten läuft / Then ist der vorherige Stand wiederhergestellt und der Exit-Code ist 1
  - Test: tests/test_herdr_app_ticketspalte_1117.py::test_fehlgeschlagener_check_stellt_wieder_her
- **AC-9:** Given ein von Hand geändertes Layout openspec / When erneut eingerichtet wird / Then wird der Mod aktualisiert, das Layout bleibt und das Skript sagt es
  - Test: tests/test_herdr_app_ticketspalte_1117.py::test_erneutes_einrichten_schont_geaendertes_layout
- **AC-10:** Given ein eingerichteter Zustand / When entfernen (auch zweimal) läuft / Then ist der Ausgangszustand wiederhergestellt, nur layouts/openspec.json und mods/openspec-tickets sind gelöscht
  - Test: tests/test_herdr_app_ticketspalte_1117.py::test_entfernen_stellt_ausgangszustand_her
- **AC-11:** Given der Quelltext des Mods / When er geprüft wird / Then enthält er weder setAgentOrder noch hc noch exec, und `herdr-app check` ist grün (Test übersprungen ohne herdr-app)
  - Test: tests/test_herdr_app_ticketspalte_1117.py::test_mod_ohne_verbotene_aufrufe_und_check_gruen

## Test Plan

Automatische Tests (jeweils an eine AC oben gebunden):
- `pytest tests/test_herdr_app_ticketspalte_1117.py` (Modell über node, Skript gegen Wegwerf-Ordner und Stub herdr-app)

Beleg in der echten App: `herdr-app shot` zeigt echte Sitzungen mit richtigem Stand, ein Phasenwechsel erscheint ohne Neuladen; ein veröffentlichtes Bild enthält nur erfundene Sitzungen.

## Architektur-Entscheidung (ADR)

- **ADR-Nr.:** keine
- **Rationale:** Die Änderung ist ein additiver Mod mit einem Einrichtungsskript, ohne Eingriff in bestehende Architektur; die Layoutwahl (Entwurf B) ist eine PO-Entscheidung dieses Tickets.

## Changelog

- 2026-12-17: Initial spec created
- 2026-12-17: View um Lagebild und Kartenfilter erweitert (#1118, `herdr-app-lagebild.md`)
