# Mini-Spec: cockpit-rechts-epics-1314 (Issue #1314), Teil 2: rechte Ansicht

Der PO hat in #1282 gewählt: rechte Ansicht **Rechts 1** („1“, 19.12.2026). Bilder (`a-rechts-dunkel.png`, `a-rechts-hell.png`) und alle Texte stehen wörtlich in #1314 und im Entwurfskommentar von #1282; sie werden hier nicht neu erfunden. Teil 1 (Übersicht) ist mit 4.96.0 ausgeliefert. `balken()` und `epicHilfe()` werden benutzt, nicht geändert. Den Auslastungsbereich (#1262, parallele Sitzung) nicht anfassen.

## Scope

- In: `modell.js` (Ziel aus der Zusammenfassung, Satz je Sitzung, Kopf- und Fußtext), `main.js` (`details()` neu, Spalten links entfallen bei offener rechter Ansicht, Terminal-Box samt Nachlesen vom Bildschirm entfällt), neuer Test `tests/test_herdr_app_cockpit_1314.py`, `docs/bedienung.md`, CHANGELOG, Version (erst direkt vor dem Ausliefern).
- Out: #1317, #1310, #1297, #1266, #1262, Übersicht, Backlog.

## Was ändert sich

- **Kopf** rechts: „<n> offene Epics · <n> Frage an dich · <n> in Arbeit“ („Fragen an dich“ bei n ≠ 1).
- **Karte je aktivem Epic** (Frage oder laufende Arbeit): Titel, Ziel, Balken (`balken()`) mit „<f> von <g> fertig · <Klartext aus epicHilfe>“, Fragen (Knopf „Antworten“), je laufender Sitzung ein Satz plus „#<Nr> · seit <Dauer> · <Rechner>“ und „öffnen ›“, „Als Nächstes: <Titel>“, Unter-Epics mit „Unter-Epic“, „<n> offen“ / „<n> fertig“; Offenes und Fertiges eingeklappt. Epics ohne laufende Arbeit sind eine Zeile (Titel, „<f> von <g> fertig“).
- **Ziel** kommt aus der Zeile „**Ziel:**“ der Ticket-Zusammenfassung im Epic-Text (Abfrage holt dafür `body`); fehlt sie, entfällt die Zeile.
- **Sitzungssätze** nach festen Regeln aus Schritt und Titel, ohne Sprachmodell: Kontext „Liest sich ein in „<Titel>““, Analyse „Untersucht gerade „<Titel>““, Spezifikation „Beschreibt die Lösung für „<Titel>““, Freigegeben „Beginnt nach deiner Freigabe mit „<Titel>““, Tests „Schreibt die Prüfungen für „<Titel>““, Bau „Baut gerade „<Titel>““, Gegenprüfung „Lässt „<Titel>“ gegenprüfen“, Abnahme „Prüft das Ergebnis von „<Titel>““, Auslieferung „Liefert „<Titel>“ aus“, ohne Schritt „Arbeitet an „<Titel>““.
- **Ohne Epic:** Fragen und Sitzungen ohne Epic in einem Block „Ohne Epic“, ohne Balken.
- **Fuß:** „Heute fertig: <n>“, „<n> ruhende Sitzung“ / „<n> ruhende Sitzungen“ (Sitzungen, die nicht arbeiten).
- **Terminal-Box entfällt**; „Alle Schritte“ entfällt; „öffnen ›“ führt ins Terminal der Sitzung.
- **Links** entfallen „Läuft gerade“ und „Als Nächstes“, solange die rechte Ansicht offen ist.

## Was darf sich nicht ändern

Übersichtszeilen, Zahlen (je Epic gleich wie Übersicht und Backlog), Fragen beantworten, Filter, Tastenkürzel, Esc/„Schließen · esc“.

## Acceptance Criteria

- **AC-1:** `ausGithub()` liefert je Epic `ziel` aus „**Ziel:** …“ im Epic-Text, sonst leer; `cockpit()` reicht es an die Epic-Zeile durch.
- **AC-2:** `sitzungSatz(s)` liefert für jeden Schritt exakt die Texte oben, `sitzungMeta(s, jetzt)` „#<Nr> · seit <Dauer> · <Rechner>“.
- **AC-3:** `rechtsKopf(p)` und `rechtsFuss(p)` liefern die Texte oben; die Zahlen stimmen mit den Epic-Zeilen überein.
- **AC-4:** `main.js` zeichnet die rechte Ansicht ohne „Alle Schritte“ und ohne Terminalausgabe; links entfallen „Läuft gerade“ und „Als Nächstes“ bei offener Schublade; alle wörtlichen Texte kommen in `main.js`/`modell.js` vor.
- **AC-5:** Keine Frage und keine laufende Sitzung geht in der rechten Ansicht verloren (Epic-Karten plus „Ohne Epic“).
- **AC-6:** Vor der Auslieferung Fensternachweis (hell und dunkel, erfundene Daten) für Teil 1 und 2 auf dem iMac durch die Leitstand-Sitzung; auf dem MacBook Pro wird kein Fenster geöffnet.

## Test Plan

Neue Datei `tests/test_herdr_app_cockpit_1314.py` nach dem Muster von `test_herdr_app_cockpit_1282.py` (node-Läufe, erfundene Daten) plus Textprüfungen der Quellen. Zuerst rot, dann grün; dazu Läufe von `_1229`, `_1282`, `_1300`.

## Definition of Done

Alle AC erfüllt, Tests grün, `docs/bedienung.md` (Satz „Die rechte Ansicht folgt mit #1314“ ersetzt), CHANGELOG und Version auf dem neuesten Hauptstand, Ergebnis ins Issue, Leitstand imac/t6s informiert, #1282 danach schließen.
