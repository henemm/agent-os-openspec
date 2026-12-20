# Adversary Dialog — cockpit-hineinzoomen-1317
Spec: docs/specs/fast/cockpit-hineinzoomen-1317.md
Datum: 2026-12-20 09:03

## Checkliste
- [x] **AC-1:** `cockpit()` liefert je Epic-Zeile `schritte` mit je Issue `stand` (`wartet`, `laeuft`, `offen`, `fertig`), `phase` (Klartext aus der Sitzung oder leer) und `wer` (Rechner und `since` der Sitzung am Issue oder leer); die Zahlen stimmen mit `fortschritt()` überein.
- [x] **AC-2:** `standText(i)` liefert exakt „wartet auf dich · <Phase>“, „<Phase>“, „offen“, „fertig“ (ohne Phase bei Frage: „wartet auf dich“).
- [x] **AC-3:** `main.js` zeichnet Stufe 2 und 3 mit den wörtlichen Texten oben; Esc und „‹ Zurück · esc“ gehen eine Stufe zurück, die Brotkrume springt zur gewählten Stufe.
- [x] **AC-4:** Keine Frage und keine laufende Sitzung des Projekts geht auf Stufe 2 verloren (Epics plus „Ohne Epic“).
- [x] **AC-5:** Vor der Auslieferung Fensternachweis (hell und dunkel, erfundene Daten) auf dem iMac durch die Leitstand-Sitzung; auf dem MacBook Pro wird kein Fenster geöffnet.

## Dialog

### Runde 1
**Adversary:** AC-1 bis AC-4 geprüft, VERIFIED.
Code reference: core/herdr-app/openspec-cockpit/modell.js:80 (stand/phase/wer), core/herdr-app/openspec-cockpit/modell.js:128 (standText), core/herdr-app/openspec-cockpit/main.js:686 (Zoomstufen, Brotkrume), core/herdr-app/openspec-cockpit/main.js:692 (epicGruppen, AC-4). Auffälligkeiten F-A (zoom bleibt hängen, wenn Epic verschwindet) und F-B (hängender Trenner ohne Dauer).
**Implementierer:** Beide behoben (main.js zoomSeite setzt zoom auf null, Wer-Zelle ohne leeren Trenner); Lauf 220 bestanden.

### Runde 2
**Adversary:** Nachbesserung und Esc/Zurück/Brotkrume auf allen Stufen geprüft, VERIFIED.
Code reference: core/herdr-app/openspec-cockpit/main.js:348, core/herdr-app/openspec-cockpit/main.js:702, core/herdr-app/openspec-cockpit/main.js:792. Zwei geringe Beobachtungen: dauer() zeigt unter einer Minute „gerade eben“; Esc im offenen Antwortfeld schließt die ganze Zoomtiefe (wie schon vorher beim Projekt).
**Implementierer:** Beides bewusst so belassen (bestehendes Cockpit-Verhalten).

### Runde 3
**Adversary:** Delta nach Leitstand-Bescheid (Zahl „offene Epics“ ohne Unter-Epic, `zoomZurueck`, Tests zu Esc und Mausklick) geprüft, BROKEN: F001 Kachel „in N offenen Epics“ zählte das Unter-Epic noch mit; F002 Ruhetext ebenso.
Code reference: core/herdr-app/openspec-cockpit/modell.js:174, core/herdr-app/openspec-cockpit/modell.js:184.
**Implementierer:** Beide behoben (Filter `!z.tiefe`), Erwartung in test_herdr_app_cockpit_1282.py angepasst; 78 Cockpit-Tests grün. AC-5: Fensterbilder (hell/dunkel, iMac, Stand 17ac3657) vom Leitstand belegt.

## Herkunft der Vorbedingungen

Neu geschriebene Felder phase und wer stammen aus der laufenden bzw. wartenden Sitzung am Issue (Test: test_stand_phase_wer_je_issue).

## Verdict

VERDICT: VERIFIED

## Geprüfte Dateien

- sha256:d84924f650f75f4baf13b626a172daaec388b644446e04ab99cbce053d2db053  core/herdr-app/openspec-cockpit/main.js
- sha256:e7f7ea27f595cbcf479b985ec51daab9c6cbfe3c4b48c369ac11d6fb915c8b44  core/herdr-app/openspec-cockpit/modell.js

## Prüfbasis

- base: 93f5c7b68cc170035e60ecae71b0987d65196cad
- blob:5ff27345ac7cca1b17952e1b8eb09e8435bedb70  core/herdr-app/openspec-cockpit/main.js
- blob:6ba2ff0cd9ff95238d0656e09f347cb9226b5268  core/herdr-app/openspec-cockpit/modell.js
- fp:bf85a20dabcab8e87a8e7ae9fe149158f271a9c0e6b2664726fe96bc0b643e35  core/herdr-app/openspec-cockpit/main.js
- fp:367afba64e4fa7ac2a3ef32d9efa1b6526665431ef64a60508c3653e434e4f76  core/herdr-app/openspec-cockpit/modell.js
