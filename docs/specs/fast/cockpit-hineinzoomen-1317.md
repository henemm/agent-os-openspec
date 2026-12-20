# Mini-Spec: cockpit-hineinzoomen-1317 (Issue #1317, Schritt 1: Hineinzoomen)

Der PO hat am 20.12.2026 **Variante A** gewählt (Kommentar in #1317: Entwurf, Bilder hell und dunkel, alle neuen Texte wörtlich). Dieser Schritt baut auf #1314 (4.96.5) auf. Die rechte Leiste bleibt wie heute (eine Ansicht je Projekt); „umschaltbar und gefiltert“ ist Schritt 2 (#1331). `balken()`, `epicHilfe()`, Übersicht, Backlog und der Auslastungsbereich (#1262) bleiben unberührt.

## Scope

- In: `modell.js` (Issue-Zeilen je Epic mit Stand und Wer), `main.js` (Zoomstufen, Brotkrume, zwei neue Seiten, Esc), neuer Test `tests/test_herdr_app_cockpit_1317.py`, `docs/bedienung.md`, CHANGELOG, Version (erst vor dem Ausliefern).
- Out: #1331 (Leiste umschaltbar, Filter), #1262, #1297, #1310, Übersichtszeilen, Backlog.

## Was ändert sich

- **Drei Stufen:** (1) Übersicht wie heute; (2) Klick auf ein Projekt: das Projekt nimmt den Platz ein, darunter seine Epics, laufende oben, danach die Zwischenzeile „Ruhen · kein Issue in Arbeit“ und die übrigen; (3) Klick auf ein Epic: seine Issues. „‹ Zurück · esc“ und Esc gehen eine Stufe zurück; die Brotkrume „Alle Projekte › <Projekt> › <Epic>“ ist klickbar.
- **Stufe 2:** Kopf „<Projekt>“ mit „<Zustand> · <n> offene Epics · <n> Frage(n) an dich · <n> in Arbeit“ und „Heute fertig: <n>“. Spalten „Epic / Fortschritt / Braucht dich / Läuft gerade“. Fortschritt über `balken()` und „<f> von <g> fertig“, Frage mit „Antworten“, laufende Sitzungen als „#<Nr> <Phase>“ plus Rechner.
- **Stufe 3:** Kopf mit Titel, Ziel, Balken und `epicHilfe()`-Text; Spalten „Nr. / Issue / Stand / Wer arbeitet daran“. Reihenfolge: wartet auf dich, läuft, offen (höchstens 3, dann „+ <n> weitere offene Issues · ▶ <n> fertig“), danach Unter-Epics mit „Unter-Epic“ und „<f> von <g> fertig“.
- **Stand je Issue in Klartext:** „wartet auf dich · <Phase>“ (offene Frage), „<Phase>“ (arbeitende Sitzung), „offen“, „fertig“. Phase aus der Schrittmarke der Sitzung (`SCHRITTE`: Kontext, Analyse, Spezifikation, Freigegeben, Tests, Bau, Gegenprüfung, Abnahme, Auslieferung). **Grenze:** Ohne Sitzung am Issue kennt das Cockpit keine Phase, dann „offen“ bzw. „fertig“.
- **Wer:** „<Rechner> · seit <Dauer>“ der Sitzung am Issue, sonst „–“. Eine kleine Spur (8 Segmente) zeigt die Phase der arbeitenden bzw. wartenden Sitzung.
- **Fußzeile:** Stufe 2 „Klick auf ein Epic zeigt seine Issues“, Stufe 3 „Zurück zeigt wieder das ganze Projekt“.
- **Rechts:** bei Stufe 2 und 3 die bestehende Projektansicht; die Zoomstufe merkt sich keine Wahl über das Schließen hinaus.

## Was darf sich nicht ändern

Zahlen und Balken je Epic (gleich wie Übersicht und Backlog), Fragen beantworten, Kennzahlen-Filter, Tastenkürzel 1–9, Backlog- und Entscheidungsansicht.

## Acceptance Criteria

- **AC-1:** `cockpit()` liefert je Epic-Zeile `schritte` mit je Issue `stand` (`wartet`, `laeuft`, `offen`, `fertig`), `phase` (Klartext aus der Sitzung oder leer) und `wer` (Rechner und `since` der Sitzung am Issue oder leer); die Zahlen stimmen mit `fortschritt()` überein.
- **AC-2:** `standText(i)` liefert exakt „wartet auf dich · <Phase>“, „<Phase>“, „offen“, „fertig“ (ohne Phase bei Frage: „wartet auf dich“).
- **AC-3:** `main.js` zeichnet Stufe 2 und 3 mit den wörtlichen Texten oben; Esc und „‹ Zurück · esc“ gehen eine Stufe zurück, die Brotkrume springt zur gewählten Stufe.
- **AC-4:** Keine Frage und keine laufende Sitzung des Projekts geht auf Stufe 2 verloren (Epics plus „Ohne Epic“).
- **AC-5:** Vor der Auslieferung Fensternachweis (hell und dunkel, erfundene Daten) auf dem iMac durch die Leitstand-Sitzung; auf dem MacBook Pro wird kein Fenster geöffnet.

## Test Plan

`tests/test_herdr_app_cockpit_1317.py` nach dem Muster von `_1314` (node-Läufe mit erfundenen Daten, Textprüfungen der Quellen), zuerst rot. Dazu Läufe von `_1229`, `_1282`, `_1300`, `_1314`.

## Definition of Done

Alle AC erfüllt, Tests grün, `docs/bedienung.md` ergänzt, CHANGELOG und Version auf dem neuesten Hauptstand, Ergebnis ins Issue, Leitstand imac/t6s informiert; #1331 danach starten.
