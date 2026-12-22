# Adversary Dialog — fix-1480-cockpit-entscheidungen
Spec: docs/specs/fast/fix-1480-cockpit-entscheidungen.md
Datum: 2026-12-22 22:39

## Checkliste
- [x] **AC-1:** Leitstand mit „❗ Du: Tippe „approved“ in die Arbeitssitzung zu #77 …“, daneben eine arbeitende Sitzung mit Ticket 77 → keine Karte. Ohne diese Sitzung → eine Karte (Frage nicht verloren).
- [x] **AC-2:** Ruhende Sitzung, Bildschirm „❗ Du: approved“ gefolgt vom Block-Satz, Label `turn=du` → keine Karte; mit der Eingabe `❯ approved` zwischen Fußzeile und Block-Satz ebenfalls keine.
- [x] **AC-3:** Ruhende Sitzung mit „⏳ Warte auf GO vom Leitstand“, danach zweimal `❯ /reload-plugins --force` mit `⎿ Reloaded …`, Label `turn=du`, `next=approved` → keine Karte. Ist die Zeile davor „❗ Du: approved“ → eine Karte.
- [x] **AC-4:** Eine Eingabe `❯ /50-implement #5` mit Antwort der Sitzung zählt weiter als Eingabe (Fußzeile davor gilt nicht).
- [x] **AC-5:** Nachbild der sechs Fälle aus dem Issue (erfundene Daten) ergibt zusammen genau die wirklich offenen Fragen; die bestehenden Cockpit-Tests bleiben grün.
- [x] **AC-6:** Auf dem MacBook Pro ist die neue Version eingerichtet; derselbe Nachstell-Lauf gegen den echten Zustand zeigt keine Karte des iMac-Leitstands mehr.

## Dialog

### Klarstellungen
K1 (Tech-Lead zu R1): "gehört einer anderen Sitzung" = Sitzung desselben Projekts (projekt oder repo gleich, leer/"Ohne Projekt" nie gleich) mit diesem Ticket, die arbeitet, blockiert ist oder selbst eine Karte im Stapel hat.

### Runde 1
**Adversary:** Runde 2 nach BROKEN (F001). Proben im Scratchpad wiederholt: anderes Projekt blendet nicht aus; leeres und "Ohne Projekt" blenden nicht aus; gleiches repo bei anderem projekt blendet aus; arbeitende Sitzung blendet aus; blockierte Sitzung: Leitstandkarte weg, eigene Karte der Sitzung da; zwei Tickets, eines ohne Sitzung: Karte bleibt; Gegenstück ist selbst Leitstand: Karte bleibt; ruhende fertige Sitzung ohne Karte: Karte bleibt. Alle 6 neuen Proben wie erwartet (die Erwartung zu blocked war falsch, Verhalten korrekt). Suite: 264 passed.
**Implementierer:** n/a

F001 behoben. Keine Befunde.

### Runde 2
**Adversary:** git diff gelesen: nur entscheidungen.js geändert, fusszeile()/verwiesen()/stapel(); Regression-Check: verwiesen() greift nur bei Leitstand ohne Label/Dialog/openspec-blocked und mit Tickets; normale Sitzungen und abgelegte Fragen unberührt. Grenzfall: Arbeitssitzung, deren Karte per weg beantwortet ist, zählt über `alle` weiter als "hat Karte"; vertretbar (Leitstand-Verweis dann überholt), LOW, nicht blockierend.
**Implementierer:** n/a

Confirmation:
  AC: AC-1
  Code reference: core/herdr-app/openspec-cockpit/entscheidungen.js:155
  Evidence: verwiesen() prüft Projekt/repo (gleichesProjekt) und Zustand (aktiv); Tests und Proben grün.
  Status: CONFIRMED

Confirmation:
  AC: AC-2
  Code reference: core/herdr-app/openspec-cockpit/entscheidungen.js:30
  Evidence: ANGENOMMEN nach letzter "❗ Du" liefert du:false; Test test_block_satz_* grün.
  Status: CONFIRMED

Confirmation:
  AC: AC-3
  Code reference: core/herdr-app/openspec-cockpit/entscheidungen.js:27
  Evidence: kurzbefehl() überspringt "❯ /" mit folgender "⎿"-Zeile; Test grün.
  Status: CONFIRMED

Confirmation:
  AC: AC-4
  Code reference: core/herdr-app/openspec-cockpit/entscheidungen.js:27
  Evidence: Skill-Aufruf mit Antwort ohne "⎿" bleibt Eingabe; test_skill_aufruf_mit_antwort_zaehlt_als_eingabe grün.
  Status: CONFIRMED

Confirmation:
  AC: AC-5
  Code reference: core/herdr-app/openspec-cockpit/entscheidungen.js:168
  Evidence: stapel() filtert verwiesen(); Nachbild-Test und 264 Cockpit-Tests grün.
  Status: CONFIRMED

AC-6: nach Release, nicht bewertet.


## Herkunft der Vorbedingungen

kein Sprachprofil konfiguriert (`precondition_origins.default_lang`)

## Verdict

VERDICT: VERIFIED
Tests: 264 passed, 0 failed, 0 übersprungen. AC-6 nach Release offen.

## Geprüfte Dateien

- sha256:ac6e22e1b59ffd42127a0b400fa42440d8de2770b7e04adaa9e72b833645e98b  core/herdr-app/openspec-cockpit/entscheidungen.js

## Prüfbasis

- base: 85313c6ec4877aee4d155e362cd5619e7e44e808
- blob:122c9cb7f0568f357614fc71b28a4acf9a32721c  core/herdr-app/openspec-cockpit/entscheidungen.js
- fp:7f8f5ad6a076ac5acfab1c9cbeb3aa29a2c05a10e25d033455b8c97aee0e3d1d  core/herdr-app/openspec-cockpit/entscheidungen.js

## Geprüfte Dateien

- sha256:ac6e22e1b59ffd42127a0b400fa42440d8de2770b7e04adaa9e72b833645e98b  core/herdr-app/openspec-cockpit/entscheidungen.js

## Prüfbasis

- base: 85313c6ec4877aee4d155e362cd5619e7e44e808
- blob:122c9cb7f0568f357614fc71b28a4acf9a32721c  core/herdr-app/openspec-cockpit/entscheidungen.js
- fp:7f8f5ad6a076ac5acfab1c9cbeb3aa29a2c05a10e25d033455b8c97aee0e3d1d  core/herdr-app/openspec-cockpit/entscheidungen.js

## Geprüfte Dateien

- sha256:ac6e22e1b59ffd42127a0b400fa42440d8de2770b7e04adaa9e72b833645e98b  core/herdr-app/openspec-cockpit/entscheidungen.js

## Prüfbasis

- base: 85313c6ec4877aee4d155e362cd5619e7e44e808
- blob:122c9cb7f0568f357614fc71b28a4acf9a32721c  core/herdr-app/openspec-cockpit/entscheidungen.js
- fp:7f8f5ad6a076ac5acfab1c9cbeb3aa29a2c05a10e25d033455b8c97aee0e3d1d  core/herdr-app/openspec-cockpit/entscheidungen.js
