---
entity_id: herdr-app-lagebild
type: module
created: 2026-12-17
updated: 2026-12-17
status: draft
version: "1.0"
tags: [herdr-app, epic-1112, issue-1118]
workflow: feat-1118-herdr-app-lagebild
---

# Lagebild des Dirigenten in der Ticket-Spalte der Herdr-App

## Approval

- [ ] Approved

## Purpose

Der Nutzer sieht in der Ticket-Spalte der Herdr-App unter den Karten einen Abschnitt „Lagebild“ mit dem Stand des Epics der fokussierten Sitzung, gezeichnet aus der Datei des Dirigent-Dienstes, ohne eigene Erhebung. Das ist Schritt 6 von Epic #1112 (#1118).

PO-Entscheidungen 2026-12-17:
- Entwurf A: Abschnitt unter den Karten in der vorhandenen Spalte (verworfen: Entwurf B, eigene Spalte).
- PO-Vorgabe wörtlich: „Es geht immer um einen Epic, nicht um alle Sessions“. Das Lagebild zeigt genau ein Epic, das der fokussierten Sitzung.
- Karten-Variante 1: Auch die Karten zeigen nur Sitzungen dieses Epics, die übrigen stehen in einer aufklappbaren Zeile „N weitere Sitzungen“ (verworfen: Karten aller Sitzungen).

**Abweichung von der Vorschau:** Der Name des Epics („Belege teilen“) steht nicht in der Datei; der Dienst bleibt unverändert. Der Abschnitt zeigt deshalb „Epic #200 kassenbuch“ (Nummer und Repo-Name).

Hintergrund: `docs/context/feat-1118-herdr-app-lagebild.md`, Abschnitt „Festlegungen für die Spec“.

## Source

- **File:** `core/herdr-app/openspec-tickets/lagebild.js`, `core/herdr-app/openspec-tickets/main.js`, `core/herdr-app/openspec-tickets/modell.js`, `scripts/herdr_app_leiste.py`
- **Identifier:** reine Funktionen für Zuordnung, Meldungen und Zeilen in `lagebild.js`; View-Erweiterung in `main.js`; Option `--dirigent` bei `herdr_app_leiste.py einrichten`

## Dependencies

| Entity | Type | Purpose |
|--------|------|---------|
| herdr-app-ticketspalte (#1117) | Spec/Modul | vorhandene Spalte, Karten, `kartenSitzung`, `projekt()` |
| readTextFile(pfad, {on}) der App | API | liest die Lagebild-Datei, auch auf einem anderen Rechner |
| appHome() der App | API | Ort der Einstellung im Mod-Ordner |
| focused(), agents(), terminals(), spaces() der App | API | fokussierte Sitzung, Karten, Namen |
| theme() | API | alle Farben ausschließlich daraus |
| `~/.openspec/dirigent/lagebild.json` (#1095) | Datei | Quelle, vom Dirigent-Dienst alle 2 Minuten geschrieben |
| core/hooks/dirigent_lagebild.py (`hinweis`), core/hooks/dirigent.py (`lage`) | Vorlage | Schwellen und Wortlaut, nur gelesen, unverändert |
| mods/openspec-tickets/installation.json | Datei | Schlüssel `dirigent` mit `{rechner, pfad}` |
| herdr-app (CLI, `herdr-app check`, `herdr-app shot`) | extern | Prüfung und Beleg in der echten App |
| docs/bedienung.md, docs/dirigent.md, docs/architektur.md, CHANGELOG.md | Doku | Bedienung, Architektur, Änderungsprotokoll |
| node | Werkzeug | Tests der reinen Funktionen |

## Scope

- **Affected Files:**
  - neu `core/herdr-app/openspec-tickets/lagebild.js`: reine Funktionen, kein Import
  - neu `tests/test_herdr_app_lagebild_1118.py`: Funktionen über node, Skript gegen Wegwerf-Ordner
  - geändert `core/herdr-app/openspec-tickets/main.js`: Laden, Abschnitt, Zeile „weitere Sitzungen“
  - geändert `core/herdr-app/openspec-tickets/modell.js`: Kartenfilter nach Epic
  - geändert `scripts/herdr_app_leiste.py`: `DATEIEN` um lagebild.js, Option `--dirigent`
  - geändert `tests/test_herdr_app_ticketspalte_1117.py`: Verbote auch für lagebild.js
  - geändert `docs/bedienung.md`, `docs/dirigent.md`, `docs/architektur.md`, `CHANGELOG.md`, Versionsangaben
- **Estimated Changes:** geschätzt 200 Zeilen App-Code (Grenze 250). Dienst und Server bleiben unverändert.

## Implementation Details

### Quelle und Einstellung

- Datei `.openspec/dirigent/lagebild.json` im Benutzerordner des eingestellten Rechners, gelesen mit `readTextFile(pfad, {on})`.
- Einstellung als Schlüssel `dirigent` in der vorhandenen `mods/openspec-tickets/installation.json`: `{rechner, pfad}`. Der Mod liest sie über `appHome()`. Kein Maschinenname im Repo.
- Gesetzt über `herdr_app_leiste.py einrichten --dirigent <Maschinenname>`; ohne Option bleibt ein früherer Wert, sonst gilt der eigene Rechner.
- Zu prüfen am laufenden Mod (`herdr-app check` wartet asynchrone Aufgaben nicht ab): ob ein relativer Pfad am fernen Rechner im Benutzerordner landet. Falls nicht, schreibt das Skript den absoluten Pfad in `pfad`.

### Laden

- Beim Start und im vorhandenen 30-s-Takt bei sichtbarem Fenster; nie zwei Lesungen zugleich; nicht bei `checking()`.
- Nach 60 s ohne Antwort gilt der Rechner als nicht erreichbar, eine neue Lesung darf beginnen, verspätete Antworten der alten werden verworfen.

### Meldungen

Reihenfolge wie `dirigent_lagebild.hinweis`:
- null: „Kein Lagebild vorhanden“.
- kein JSON-Objekt, `zeitpunkt` keine Zahl oder `vorhaben` keine Liste: „Lagebild nicht lesbar“.
- Ablehnung oder Zeitablauf: „Rechner des Dirigenten nicht erreichbar“.
- Alter ab 15 Min „Dienst steht, Stand vor N Min“, ab 6 Min „VERALTET, Stand vor N Min“ (N abgerundet, Uhr des Lesers, `zeitpunkt` in Sekunden). Veraltete Zeilen blass.
- Nicht erreichbar mit früher gelesenem Stand: Meldung, darunter der letzte Stand mit seiner Uhrzeit; ab 6 Min zusätzlich die Altersmeldung. Fehlt die Datei oder ist sie unlesbar, wird kein früherer Stand gezeigt.

### Welches Epic

- Bezug ist die Karte der fokussierten Sitzung (Helfer zählen zur obersten Elternsitzung, `kartenSitzung`). Liegt der Fokus nicht auf einer Claude-Sitzung, gilt die zuletzt fokussierte weiter, solange es ihre Karte gibt.
- Nummer = Label `openspec.ticket`, sonst „#N“ am Anfang des Sitzungsnamens; Repo = Projektname der Karte.
- Treffer: Vorhaben mit `art` epic, dessen `schluessel` `epic:<repo>#<n>` ist oder das eine Zeile mit diesem `repo` und `n` hat. Mehrere Treffer: das Epic selbst, dann eines mit offener Zeile, dann das erste.
- Kein Treffer: „Kein Epic für #58“, ohne Nummer „Kein Epic für diese Sitzung“; nie ein anderes Epic zeigen.

### Karten

- Mit Epic: nur Karten, die nach derselben Regel zu diesem Epic gehören, in den bisherigen Gruppen.
- Darunter eine Zeile „4 weitere Sitzungen“ (Einzahl „1 weitere Sitzung“), bei Bedarf rot „1 wartet auf dich“ (Mehrzahl „2 warten auf dich“, gezählt werden die Karten unter „Du bist dran“). Klick klappt die übrigen Karten in ihren Gruppen auf und wieder zu. Ohne weitere Sitzungen keine Zeile.
- Ohne Epic (auch bei fehlendem Lagebild): alle Karten wie heute.

### Abschnitt Lagebild

- Unter den Karten, getrennt durch eine Linie, im selben Scrollbereich. Kopf „LAGEBILD · Stand 14:32“.
- Dann „Epic #200“ + Repo-Name und rechts „3 fertig“ (nur Zustand `fertig`, 0 entfällt). Bei `ausfall` zusätzlich „Ausfall, Stand 14:02“ (Wortlaut wie `dirigent.py lage`).
- Zeilen: Symbol, „#N“ + Titel, rechts die Kennung aus der Datei (z. B. A61); darunter der Text.
- Reihenfolge: wartet_auf_po, haengt_fest, steht, arbeitet, ausgeliefert, als_naechstes, wartet, unbekannte; innerhalb wie in der Datei.
- Text:
  - wartet_auf_po: „wartet auf dich · Phase · Dauer“
  - haengt_fest: „hängt fest · wartet auf #x“ (`fremde_vorgaenger`, sonst `wartet_auf`)
  - steht: „steht · Phase · Modell · Rechner · Dauer“, ohne Phase mit `grund`
  - arbeitet: „Phase · Modell · Rechner · Dauer“, ohne Phase beginnt der Text mit „arbeitet“
  - ausgeliefert: „ausgeliefert“
  - als_naechstes: „als Nächstes“
  - wartet: „wartet auf #221, #223“ (anderes Repo: „repo#n“), ohne Vorgänger „wartet“ + `grund`
  - unbekannter Zustand unverändert; fehlende Teile entfallen
- Phasennamen aus `SCHRITTE`: phase1_context Kontext, phase2_analyse Analyse, phase3_spec Spezifikation, phase4_approved Freigegeben, phase5_tdd_red Tests, phase6_implement Umsetzung, phase6b_adversary Gegenprüfung, phase7_validate Abnahme, phase8_complete Auslieferung; unbekannte entfallen.
- Symbole: rot (wartet_auf_po, haengt_fest, steht), Ring drehend (arbeitet), leerer Ring (ausgeliefert, als_naechstes), Uhr (wartet). Farben nur aus theme(). Kein Klick auf Lagebild-Zeilen.

### Robustheit

Einzelne kaputte Vorhaben oder Zeilen (kein Objekt) werden übersprungen, die Spalte fällt nie aus.

### Verworfene Alternative

Die vom Dienst verteilte Kopie auf dem eigenen Rechner lesen; verworfen, weil sie derzeit laufend durch Testdaten überschrieben wird (#1134). Stattdessen wird die Datei vom eingestellten Rechner gelesen.

## Expected Behavior

- **Input:** Datei lagebild.json des Dirigenten (lokal oder ferner Rechner), Karten und Fokus der App, Einstellung `dirigent` in installation.json; beim Skript die Option `--dirigent`.
- **Output:** Spalte mit Karten des Epics der fokussierten Sitzung, Zeile „N weitere Sitzungen“ und Abschnitt „LAGEBILD“; Feld und Datei nennen für dieselbe Datei dieselben Aufgaben, Zustände und Uhrzeit.
- **Side effects:** Nur das Skript schreibt installation.json. Der Mod liest nur, er ruft weder exec noch hc noch fetch noch writeTextFile noch setAgentOrder auf und tippt nie in Sitzungen.

## Known Limitations

- Nur Epics, keine Ketten (PO: „immer ein Epic“).
- Nur beim Dirigenten angemeldete Epics erscheinen.
- Der Ordnername des Projekts muss dem Repo-Namen gleichen.
- Der Epic-Name steht nicht in der Datei (siehe Abweichung oben).
- Dienst und Server bleiben unverändert.

## Definition of Done

Fertig ist diese Änderung, wenn:

- [ ] Jede Acceptance Criterion unten ist durch einen automatischen Test belegt
- [ ] Laufzeitbeleg in der echten App gegen die echte Serverdatei: Serverdatei und `herdr-app shot` zum selben Zeitpunkt zeigen dieselbe Stand-Uhrzeit, dieselben Zeilen und Zustände; das Bild wird nicht veröffentlicht, öffentliche Bilder nur mit erfundenen Daten
- [ ] Die Prüfung am laufenden Mod, ob ein relativer Pfad am fernen Rechner im Benutzerordner landet, ist erfolgt und das Ergebnis (relativ oder absoluter Pfad im Skript) umgesetzt
- [ ] Keine bestehende Funktion ist dabei kaputtgegangen (Regressionslauf grün)

## Acceptance Criteria

- **AC-1:** Given Lagebild-Vorhaben mit `art` epic, `schluessel` `epic:<repo>#<n>` oder Zeilen mit `repo` und `n`, auch mehrere Treffer, und eine Sitzung mit Label `openspec.ticket` oder „#N“ im Namen / When das Epic bestimmt wird / Then gilt bei mehreren Treffern das Epic selbst, dann eines mit offener Zeile, dann das erste
  - Test: tests/test_herdr_app_lagebild_1118.py::test_epic_zuordnung_mehrfachtreffer_und_epic_selbst
- **AC-2:** Given eine Sitzung ohne Treffer, einmal mit Nummer 58 und einmal ohne Nummer / When der Abschnitt gebildet wird / Then steht „Kein Epic für #58“ bzw. „Kein Epic für diese Sitzung“, kein anderes Epic wird gezeigt und alle Karten stehen wie bisher da
  - Test: tests/test_herdr_app_lagebild_1118.py::test_kein_epic_texte_und_alle_karten
- **AC-3:** Given ein Epic und Karten von 5 Sitzungen, 1 davon im Epic / When die Karten gefiltert werden / Then stehen nur die Karten des Epics in den bisherigen Gruppen, darunter „4 weitere Sitzungen“ (bei 1 „1 weitere Sitzung“), bei wartenden „1 wartet auf dich“ bzw. „2 warten auf dich“, keine Zeile ohne weitere Sitzungen, und ein Klick klappt die übrigen auf und wieder zu
  - Test: tests/test_herdr_app_lagebild_1118.py::test_kartenfilter_weitere_sitzungen_auf_und_zuklappen
- **AC-4:** Given Zeilen in den Zuständen wartet_auf_po, haengt_fest, steht, arbeitet, ausgeliefert, als_naechstes, wartet und einem unbekannten, mit und ohne Phase, Vorgänger und `grund` / When die Texte gebildet werden / Then entsprechen sie wörtlich den Festlegungen, Phasennamen stammen aus `SCHRITTE`, unbekannte Phasen entfallen und fehlende Teile entfallen
  - Test: tests/test_herdr_app_lagebild_1118.py::test_zeilentexte_aller_zustaende
- **AC-5:** Given Zeilen in gemischter Reihenfolge, 3 mit Zustand `fertig` und ein `ausfall` / When der Abschnitt gebildet wird / Then gilt die Reihenfolge wartet_auf_po, haengt_fest, steht, arbeitet, ausgeliefert, als_naechstes, wartet, unbekannte (innerhalb wie in der Datei), rechts steht „3 fertig“ (bei 0 entfällt) und „Ausfall, Stand 14:02“ erscheint nur bei `ausfall`
  - Test: tests/test_herdr_app_lagebild_1118.py::test_reihenfolge_n_fertig_und_ausfall
- **AC-6:** Given Dateiinhalte null, kein JSON-Objekt, `zeitpunkt` keine Zahl, `vorhaben` keine Liste, Ablehnung und Alter von 5:59, 6:00, 14:59 und 15:00 Min / When die Meldung gebildet wird / Then lauten sie „Kein Lagebild vorhanden“, „Lagebild nicht lesbar“, „Rechner des Dirigenten nicht erreichbar“, bei 6:00 „VERALTET, Stand vor 6 Min“, bei 15:00 „Dienst steht, Stand vor 15 Min“ und bei 5:59 keine Altersmeldung
  - Test: tests/test_herdr_app_lagebild_1118.py::test_meldungen_und_schwellen_an_den_grenzen
- **AC-7:** Given ein früher gelesener Stand und danach Ablehnung oder Zeitablauf / When der Abschnitt gebildet wird / Then stehen die Meldung „Rechner des Dirigenten nicht erreichbar“ und darunter der letzte Stand mit seiner Uhrzeit, ab 6 Min zusätzlich die Altersmeldung, und bei fehlender oder unlesbarer Datei kein früherer Stand
  - Test: tests/test_herdr_app_lagebild_1118.py::test_nicht_erreichbar_zeigt_letzten_stand
- **AC-8:** Given eine laufende Lesung und der 30-s-Takt / When der Takt erneut auslöst, 60 s ohne Antwort vergehen oder eine verspätete Antwort eintrifft / Then beginnt keine zweite Lesung zugleich, nach 60 s gilt der Rechner als nicht erreichbar mit neuer Lesung, die verspätete Antwort wird verworfen und bei `checking()` oder unsichtbarem Fenster wird nicht gelesen
  - Test: tests/test_herdr_app_lagebild_1118.py::test_laden_ohne_ueberlappung_und_zeitablauf_60s
- **AC-9:** Given Vorhaben und Zeilen, die kein Objekt sind / When der Abschnitt gebildet wird / Then werden sie übersprungen, die übrigen Einträge erscheinen und die Spalte fällt nicht aus
  - Test: tests/test_herdr_app_lagebild_1118.py::test_kaputte_eintraege_werden_uebersprungen
- **AC-10:** Given ein Wegwerf-Ordner mit installation.json / When `einrichten --dirigent <Name>` läuft, danach ohne Option und bei erstmaligem Einrichten ohne Option / Then steht `dirigent` mit `{rechner, pfad}` in installation.json, ein früherer Wert bleibt erhalten, sonst gilt der eigene Rechner, und lagebild.js wird mitkopiert
  - Test: tests/test_herdr_app_lagebild_1118.py::test_skript_dirigent_schreibt_behaelt_und_standard
- **AC-11:** Given der Fokus liegt auf einer Claude-Sitzung, einem Helfer, außerhalb einer Claude-Sitzung und deren Karte ist verschwunden / When das Bezugs-Epic bestimmt wird / Then zählt ein Helfer zur obersten Elternsitzung, außerhalb gilt die zuletzt fokussierte Sitzung weiter, solange es ihre Karte gibt, sonst gilt „Kein Epic für diese Sitzung“
  - Test: tests/test_herdr_app_lagebild_1118.py::test_fokus_ausserhalb_und_helfer
- **AC-12:** Given der Quelltext von main.js, modell.js und lagebild.js / When er geprüft wird / Then enthält er weder exec noch hc noch fetch noch writeTextFile noch setAgentOrder, und `herdr-app check` ist grün (Test übersprungen ohne herdr-app)
  - Test: tests/test_herdr_app_lagebild_1118.py::test_mod_ohne_verbotene_aufrufe_und_check_gruen
- **AC-13:** Given dieselbe lagebild.json, einmal vom Feld gebildet und einmal von `dirigent.py lage --json` gelesen / When beide verglichen werden / Then nennen Feld und Datei für das gezeigte Epic dieselben offenen Aufgaben mit denselben Zuständen, dieselbe Anzahl fertiger Aufgaben und dieselbe Stand-Uhrzeit
  - Test: tests/test_herdr_app_lagebild_1118.py::test_gleichstand_feld_und_datei

## Test Plan

Automatische Tests (jeweils an eine AC oben gebunden):
- `pytest tests/test_herdr_app_lagebild_1118.py` (reine Funktionen über node, Skript gegen Wegwerf-Ordner)
- `pytest tests/test_herdr_app_ticketspalte_1117.py` (Verbote jetzt auch für lagebild.js)

Beleg in der echten App: Serverdatei und `herdr-app shot` zum selben Zeitpunkt vergleichen (Stand-Uhrzeit, Zeilen, Zustände); Bild nicht veröffentlichen.

## Architektur-Entscheidung (ADR)

- **ADR-Nr.:** keine
- **Rationale:** Additive Erweiterung des vorhandenen Mods um reine Funktionen und eine Skript-Option, ohne Eingriff in bestehende Architektur; die Layoutwahl (Entwurf A) und die Epic-Beschränkung sind PO-Entscheidungen dieses Tickets.

## Changelog

- 2026-12-17: Initial spec created
