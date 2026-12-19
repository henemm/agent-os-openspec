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
- [ ] **AC-8 (Nachweis):** Nach der Veröffentlichung auf dem MacBook Pro eingerichtet und im echten Fenster angesehen (hell und dunkel); Zahlen mit GitHub verglichen für ein Projekt, ein Epic, ein Epic mit Unter-Epic, „Ohne Epic“ und ein leeres Epic; Belege als Kommentar im Issue.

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

## Herkunft der Vorbedingungen

<!-- vom Prüfer auszufüllen, siehe `precondition_origins.py` -->

## Verdict

VERIFIED (Runde 2, keine CRITICAL/HIGH)

## Geprüfte Dateien

- sha256:b49c05068aa77d02529203db7677c1a6baf96918769642f293be45d39cc6460e  core/herdr-app/openspec-cockpit/backlog.js
- sha256:c43a3dde08c9529ed7bc815fe79ba755e2d126ff2a92c19b5935e0564eb8e641  core/herdr-app/openspec-cockpit/balken.js
- sha256:3dc2166dc1a517c4b1eb6b69f0578cc9724dc14da8d5209dace74d69fbbda7b4  core/herdr-app/openspec-cockpit/main.js

## Prüfbasis

- base: d15c7d99b00d567519db43c7af3481d5403c5dee
- blob:850ccadca2fefd6097a415432eea2bd15662512f  core/herdr-app/openspec-cockpit/backlog.js
- blob:62b889e63bdfd82871af9c2876657ca934256189  core/herdr-app/openspec-cockpit/balken.js
- blob:1ec4eae3e832e83ee78c86410c6e860da4e71011  core/herdr-app/openspec-cockpit/main.js
- fp:def778096f3be4abebccecc5f85f1417de06d5e6526b50dca05035d5c96a6da1  core/herdr-app/openspec-cockpit/backlog.js
- fp:3dbc1da6459617271320e748c1975c568bd5ac40f9c599b199662212e9f45a8f  core/herdr-app/openspec-cockpit/balken.js
- fp:724dce0ba4b1d7559eeb852436865442bb3da861804eb4cc8b91b30df45fdc7c  core/herdr-app/openspec-cockpit/main.js

## Geprüfte Dateien

- sha256:b49c05068aa77d02529203db7677c1a6baf96918769642f293be45d39cc6460e  core/herdr-app/openspec-cockpit/backlog.js
- sha256:c43a3dde08c9529ed7bc815fe79ba755e2d126ff2a92c19b5935e0564eb8e641  core/herdr-app/openspec-cockpit/balken.js
- sha256:3dc2166dc1a517c4b1eb6b69f0578cc9724dc14da8d5209dace74d69fbbda7b4  core/herdr-app/openspec-cockpit/main.js

## Prüfbasis

- base: d15c7d99b00d567519db43c7af3481d5403c5dee
- blob:850ccadca2fefd6097a415432eea2bd15662512f  core/herdr-app/openspec-cockpit/backlog.js
- blob:62b889e63bdfd82871af9c2876657ca934256189  core/herdr-app/openspec-cockpit/balken.js
- blob:1ec4eae3e832e83ee78c86410c6e860da4e71011  core/herdr-app/openspec-cockpit/main.js
- fp:def778096f3be4abebccecc5f85f1417de06d5e6526b50dca05035d5c96a6da1  core/herdr-app/openspec-cockpit/backlog.js
- fp:3dbc1da6459617271320e748c1975c568bd5ac40f9c599b199662212e9f45a8f  core/herdr-app/openspec-cockpit/balken.js
- fp:724dce0ba4b1d7559eeb852436865442bb3da861804eb4cc8b91b30df45fdc7c  core/herdr-app/openspec-cockpit/main.js

## Geprüfte Dateien

- sha256:b49c05068aa77d02529203db7677c1a6baf96918769642f293be45d39cc6460e  core/herdr-app/openspec-cockpit/backlog.js
- sha256:c43a3dde08c9529ed7bc815fe79ba755e2d126ff2a92c19b5935e0564eb8e641  core/herdr-app/openspec-cockpit/balken.js
- sha256:fd8b3e0b1b8f519e0bbf20806c9ef16685bd3a9833f0883ee27f94afc0185642  core/herdr-app/openspec-cockpit/main.js

## Prüfbasis

- base: 695b584fd1179a3ae36da8dd1fc596cc0a4453b4
- blob:850ccadca2fefd6097a415432eea2bd15662512f  core/herdr-app/openspec-cockpit/backlog.js
- blob:62b889e63bdfd82871af9c2876657ca934256189  core/herdr-app/openspec-cockpit/balken.js
- blob:1d865a0724e5ea2c07d717b4ce5b458fd64b072f  core/herdr-app/openspec-cockpit/main.js
- fp:def778096f3be4abebccecc5f85f1417de06d5e6526b50dca05035d5c96a6da1  core/herdr-app/openspec-cockpit/backlog.js
- fp:3dbc1da6459617271320e748c1975c568bd5ac40f9c599b199662212e9f45a8f  core/herdr-app/openspec-cockpit/balken.js
- fp:c9058981987d8013b0c021dccb5a4f9b91d9241a629e1d2275671fa5fa72729f  core/herdr-app/openspec-cockpit/main.js
