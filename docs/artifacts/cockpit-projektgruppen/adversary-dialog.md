# Adversary Dialog — cockpit-projektgruppen
Spec: docs/specs/feat-1264-cockpit-projektgruppen.md
Datum: 2026-12-19 11:19

## Checkliste
- [x] **AC-1:** Given Sitzungen im Ordner flash-u_ontologie und Vorhaben im Repo playground-wild-poc / When das Cockpit zeichnet / Then steht eine Zeile namens flash-u_ontologie mit Sitzungen, Vorhaben und Fortschritt, und der Name playground-… erscheint nirgends.
- [x] **AC-2:** Given Git-Konfiguration, vorhandene Zuordnung und Namensgleichheit liefern verschiedene Ergebnisse / When die Gruppe bestimmt wird / Then gilt die Reihenfolge Git-Ziel, vorhandene Zuordnung, Namensgleichheit.
- [x] **AC-3:** Given die Paare Loose_Ends/loose-ends, gregor-zwanzig/gregor_zwanzig und Meditationstimer / When das Cockpit zeichnet / Then steht je Projekt genau eine Zeile.
- [x] **AC-8:** Given die Sitzungen eines Projekts sind beendet / When das Cockpit zeichnet / Then bleibt der zuletzt gesehene Ordnername als Zeilenname stehen und der Repo-Name erscheint nur bei einem Repo, das nie eine Sitzung hatte.
- [x] **AC-4:** Given eine Gruppe aus Ordner- und Repo-Name / When Issues abgefragt werden / Then wird das echte Repo verwendet und nicht der Anzeigename.
- [x] **AC-5:** Given eine Projektgruppe / When gefiltert, aufgeschlagen oder im Eingabefeld ein Empfänger gewählt wird / Then wird dieselbe Gruppe getroffen, und der Ziel-Merker bleibt bei dieser Gruppe.
- [x] **AC-6:** Given Rechner nicht erreichbar, Datei fehlt, kein origin oder fremder Besitzer / When die Zuordnung gelesen wird / Then fällt sie lautlos auf die nächste Stufe zurück, ohne Absturz, und je Wurzel wird nur einmal gelesen.
- [x] **AC-7:** Given der Quelltext der App / When er nach dem Projektnamen playground durchsucht wird / Then gibt es keinen Treffer, es existiert keine Sonderregel für einzelne Projekte.

## Dialog

### Runde 1
**Adversary:** AC-1 bis AC-8 und beide PO-Zusätze mit eigenen node-Proben belegt (eine Zeile je Projekt, Reihenfolge Git/Zuordnung/Name, Paare, gemerkter Name, Issue-Repos mit 404-Ausweichen, dieselbe Gruppe in Filter/Aufschlagen/Empfänger, Git-Config-Fehlerfälle mit genau einem Lesen je Wurzel, kein „playground“ im Quelltext). Befund F001 (MEDIUM): die Namensregel `/leitstand/i` trifft auch „Leitstand-Bug beheben“. F002–F005 niedrig.
Code reference: core/herdr-app/openspec-cockpit/modell.js:98
Code reference: core/herdr-app/openspec-cockpit/issue.js:16
Code reference: core/herdr-app/openspec-cockpit/gespraech.js:15
Code reference: core/herdr-app/openspec-cockpit/main.js:132
Code reference: core/herdr-app/openspec-cockpit/entscheidungen.js:86
Code reference: core/herdr-app/openspec-projekte/modell.js:147
**Implementierer:** F001 behoben (Name muss auf „Leitstand“ enden oder damit beginnen, kein Ticket, kein #N, Bereichsname vor Pane-Titel), F005 mitgenommen; Tests zuerst rot, danach 328 grün (Commit 0d892280). F002–F004 sind niedrig und bleiben bewusst.

### Runde 2
**Adversary:** Neue Regel mit Proben geprüft („Leitstand“, „flash-u Leitstand“, „Leitstand-Bug“, „Meine Leitstände“, „#5“, Ticket, Label vor Name, ein Eintrag je Projekt); 328 Tests grün, keine Regression. VERIFIED.
Code reference: core/herdr-app/openspec-cockpit/gespraech.js:16
Code reference: core/herdr-app/openspec-cockpit/modell.js:62
**Implementierer:** keine weiteren Änderungen.

## Herkunft der Vorbedingungen

<!-- vom Prüfer auszufüllen, siehe `precondition_origins.py` -->

## Verdict
VERDICT: VERIFIED

## Geprüfte Dateien

- sha256:6a4d1184eabea0db041deda002478fdf697f5f1b85285492b4b74a9764caab20  core/herdr-app/openspec-cockpit/entscheidungen.js
- sha256:82f4d7ddb817223bd2a3132ea0f08cc870456ffa968b2679642d80b5c9e0cb8b  core/herdr-app/openspec-cockpit/gespraech.js
- sha256:f1793922e67fdfc7d6375935d4180234764aa1e7397ae57f8ee22804fef5c150  core/herdr-app/openspec-cockpit/issue.js
- sha256:e533bb6573059f1d1aca28c6116b888820cb51304f82aecfdaae689451e3e2e9  core/herdr-app/openspec-cockpit/main.js
- sha256:ed07a77441e4f82bdb21578b71226cfac7ca09ffd5e9267d3e722f43fbb5dee5  core/herdr-app/openspec-cockpit/modell.js
- sha256:8834e7a6217693b3d9c9c4fcf06f9292b7602f852fa84c9377989f74b9bc2332  core/herdr-app/openspec-projekte/modell.js

## Prüfbasis

- base: 46e2c8e0a151422a76d604dfd30e46d4659d983d
- blob:5968f272ae464e8f2898efd0a3548c101f0fd0af  core/herdr-app/openspec-cockpit/entscheidungen.js
- blob:5a40ee266304c9b0109e4ece712689c46d2c2dbc  core/herdr-app/openspec-cockpit/gespraech.js
- blob:66290007a3e7a05dffab7ddd7ffbc49f30f3c215  core/herdr-app/openspec-cockpit/issue.js
- blob:0e10fea379f32a5126c6f7424fdd0b170fa6a1b2  core/herdr-app/openspec-cockpit/main.js
- blob:e171bc076428bde0c32d0b715071ecda7e8018fe  core/herdr-app/openspec-cockpit/modell.js
- blob:e9484515ac8bab837ca3c5de97d17b9492f4d888  core/herdr-app/openspec-projekte/modell.js
- fp:9d9844036ff71c3b4c87b63559c76c5cedde119b66a0dafc83c8ecc6b2df3493  core/herdr-app/openspec-cockpit/entscheidungen.js
- fp:4c695f374fd5b38fd0723084f83cc0b06bb031d49a48d3c3312b25eec57050cb  core/herdr-app/openspec-cockpit/gespraech.js
- fp:8c77e7a88f038a60e8dd965a44b0f7975a68944688203dba029c190122c5e8c1  core/herdr-app/openspec-cockpit/issue.js
- fp:25bc23d56d7bc291407e24e01d9789b3fc7c4aa943dc37702eab9c618c43a830  core/herdr-app/openspec-cockpit/main.js
- fp:04d98468a94c9692a0b637137f4eed83fc0252db0dd5fe63d1d4e398e92581ba  core/herdr-app/openspec-cockpit/modell.js
- fp:8af18dc9b8b7e20be47f3ebd775a57ca9f050e99ab33f31ac57ce1bcc374d895  core/herdr-app/openspec-projekte/modell.js
