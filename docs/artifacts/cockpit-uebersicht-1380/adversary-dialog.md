# Adversary Dialog — cockpit-uebersicht-1380
Spec: docs/specs/fast/uebersicht-themen-1380.md
Datum: 2026-12-22

## Checkliste
- [x] **AC-1:** Umschalter nur Cockpit/Klassisch/Backlog (⌘1–⌘3), alte Ansicht fällt auf Cockpit.
- [x] **AC-2:** Ohne Themen kein Block, keine Überschrift.
- [x] **AC-3:** Block „Mit dir zu klären“, alle Möglichkeiten gleich gezeichnet, Empfehlung nur als Wort samt Grund.
- [x] **AC-4:** „Nachfragen“ stellt Eingabefeld mit Marke; Wahl nur per Klick.
- [x] **AC-5:** „Für dich entschieden“ (≤ 7 Tage, ≤ 5, neueste zuerst), „Anders machen“ ohne Marke.
- [x] **AC-6:** Lesen höchstens alle 15 s, nie für nicht erreichbare Rechner, letzter guter Stand bleibt.
- [x] **AC-7:** „Antworten“ führt in die Übersicht oder öffnet die Sitzung in Klassisch.
- [x] **AC-8:** Kein Weg mehr auf „entscheidungen“.

## Dialog

### Runde 1
**Adversary:** Prüfung aller Punkte gegen den Code.

Confirmation: AC-1
Code reference: core/herdr-app/openspec-cockpit/main.js:24
- (ANSICHTEN, kein Zähler); main.js:47 (stand() fällt auf cockpit). CONFIRMED.
Confirmation: AC-2
Code reference: core/herdr-app/openspec-cockpit/leiste.js:101
- (themenBloecke, ohne Themen leer). CONFIRMED.
Confirmation: AC-3
Code reference: core/herdr-app/openspec-cockpit/themen.js:4
- (STIL "rahmen" für alle); themen.js:23 (zusatz nur bei Empfehlung). CONFIRMED.
Confirmation: AC-4
Code reference: core/herdr-app/openspec-cockpit/main.js:836
- (feldStellen, vorbelegen, genau einmal je `um`). CONFIRMED.
Confirmation: AC-5
Code reference: core/herdr-app/openspec-cockpit/themen.js:14
- (7 Tage, 5, neueste zuerst). CONFIRMED.
Confirmation: AC-6
Code reference: core/herdr-app/openspec-cockpit/themen.js:38
- (lesenGate, lesen); main.js:812 (themenLaden). Mehrzeiliges THEMEN_LESEN per `hc exec` lokal und `--on` (anderer eigener Rechner) ausgeführt, sauber. CONFIRMED.
Confirmation: AC-7
Code reference: core/herdr-app/openspec-cockpit/main.js:803
- (zurFrage, Fallback nie leer). CONFIRMED.
Confirmation: AC-8
Code reference: scripts/herdr_app_cockpit.py:26
- (TASTEN cmd-1..3). CONFIRMED.

Finding F001 (LOW, edge_case): 
Code reference: themen.js:26
- — ohne `empfehlung` und ohne `id` bekämen alle Möglichkeiten „Empfehlung“ (undefined === undefined). Das Werkzeug scripts/entscheidung.py:78,84 erzwingt beides; nur bei handgeschriebener Datei.
Finding F002 (LOW, edge_case): 
Code reference: themen.js:24
- — `abgelegt:null` wird 0 und das Thema erscheint „seit 1970“.

**Implementierer:** F001/F002 betreffen nur beschädigte oder handgeschriebene Dateien; als Folge-Härtung im Issue vermerkt, kein Blocker.

### Runde 2
**Adversary:** Zustandsübergänge und Nebenläufigkeit.

Finding F003 (LOW, edge_case): 
Code reference: main.js:843
- — ein getippter Entwurf wird durch eine Vorbelegung ersetzt; bei laufender Zustellung steht die Wahl stumm im Feld. Der Klick ist eine ausdrückliche Handlung.
Finding F004 (LOW, anti_pattern): 
Code reference: main.js:836
- — Meldung „Leitstand läuft gerade nicht“ erscheint nur in der Leiste, nicht am Themenblock.

**Implementierer:** Beide vertretbar, als Folgepunkte im Issue; Verhalten von Möglichkeit-Klick ersetzt Entwurf entspricht #1257.

## Herkunft der Vorbedingungen

Kein Sprachprofil konfiguriert; nicht anwendbar.

## Verdict
**VERIFIED**

Begründung: 8/8 AC bewiesen, 105 gezielte Tests grün, Findings F001–F004 LOW, nicht blockierend.

## Geprüfte Dateien

- sha256:a6a1362a95892937cb9a62ff56f2d7dc05fb67850fcbd9e1c42169921cedde93  core/herdr-app/openspec-cockpit/leiste.js
- sha256:89772100cb9e26f2c851bd36e5de657ffdbe346b94c7e346402034b88b7e8b27  core/herdr-app/openspec-cockpit/main.js
- sha256:ca3d6773a34788f93272b284f6da145d057cc55db732a8b0dd7954c035528070  core/herdr-app/openspec-cockpit/themen.js
- sha256:8fd6c7d9e7fa325a70cc45e9712994c4a7747266100282350dbea79f6d2e5ace  scripts/herdr_app_cockpit.py

## Prüfbasis

- base: 452c6094d20e68850cb84b24a8c6ea15e99328b6
- blob:62c479b83b8413075d613b005f28edb0ba8e22b2  core/herdr-app/openspec-cockpit/leiste.js
- blob:33ab09e021f92a4f1cdd2babc038421bc20019c0  core/herdr-app/openspec-cockpit/main.js
- blob:b27be00bb560f2226e0f67d36994b2db76d77acc  core/herdr-app/openspec-cockpit/themen.js
- blob:d34fb288f5de71d4f6c4ae6a7d16793bad01643c  scripts/herdr_app_cockpit.py
- fp:2d94eefea04b8909616e58deeaa49a3c6fc1a870923be88e741706a6f72069de  core/herdr-app/openspec-cockpit/leiste.js
- fp:c9256f8ff46920bb13f88b640ed97b0830f0b917b959f8e35c73c912c3541dbf  core/herdr-app/openspec-cockpit/main.js
- fp:d1589e9fa9199428fcd7e7cee708c83124f352c44081ded1c01dfc38ddf1ff8e  core/herdr-app/openspec-cockpit/themen.js
- fp:fe2b23ceacece89d729add91c4334a4db1a1298c4d856ec34907a823f1c88d52  scripts/herdr_app_cockpit.py
