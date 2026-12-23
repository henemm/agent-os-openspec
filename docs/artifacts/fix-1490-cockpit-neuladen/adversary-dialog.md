# Adversary Dialog — fix-1490-cockpit-neuladen
Spec: docs/specs/fast/cockpit-neuladen-1490.md
Datum: 2026-12-23 09:28

## Checkliste
- [x] **AC-1:** Given `scripts/herdr_app_cockpit.py einrichten` (und `scripts/herdr_app_projekte.py einrichten`) / When alle Dateien geschrieben sind / Then wird als letzter Schritt `main.js` der Mod an Ort und Stelle mit seinem Inhalt neu geschrieben (gleiche Datei, kein Ersetzen), damit die laufende App neu lädt. Ein Test belegt: nach `einrichten` (mit `HERDR_APP_HOME` im Temp-Ordner und Attrappe für `herdr-app check`) ist `main.js` die zuletzt geschriebene Datei des Mod-Ordners, und die Hilfsfunktion behält die Datei (gleiche inode, gleicher Inhalt). Rot mit dem bisherigen Stand.
- [x] **AC-2:** Given die Übersicht „Alle Projekte“ (`leiste.js landkarte`) / When Themenblock und aufgeklappte Rechner-Auslastung mehr Platz wollen als da ist / Then behält die Projektliste (`lw-zeilen`) eine Mindesthöhe von 180 Punkt; Themenblock (`lw-themen`) und Auslastungstabelle (`lw-ra`) geben Höhe ab (schrumpfen bis 0, rollen innerhalb ihrer Fläche). Ein Test am Quelltext prüft `min_h(180)` an `lw-zeilen` und schrumpfbare, rollende `lw-themen`/`lw-ra`; rot mit dem bisherigen Stand.
- [x] **AC-3:** Given beauftragte Epics, an denen keine Sitzung arbeitet / When die Kopfzeile berechnet wird (`modell.js landkartenKopf`) / Then heißt sie „1 Epic beauftragt, noch ohne Sitzung“ bzw. „N Epics beauftragt, noch ohne Sitzung“; arbeiten an einigen: „N Epics beauftragt, an A wird gearbeitet“ (unverändert), an dem einen: „1 Epic beauftragt, daran wird gearbeitet“ (unverändert). Der Satz „an keinem wird gearbeitet“ kommt nicht mehr vor.
- [x] **AC-4:** Given eine laufende Sitzung mit Ticketnummer, deren Ticket als Teil eines Epics bekannt ist / When „Jetzt gerade“ gezeichnet wird (`jetztGerade`) / Then steht der Ticket-Titel aus GitHub statt des Sitzungsnamens. Ist kein Titel bekannt und sieht der Name wie eine Arbeitskopie aus (nur Kleinbuchstaben, Ziffern, Bindestriche/Unterstriche, mindestens ein Bindestrich, kein Leerzeichen), steht „#<Ticket>“, ohne Ticket „einer Sitzung“ (z. B. „Lässt „#3936“ gegenprüfen“). Sitzungen mit Label `openspec.rolle=leitstand` zählen weder in „Läuft gerade“ noch in „Es arbeiten:“.
- [x] **AC-5:** Given die Fußzeile „Es arbeiten:“ / Then hat sie keine feste Höhe mehr und bricht um (`flex_wrap`), statt rechts abzuschneiden.
- [x] **AC-6:** Given die echte App auf dem MacBook Pro nach Auslieferung und `herdr_app_cockpit.py einrichten` / When `herdr-app shot` in der Ansicht „Cockpit“ / Then sind Projektzeilen zu sehen, keine Leerfläche; das Bild steht im Issue. Vorher im Testfenster (zweite Instanz, eigenes `HERDR_APP_HOME`, erfundene Themen über `OPENSPEC_THEMEN_DIR`) drei Zustände: nur Entschiedenes, nur Offenes, gar nichts, jeweils mit aufgeklappter Auslastung und sichtbaren Projektzeilen. (Beleg an der echten App in Phase 7; Implementierung ermöglicht ihn plausibel.)

## Dialog

### Runde 1
**Adversary:** Spec gelesen, `git diff HEAD` und Test-Commit b237d60a geprüft; Lauf `pytest tests -k "cockpit or herdr_app or leitstand or 1490 or 1380" -q -n 4`: 1301 passed, 1 skipped (nicht 1490), 0 failed. Je AC Beweis gefordert.
**Implementierer:** Beweise per Probe:
- AC-1 CONFIRMED.
Code reference: scripts/herdr_app_leiste.py:56
Code reference: scripts/herdr_app_cockpit.py:90
Code reference: scripts/herdr_app_projekte.py:104
`neu_laden` = `write_bytes(read_bytes())`, Temp-Probe: gleiche inode, gleicher Inhalt; Aufruf jeweils als letzter Schritt; frühe Abbrüche (`sys.exit`) erreichen ihn nie, nichts halb/doppelt geladen.
- AC-2 CONFIRMED.
Code reference: core/herdr-app/openspec-cockpit/leiste.js:106
Code reference: core/herdr-app/openspec-cockpit/main.js:877
Code reference: core/herdr-app/openspec-cockpit/main.js:1039
`lw-zeilen` `flex_1().min_h(180)` mit Scroll; `lw-themen`/`lw-ra` `flex_initial().min_h(0)` mit `overflow_y_scroll()`; `flex_initial` laut gpui-kit.d.ts:3019 „allow to shrink but not grow“.
- AC-3 CONFIRMED.
Code reference: core/herdr-app/openspec-cockpit/modell.js:239
Zweig `!a` liefert „… beauftragt, noch ohne Sitzung“, andere Zweige unverändert, „an keinem wird gearbeitet“ nicht mehr im Code.
- AC-4 CONFIRMED.
Code reference: core/herdr-app/openspec-cockpit/modell.js:254
node-Probe: Titel aus GitHub gewinnt, Nicht-Arbeitskopie-Namen bleiben, Arbeitskopie ohne Ticket → „einer Sitzung“, mit Ticket → „#1“, leerer Titel fällt zurück, `terminal: undefined` crasht nicht; Leitstand-Sitzungen fehlen in `laeuft`, `rechner` und „Anderswo“.
- AC-5 CONFIRMED.
Code reference: core/herdr-app/openspec-cockpit/leiste.js:169
Kein `h(34)`, `flex_wrap().px(18).py(6)`.

### Runde 2
**Adversary:** Randfälle und Nebenbedingungen. F001 (LOW, edge_case),
Code reference: core/herdr-app/openspec-cockpit/modell.js:260
: `z.schritte.map` ohne `reihe()`-Schutz wirft TypeError bei handgebauter Zeile ohne `schritte`. Nebenbedingung: keine Änderung an #1502-Teilen von main.js? Doku und Notizdatei?
**Implementierer:** F001 real nicht erreichbar: modell.js:96 setzt `schritte` immer, modell.js:268 greift schon heute ungeschützt zu; kein Fix nötig (LOW, außerhalb des Pfads). Nebenbedingungen CONFIRMED: `git diff -U0` zeigt in main.js nur die Hunks :877 und :1039, THEMEN_LESEN/entschiedenZeile/stapel/themaZeile und themen.js unverändert.
Code reference: docs/bedienung.md:110
(Kopfsatz, 180 Punkt, Ticket-Titel, Leitstand zählt nicht, Einrichten lädt neu);
Code reference: changes/1490-cockpit-neuladen.md:1
(`bump: patch`, Fixed). Testdaten-Korrektur
Code reference: tests/test_cockpit_neuladen_1490.py:124
(Epic 130 → oberstes Epic 20), keine Aussage geändert. AC-6 bleibt der Phase 7 (echte App, drei Zustände im Testfenster).

## Herkunft der Vorbedingungen

Kein Sprachprofil konfiguriert (`precondition_origins.default_lang` fehlt); keine neuen Vorbedingungen aus Fremdquellen.

## Verdict
VERDICT: VERIFIED
Befunde: F001 (LOW, nicht real erreichbar, kein Fix).

## Geprüfte Dateien

- sha256:2dec8bdc21adea3e848879fdbaa77ad9678dd6d8f14dc45236fee41b4e9f40b2  changes/1490-cockpit-neuladen.md
- sha256:74e4a413d639c39ed7d18b95f9370fec1a0e0947b5243bb76a7f57e707cf7f5e  core/herdr-app/openspec-cockpit/leiste.js
- sha256:86a4836368cd8a20dbf79b66e6fbb9d42c47489c3e4945a5e787cc3085c26cda  core/herdr-app/openspec-cockpit/main.js
- sha256:2d588bbcc76e70ae69ab88ddb83249385a0ed5bc9768faff4df734765d879678  core/herdr-app/openspec-cockpit/modell.js
- sha256:909575fb6344f3c2d26158b52897ffe731d1325ee948f00083fd3146f4e867df  docs/bedienung.md
- sha256:3d777d3225f934a7d1a396fefa57ffe9696ef15a159c235058971c8c0308fc04  scripts/herdr_app_cockpit.py
- sha256:e73a5d3c3b39afecb874f1a1cc93bb251254cee821b12b8f033acf80967ce23c  scripts/herdr_app_leiste.py
- sha256:c173f828c870700471f8c63c5ceb992a89928687dbbe6597c3a781f8161ff385  scripts/herdr_app_projekte.py
- sha256:e02110c3101bd02766f1512c8114762bdeb6dbcda51eda0320e2c43f58e62912  tests/test_cockpit_neuladen_1490.py

## Prüfbasis

- base: 911a3707eef35eeccad674889799c1be9d09f507
- blob:ac19b520566cabe60cbf28c91184c2856621df71  changes/1490-cockpit-neuladen.md
- blob:f244b509553e911a8b4a88021809a6b53e4eb120  core/herdr-app/openspec-cockpit/leiste.js
- blob:c3013903b9195894954c5646271f851aef080779  core/herdr-app/openspec-cockpit/main.js
- blob:c81ece1c85bf695029c831ee0e6796e0e9f8ea16  core/herdr-app/openspec-cockpit/modell.js
- blob:225c9d589c23d6e11b2a97d17f31b2d372a57517  docs/bedienung.md
- blob:acbb310994d6614859a623f7c93a327860d9bf2f  scripts/herdr_app_cockpit.py
- blob:c8239be28316c5e53df251dafd7bf0075e145d18  scripts/herdr_app_leiste.py
- blob:b72dc3ef1fe1608b39aaecf464aa23fd0359b40a  scripts/herdr_app_projekte.py
- blob:10c668e12ef899894698e9e057b8044e9151eb97  tests/test_cockpit_neuladen_1490.py
- fp:f036f32d29149643a98f3e46e513d4615f1e80dbae2d3dc961b177336a6ddfa3  changes/1490-cockpit-neuladen.md
- fp:a964bfd617191ea65888be50645daaa6e9ce418b1ca38a9c7c1f9e662a2917b4  core/herdr-app/openspec-cockpit/leiste.js
- fp:bd3f2a9c2d4c576f52eede19dffc727338e09cefeb513d080483b81406787289  core/herdr-app/openspec-cockpit/main.js
- fp:361e68b9af5e210f48293b43abd275177edf16d1ea48f45dc3b992d1717549e2  core/herdr-app/openspec-cockpit/modell.js
- fp:b483b43c791446dfed4e51d75cdba7eefc8a6dc5ed3a46cd130a085514870b53  docs/bedienung.md
- fp:561e29554670db3b4894a0e170e14cbda45f8dca0e22f62492f5673ca637c471  scripts/herdr_app_cockpit.py
- fp:8ed10cf2ddd86a1da238bf56240e0b0aac65ece6da255c9d2a2386af7e6467c8  scripts/herdr_app_leiste.py
- fp:6769d372d75d985aa5266647a592997cee59623516cdf3a0611cc26207129499  scripts/herdr_app_projekte.py
- fp:638f7cb0c571a80161456872955a3423b02c14cd26995ff6f5afeb7818934ce4  tests/test_cockpit_neuladen_1490.py
