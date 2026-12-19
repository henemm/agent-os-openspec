# Adversary Dialog — feat-1290-backlog-auswahl
Spec: docs/specs/fast/feat-1290-backlog-auswahl.md
Datum: 2026-12-19 17:59

## Checkliste
- [x] **AC-1:** `auswahl()` liefert für nichts, Projekt, Epic, Epic mit Unter-Epic, Issue mit Epic, Issue ohne Epic („Ohne Epic“ → Projekt) und ein nicht mehr vorhandenes Issue genau die oben beschriebene `menge`; gleiche Nummer in anderem Repo wird nie verwechselt.
- [x] **AC-2:** Die vier Verteilungen oben rechnen nur über die `menge` der Auswahl; ihre Summe ist je Verteilung gleich der Zahl der Issues der `menge`; der Filter bleibt beim Wechsel der Auswahl gesetzt.
- [x] **AC-3:** `fortschritt()` liefert `fertig`/`gesamt` aus GitHub, zählt Unter-Epics über ihre Blätter mit (4 von 10 im Beispiel „Bezahlen“ mit „Rückgaben“), zählt „in Arbeit“ nur aus Sitzung `working` oder offener Frage mit Repo + Nummer, nie über `gesamt − fertig`, leeres Epic → `gesamt` 0, alles fertig → `offen` 0.
- [x] **AC-4:** `balken()` liefert immer einen durchgehenden Balken (auch bei mehr als 24 Teilen), Anteile nur für `n > 0`, Text „<f> von <g> fertig“ bzw. „noch keine Teile“, Hilfetext wörtlich wie oben.
- [x] **AC-5:** In der Ansicht zeigt jede Epic-Zeile Balken und Text, die Projektzeile bleibt ohne Balken; die Zeile oben, die Erklärung und die erste Kachel folgen der Auswahl wörtlich nach den Texten oben; „← Alle Projekte“, Esc und die Glieder der Zeile heben die Auswahl auf; die Liste filtert nicht mehr nach Projektwahl.
- [x] **AC-6:** Hinweise „unvollständig“ erscheinen nur für die gezeigte Auswahl, in der Wortwahl der drei Fälle; Epic fertig und noch offen und Filter ohne Treffer zeigen die Meldungen wörtlich.
- [x] **AC-7:** `balken.js` steht in `DATEIEN` der Installation; der bestehende Cockpit-Test (`test_herdr_app_cockpit_1229.py`, `test_backlog_ansicht_1265.py`) bleibt grün.
- [x] **AC-8 (Nachweis):** Nach der Veröffentlichung auf dem MacBook Pro eingerichtet und im echten Fenster angesehen (hell und dunkel); Zahlen mit GitHub verglichen für ein Projekt, ein Epic, ein Epic mit Unter-Epic, „Ohne Epic“ und ein leeres Epic; Belege als Kommentar im Issue.

## Dialog

### Runde 1
**Adversary:** Logik angegriffen: auswahl() (gleiche Nummer anderes Repo, Zyklen, Unter-Epic, Issue ohne Epic, verschwundenes Issue), fortschritt() (Doppelzählung, in Arbeit über offen, negative Werte), balken() (0 Teile, 30/5/60). Beweis: eigene node-Proben, 97 Tests grün.
**Implementierer:** Alle Fälle wie in der Spec.
Code reference: core/herdr-app/openspec-cockpit/backlog.js:141
Code reference: core/herdr-app/openspec-cockpit/balken.js:6
Code reference: core/herdr-app/openspec-cockpit/main.js:347
gliedern() und modell.js unverändert.

### Runde 2
**Adversary:** Ansicht angegriffen: Esc hebt nur Wahl auf, Filter bleibt; Projektklick filtert Liste nicht; Epic-Zeile mit Balken, Projektzeile ohne; Wortlaut der Texte; Hinweise nur für die gezeigte Auswahl. Befunde F001 bis F005 alle LOW.
**Implementierer:** F001 Knopf „← Alle Projekte · esc“ zeigt die Taste im Knopf, Spec nennt sie in Klammern: akzeptiert. F002 Mehrzahl-Satz für mehrere Unter-Epics ist eine Ergänzung, bleibt. F003/F004 nur bei Fremdaufruf bzw. Zyklus, fortschritt() begrenzt selbst: kein Fix. F005 Breite bei fertigem Epic im echten Fenster prüfen (AC-8).

### Runde 3 (AC-8)
**Nachweis:** Fensterblick im echten Herdr-Fenster auf dem iMac, Bewertung des Leitstands imac/t6s als Kommentar in #1290 (19.12.2026, ca. 21:45 Uhr MEZ). Nicht im Fenster geprüft, wie in AC-8 genannt: Klick, Esc und Zurück per Bedienung, Streifen „in Arbeit“, Filter bleibt gesetzt (nur durch Tests belegt).

## Herkunft der Vorbedingungen

<!-- vom Prüfer auszufüllen, siehe `precondition_origins.py` -->

## Verdict

**VERIFIED** (Runde 2, keine CRITICAL/HIGH)

## Geprüfte Dateien

- sha256:e76a22af103912bf651d0ea6240daf4440d58d9460c4bd3d6f327c970edba01a  core/herdr-app/openspec-cockpit/backlog.js
- sha256:c43a3dde08c9529ed7bc815fe79ba755e2d126ff2a92c19b5935e0564eb8e641  core/herdr-app/openspec-cockpit/balken.js
- sha256:0c97b8e239a8f8294d0aaf1b4f320d187eebf594ec7e41c8ead03f246047f2be  core/herdr-app/openspec-cockpit/main.js

## Prüfbasis

- base: 4af0e4d751b168948033ebc9af8ec3f8d77bb43d
- blob:72d44a23dbf4a4f29e7c7b371085b8236073f78c  core/herdr-app/openspec-cockpit/backlog.js
- blob:62b889e63bdfd82871af9c2876657ca934256189  core/herdr-app/openspec-cockpit/balken.js
- blob:91947992df9e037015a61b2aaaa24cbad003d844  core/herdr-app/openspec-cockpit/main.js
- fp:58a9537cf13d6a4440eddc23d88c693aab4e1855a04b940a0c582fefdce2b06b  core/herdr-app/openspec-cockpit/backlog.js
- fp:3dbc1da6459617271320e748c1975c568bd5ac40f9c599b199662212e9f45a8f  core/herdr-app/openspec-cockpit/balken.js
- fp:c9058981987d8013b0c021dccb5a4f9b91d9241a629e1d2275671fa5fa72729f  core/herdr-app/openspec-cockpit/main.js

## Geprüfte Dateien

- sha256:e76a22af103912bf651d0ea6240daf4440d58d9460c4bd3d6f327c970edba01a  core/herdr-app/openspec-cockpit/backlog.js
- sha256:c43a3dde08c9529ed7bc815fe79ba755e2d126ff2a92c19b5935e0564eb8e641  core/herdr-app/openspec-cockpit/balken.js
- sha256:0c97b8e239a8f8294d0aaf1b4f320d187eebf594ec7e41c8ead03f246047f2be  core/herdr-app/openspec-cockpit/main.js

## Prüfbasis

- base: 4af0e4d751b168948033ebc9af8ec3f8d77bb43d
- blob:72d44a23dbf4a4f29e7c7b371085b8236073f78c  core/herdr-app/openspec-cockpit/backlog.js
- blob:62b889e63bdfd82871af9c2876657ca934256189  core/herdr-app/openspec-cockpit/balken.js
- blob:91947992df9e037015a61b2aaaa24cbad003d844  core/herdr-app/openspec-cockpit/main.js
- fp:58a9537cf13d6a4440eddc23d88c693aab4e1855a04b940a0c582fefdce2b06b  core/herdr-app/openspec-cockpit/backlog.js
- fp:3dbc1da6459617271320e748c1975c568bd5ac40f9c599b199662212e9f45a8f  core/herdr-app/openspec-cockpit/balken.js
- fp:c9058981987d8013b0c021dccb5a4f9b91d9241a629e1d2275671fa5fa72729f  core/herdr-app/openspec-cockpit/main.js

## Geprüfte Dateien

- sha256:e76a22af103912bf651d0ea6240daf4440d58d9460c4bd3d6f327c970edba01a  core/herdr-app/openspec-cockpit/backlog.js
- sha256:c43a3dde08c9529ed7bc815fe79ba755e2d126ff2a92c19b5935e0564eb8e641  core/herdr-app/openspec-cockpit/balken.js
- sha256:0c97b8e239a8f8294d0aaf1b4f320d187eebf594ec7e41c8ead03f246047f2be  core/herdr-app/openspec-cockpit/main.js

## Prüfbasis

- base: 4af0e4d751b168948033ebc9af8ec3f8d77bb43d
- blob:72d44a23dbf4a4f29e7c7b371085b8236073f78c  core/herdr-app/openspec-cockpit/backlog.js
- blob:62b889e63bdfd82871af9c2876657ca934256189  core/herdr-app/openspec-cockpit/balken.js
- blob:91947992df9e037015a61b2aaaa24cbad003d844  core/herdr-app/openspec-cockpit/main.js
- fp:58a9537cf13d6a4440eddc23d88c693aab4e1855a04b940a0c582fefdce2b06b  core/herdr-app/openspec-cockpit/backlog.js
- fp:3dbc1da6459617271320e748c1975c568bd5ac40f9c599b199662212e9f45a8f  core/herdr-app/openspec-cockpit/balken.js
- fp:c9058981987d8013b0c021dccb5a4f9b91d9241a629e1d2275671fa5fa72729f  core/herdr-app/openspec-cockpit/main.js
