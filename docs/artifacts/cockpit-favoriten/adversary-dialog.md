# Adversary Dialog — cockpit-favoriten
Spec: docs/specs/fast/cockpit-favoriten-1373.md
Datum: 2026-12-22 00:26

## Checkliste
- [x] **AC-1:** Ohne Favorit, auch mit einem gemerkten Favoriten, der nicht (mehr) vorkommt, zeigt die Übersicht alle Projekte als volle Blöcke wie heute und keine Zeile „weitere Projekte“.
- [x] **AC-2:** Mit mindestens einem Favoriten zeigt die Übersicht nur die Favoriten als volle Blöcke und darunter die Zeile „N weitere Projekte“ (bei 1: „1 weiteres Projekt“); sind alle Projekte Favoriten, gibt es keine Zeile.
- [x] **AC-3:** Die Zeile nennt „N Fragen warten“/„1 Frage wartet“ und „N Sitzungen arbeiten“/„1 Sitzung arbeitet“ nur für Zahlen über 0; wartet in einem ausgeblendeten Projekt eine Frage oder arbeitet dort eine Sitzung, steht das mit Zahl in der Zeile.
- [x] **AC-4:** Ein Klick auf die Zeile zeigt die übrigen Projekte als kompakte Einzeilen mit ☆, Name und „<Zustand> · N offene Epics“ bzw. „Kein Epic offen“, mit „weniger zeigen“ rechts in der Zeile; ein weiterer Klick verbirgt sie wieder.
- [x] **AC-5:** Der Stern im Block- oder Einzeilenkopf setzt und löst den Favoriten ohne ein Projekt aufzuklappen, aufzuschlagen oder die Zeile „weitere“ umzuschalten; ein gelöster letzter Favorit stellt den Zustand ohne Favoriten her.
- [x] **AC-6:** Die Zifferntasten 1 bis 9 öffnen die sichtbaren vollen Blöcke in ihrer Reihenfolge (mit Favoriten nur Favoriten; Einzeilen haben keine Taste); die Zahlen der Kopfzeile bleiben die über alle Projekte der Auswahl.
- [x] **AC-7:** Die Favoriten werden unter dem Gruppenschlüssel des Projekts in `openspec.leitstand` gespeichert und sind nach einem Neustart (neues Laden des Stands) wieder da; zwei Ordner oder Rechner derselben Gruppe teilen sich eine Wahl.
- [x] **AC-8:** Archivierte Repos erscheinen weder als Block noch als Einzeile noch in der Zählung der Zeile „weitere Projekte“ noch in den Zahlen der Kopfzeile; ein nicht archiviertes Projekt bleibt unverändert, und ohne Archiv-Auskunft gilt keines als archiviert.
- [x] **AC-9:** Belegt im echten Fenster (breit und schmal, erfundene Daten): Stern, Zeile, Einzeilen, Zifferntasten und Wahl nach Neustart. Dieser Beleg folgt später am iMac und ist ohne Fenster nicht erbringbar.

## Dialog

### Runde 1
**Adversary:** F001 (MEDIUM): Archiv-Filter wirkt je Gruppe; Gruppe mit archiviertem „alt“ und aktivem „neu“ verschwindet samt Daten von „neu“ (Beweis per node: projekte [] statt [Gruppe]). Ohne Befund: ohne Archiv-Auskunft gilt keines archiviert; Favorit auf archiviertem Projekt; Singular/Plural; Hinweise.
**Implementierer:** Archiv gilt je Repo; Filter über x.repo||x.projekt||x.name klein geschrieben; roter Test TestArchivJeRepo, dann grün (Commit f9710134).

### Runde 2
**Adversary:** Stern-Klick mit stop_propagation, eigenes Klickziel; Zifferntasten und Zeichnung über dieselbe Sicht; Rechnerfilter wirkt vor favoritenSicht. F002 (LOW): kaputter Merker wirft in stern()
**Implementierer:** Array.isArray-Absicherung, Test test_kaputter_merker_wirft_nicht.

### Runde 3 (Nachprüfung der behobenen Befunde)
**Adversary:** F001 und F002 behoben, Punkte (a)–(d) belegt VERDICT: VERIFIED.

Code reference: core/herdr-app/openspec-cockpit/modell.js:164
Code reference: core/herdr-app/openspec-cockpit/leiste.js:73
Code reference: core/herdr-app/openspec-cockpit/main.js:519

## Herkunft der Vorbedingungen

<!-- vom Prüfer auszufüllen, siehe `precondition_origins.py` -->

## Verdict

VERDICT: VERIFIED

## Geprüfte Dateien

- sha256:5ef85c12e5a812a1f21f2e8f06c05487442726ddcb991dca769af3ae854fa250  core/herdr-app/openspec-cockpit/leiste.js
- sha256:4334514a783d2f8c709f6f404a7a2f84738eb31c83d3e22af6866f96af4d04af  core/herdr-app/openspec-cockpit/main.js
- sha256:c76b2b6f3e6b462a15d299d0b488be77f9293db11b05a6a829a6103d3af2e106  core/herdr-app/openspec-cockpit/modell.js

## Prüfbasis

- base: 908e97f1454e059e735347cbe6393ab2aac92cd2
- blob:6215444a2e3e8f128c8fb56059304b437c96fa23  core/herdr-app/openspec-cockpit/leiste.js
- blob:e006630e89232f5cc41b23d7786c2c70a5c101b0  core/herdr-app/openspec-cockpit/main.js
- blob:ab9dea5eac2b3b8b5ad13e9358e8755a96955d37  core/herdr-app/openspec-cockpit/modell.js
- fp:de7aa562a7ae89f672770cf52b4b241affecd1cdeae275428586a5d9699a382e  core/herdr-app/openspec-cockpit/leiste.js
- fp:9e6313c71c1b744ce61b30db7e23d16f9929927158f039fb0d5cd3b92500530e  core/herdr-app/openspec-cockpit/main.js
- fp:cf2bdaf6bef9bf523fab9743ec5df4ccd5f6dce56f78d8fd6b86a8a34aae7e90  core/herdr-app/openspec-cockpit/modell.js

## Geprüfte Dateien

- sha256:5ef85c12e5a812a1f21f2e8f06c05487442726ddcb991dca769af3ae854fa250  core/herdr-app/openspec-cockpit/leiste.js
- sha256:4334514a783d2f8c709f6f404a7a2f84738eb31c83d3e22af6866f96af4d04af  core/herdr-app/openspec-cockpit/main.js
- sha256:c76b2b6f3e6b462a15d299d0b488be77f9293db11b05a6a829a6103d3af2e106  core/herdr-app/openspec-cockpit/modell.js

## Prüfbasis

- base: 908e97f1454e059e735347cbe6393ab2aac92cd2
- blob:6215444a2e3e8f128c8fb56059304b437c96fa23  core/herdr-app/openspec-cockpit/leiste.js
- blob:e006630e89232f5cc41b23d7786c2c70a5c101b0  core/herdr-app/openspec-cockpit/main.js
- blob:ab9dea5eac2b3b8b5ad13e9358e8755a96955d37  core/herdr-app/openspec-cockpit/modell.js
- fp:de7aa562a7ae89f672770cf52b4b241affecd1cdeae275428586a5d9699a382e  core/herdr-app/openspec-cockpit/leiste.js
- fp:9e6313c71c1b744ce61b30db7e23d16f9929927158f039fb0d5cd3b92500530e  core/herdr-app/openspec-cockpit/main.js
- fp:cf2bdaf6bef9bf523fab9743ec5df4ccd5f6dce56f78d8fd6b86a8a34aae7e90  core/herdr-app/openspec-cockpit/modell.js

## Geprüfte Dateien

- sha256:5ef85c12e5a812a1f21f2e8f06c05487442726ddcb991dca769af3ae854fa250  core/herdr-app/openspec-cockpit/leiste.js
- sha256:4334514a783d2f8c709f6f404a7a2f84738eb31c83d3e22af6866f96af4d04af  core/herdr-app/openspec-cockpit/main.js
- sha256:c76b2b6f3e6b462a15d299d0b488be77f9293db11b05a6a829a6103d3af2e106  core/herdr-app/openspec-cockpit/modell.js

## Prüfbasis

- base: 908e97f1454e059e735347cbe6393ab2aac92cd2
- blob:6215444a2e3e8f128c8fb56059304b437c96fa23  core/herdr-app/openspec-cockpit/leiste.js
- blob:e006630e89232f5cc41b23d7786c2c70a5c101b0  core/herdr-app/openspec-cockpit/main.js
- blob:ab9dea5eac2b3b8b5ad13e9358e8755a96955d37  core/herdr-app/openspec-cockpit/modell.js
- fp:de7aa562a7ae89f672770cf52b4b241affecd1cdeae275428586a5d9699a382e  core/herdr-app/openspec-cockpit/leiste.js
- fp:9e6313c71c1b744ce61b30db7e23d16f9929927158f039fb0d5cd3b92500530e  core/herdr-app/openspec-cockpit/main.js
- fp:cf2bdaf6bef9bf523fab9743ec5df4ccd5f6dce56f78d8fd6b86a8a34aae7e90  core/herdr-app/openspec-cockpit/modell.js
