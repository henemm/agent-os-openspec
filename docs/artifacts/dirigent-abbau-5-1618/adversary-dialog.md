# Adversary Dialog — dirigent-abbau-5-1618
Spec: docs/specs/fast/dirigent-abbau-5-1618.md
Datum: 2026-12-25 18:46

## Checkliste
- [x] **AC-1:** `core/herdr-app/openspec-tickets/lagebild.js` existiert nicht; unter `core/herdr-app` und `scripts` kommt weder `lagebild.js` noch `LAGEBILD` noch der Lagebild-Pfad als Datei vor (der Ordnername `dirigent` bleibt).
- [x] **AC-2:** Die Ticket-Spalte zeichnet keinen Abschnitt „LAGEBILD“, liest keine Datei vom Dirigenten und klappt keine Karten ein; Gruppen, Karten, Auswahl der Leiste (`nachAuswahl`) und Ansicht „Produkte“ verhalten sich unverändert.
- [x] **AC-3:** `gliedern(sitzungen, rechnerJson, home, jetzt, repoVon)` der Leiste „Projekte“ liefert je Projekt Leitstand zuerst, dann Wartendes vor Laufendem, ohne Zeilen der Art `epic` oder `ohne-epic`.
- [x] **AC-4:** `beauftragt()` des Cockpits zählt nur Leitstand-Sitzungen (Rolle + Stand); ein Terminal mit Label `openspec.dirigent` ergibt keinen Eintrag. Pfad der Rechnerliste: Standard `.openspec/dirigent/rechner.json`; ein gespeicherter Pfad auf `lagebild.json` führt weiter zu `rechner.json` im selben Ordner.
- [x] **AC-5:** Die drei Einrichte-Skripte richten ihre Ansicht ohne `lagebild.js` ein; die installierten Mod-Ordner enthalten die Datei nicht; `herdr-app check` meldet für die drei Mods keinen Fehler.
- [x] **AC-6:** `docs/bedienung.md` beschreibt keinen Lagebild-Abschnitt, keine Epic-Gruppierung der Leiste „Projekte“ und kein Label `openspec.dirigent`; `docs/architektur.md` nennt `lagebild.js` nicht mehr.
- [x] **AC-7:** Die gesamte Testsuite ist grün; die Ansicht ist im laufenden Fenster belegt (`herdr-app check`/`shot`, hell); die Version ist veröffentlicht (Notizdatei in `changes/`), die Ansichten sind auf diesem Rechner neu eingerichtet.

## Dialog

### Runde 1
**Adversary:** (Bericht des implementation-validator, Runde 1) `pytest -n 4 tests/test_herdr_app_*.py tests/test_dirigent_abbau_1618.py`: 787 passed, 0 failed. AC-1 VERIFIED: lagebild.js fehlt im Ordner openspec-tickets; grep nach lagebild|epicVon|liesDatei|openspec.dirigent|fokusKarte|ohne-epic unter core/scripts/hooks nur harmlose Treffer. AC-2 VERIFIED: Diff von tickets/main.js und modell.js entfernt nur Lagebild, Lader und Einklappen. AC-3 VERIFIED: gliedern liefert nur Zeilen der Art sitzung. AC-4 VERIFIED: beauftragt wertet nur Rolle und Stand; Pfad-Umschreibung auf rechner.json bleibt. AC-5: `herdr-app check` für alle drei Mods in Testkopie ohne Fehler. AC-6 VERIFIED: openspec.dirigent 0 Treffer in bedienung.md. Leitstand-Dateien unverändert. Findings: F001 (LOW, gliedern wirft bei repoVon keine Funktion, vorbestehend), F002 (MEDIUM, installierte lagebild.js unter ~/.config/herdr-app/mods bleiben bis zum Neueinrichten liegen). Verdict Runde 1: VERIFIED.
**Implementierer:**
Code reference: core/herdr-app/openspec-projekte/modell.js:112
Code reference: core/herdr-app/openspec-cockpit/modell.js:229
Code reference: core/herdr-app/openspec-cockpit/main.js:169 F001 vorbestehend, einziger Aufrufer übergibt immer eine Funktion: keine Änderung. F002 gehört zu AC-7: Altdateien nach dem Neueinrichten selbst löschen und in /60-validate belegen.

### Runde 2
**Adversary:** (Bericht des implementation-validator, Runde 2, nur gegen Wegwerf-HOMEs) (1) `grep -rn lagebild core/herdr-app`: kein Treffer; alle relativen Imports zeigen nicht auf lagebild.js; nach Einrichten in frischem HOME liegt keine lagebild.js unter mods/; `herdr-app check` cockpit, projekte, tickets passed. (2) `--help` und `einrichten` der drei Skripte fehlerfrei gegen Wegwerf-HOME. (3) Alter Pfad `.openspec/dirigent/lagebild.json` ergibt `rechner.json` im selben Ordner (Nachbildung in Node, fünf Eingaben, plus Neueinrichten schrieb den neuen Wert in installation.json). F001/F002 angenommen, keine neuen Findings. Verdict Runde 2: VERIFIED. AC-7 hängt nur an Betriebsschritten (Neueinrichten, Altdateien löschen, shot).
**Implementierer:**
Code reference: core/herdr-app/openspec-projekte/main.js:34
Code reference: core/herdr-app/openspec-tickets/modell.js:57 Neueinrichten und Löschen der Altdateien folgt in /60-validate.

## Herkunft der Vorbedingungen

Keine Vorbedingungen mit Standardsprache; reine Entfernung von Code.

## Verdict

VERDICT: VERIFIED

## Geprüfte Dateien

- sha256:a23304b75c67d85360a984de80811f48eb89b6539adb7445a6ad39b6045d5a62  core/herdr-app/openspec-cockpit/main.js
- sha256:8c4b39a6f83fc2c00bd25a8b0df5606d96863996c30881d850dc1781d561e261  core/herdr-app/openspec-cockpit/modell.js
- sha256:9b933d508205fc65804c3246b8c46a72f01f965faca6c8a90f0ce17e9612992b  core/herdr-app/openspec-projekte/main.js
- sha256:e9708848b1e2ec375cb0fe4efcc0ae3c565528ebc37ea0dfe92f417b6f8c80fa  core/herdr-app/openspec-projekte/modell.js
- sha256:379f9c47430a23bb1e040f10b371974e4ed889b5f4443b33b4f1ce6a57f51332  core/herdr-app/openspec-tickets/modell.js

## Prüfbasis

- base: 1382779248424d0b4be5aa1c25375e5a1c0d40c3
- blob:eba381fa59a66c5806cd2a67aa10e313ed6ecdbb  core/herdr-app/openspec-cockpit/main.js
- blob:86f2d94ee421ba925ff00e58f289ca71debabc7d  core/herdr-app/openspec-cockpit/modell.js
- blob:3100e83ee47667a4af6b0bb07e92afc17cc148c1  core/herdr-app/openspec-projekte/main.js
- blob:1fd70ce64536b5592197a6d18db711e8b53ce1b0  core/herdr-app/openspec-projekte/modell.js
- blob:ed34ed5aa8bbe04038f49e823f649de409958348  core/herdr-app/openspec-tickets/modell.js
- fp:63aa2f5fa6a82acdb479cddba082d06a062b33671090c9c0ea5a7089e9e7c8af  core/herdr-app/openspec-cockpit/main.js
- fp:67aa5a6bd6eea1f7b0b52c7b90e1fa324ac4fd6552494f1fcbf21d9586be6fe2  core/herdr-app/openspec-cockpit/modell.js
- fp:d49cb3f95e04ef53effcae423db939925f3ecdcdad2191446fd650d378d3156e  core/herdr-app/openspec-projekte/main.js
- fp:9c2a5bc7e84a056ce7debd845683cf6d07b4675afd198021537b1b94a141a3a3  core/herdr-app/openspec-projekte/modell.js
- fp:4c31dbea62723fff9a6bf022145f2443ba0d4c5f54dbd6a09e0f771c3d12a958  core/herdr-app/openspec-tickets/modell.js
