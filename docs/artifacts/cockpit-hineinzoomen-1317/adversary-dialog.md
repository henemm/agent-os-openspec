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

### Runde 4
**Adversary:** F001/F002, Umbenennung `epicKarte` nach Merge mit main und neue Tests geprüft, VERIFIED.
Code reference: core/herdr-app/openspec-cockpit/modell.js:174, core/herdr-app/openspec-cockpit/modell.js:184, core/herdr-app/openspec-cockpit/main.js:697. Keine Befunde; 90 Cockpit-Tests grün, node --check sauber.
**Implementierer:** Nichts zu beheben.

## Herkunft der Vorbedingungen

Neu geschriebene Felder phase und wer stammen aus der laufenden bzw. wartenden Sitzung am Issue (Test: test_stand_phase_wer_je_issue).

## Verdict

VERDICT: VERIFIED

## Geprüfte Dateien

- sha256:d68ad5f6b8740004619f846f21e4bee865a6a2d09b942c8555807237dfd16b12  core/herdr-app/openspec-cockpit/main.js
- sha256:3d88a9b9acc4e9def8baa6386d400e623c216544c6f266a1be0c2f3926934df3  core/herdr-app/openspec-cockpit/modell.js

## Prüfbasis

- base: cad15cdada182bed4a197b918d138f3bb2392f79
- blob:babcc7994b4a91a477f0163806e42babe60dcfeb  core/herdr-app/openspec-cockpit/main.js
- blob:fdffd0a2ff143bd205d5ba117ea665462b290754  core/herdr-app/openspec-cockpit/modell.js
- fp:b58435b83f4d4657d7533395b7234befc5a3cc5e173dc6141492db806b5ed076  core/herdr-app/openspec-cockpit/main.js
- fp:e53a9e790d1cf391cb7d05fee871a023e30ba9831c07cc13454dc8d82a97e43d  core/herdr-app/openspec-cockpit/modell.js
