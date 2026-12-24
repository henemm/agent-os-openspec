---
entity_id: dirigent_auslastung_server_ein_name
type: module
created: 2026-12-24
updated: 2026-12-24
status: draft
version: "1.1"
tags: [fast-track, cockpit]
---

# Cockpit: Der Hetzner-Server heißt überall „rennwienix“, nie „Server“ (#1532)

## Approval

- [ ] Approved

## Purpose

Im Cockpit steht derselbe Rechner unter zwei Namen („Server“ und „rennwienix“), von einem Mac aus sogar doppelt
in der Auslastung. PO 24.12.2026: Er heißt überall „rennwienix“, „denn Server gibt es viele“.
Ursache der Doppelung: `zusatz()` in `core/hooks/dirigent_auslastung.py` erkennt bekannte Rechner nur an Name
und Feld `ssh`; der Eintrag „Server“ hat auf dem Mac kein `ssh` und wird über `SERVER_ALIAS` gemessen.

## Source

- **File:** `core/hooks/dirigent_auslastung.py`
- **Identifier:** `zusatz`, `main`
- **File:** `core/herdr-app/openspec-cockpit/modell.js`
- **Identifier:** `rechnername`

## Scope

- **Affected Files:** `core/hooks/dirigent_auslastung.py`; in `core/herdr-app/openspec-cockpit/` die Dateien
  `modell.js`, `auslastung.js`, `gespraech.js`, `main.js`; dazu Tests und `changes/1532-server-ein-name.md`
- **Estimated Changes:** ~20 Zeilen App-Code

## Implementation Details

Nur die Anzeige ändert sich. Der Eintrag „Server“ in der Rechnerliste des Dirigenten bleibt als interner
Schlüssel bestehen (ein Umbenennen bräche Messung, Sitzungsstart und jede vorhandene `rechner.json`).

- `zusatz()`: als bekannt zählen zusätzlich `SERVER_ALIAS` (wenn es den Eintrag „Server“ gibt) und das Feld `hc`.
- `main()`: der Schlüssel „Server“ erscheint in der Ausgabe (`rechner`, `eigener`) als „rennwienix“.
- `modell.js`: eine Funktion bildet „Server“ auf „rennwienix“ ab; `rechnername()` (Sitzungen, Tickets) nutzt sie.
- `gespraech.js`: der Rechnername eines noch nicht laufenden Leitstands geht durch dieselbe Funktion.
- `auslastung.js`: feste Reihenfolge (#1370) iMac, MacBook Pro, rennwienix. `main.js`: Server-Symbol für „rennwienix“.

## Expected Behavior

- **Input:** Rechnerliste, `hc machine ls --json`, Sitzungen
- **Output:** je Rechner genau ein Eintrag; im Cockpit steht „rennwienix“, nirgends „Server“ als Rechnername
- **Side effects:** keine; Messung und Sitzungsstart des Dirigenten bleiben unverändert

## Known Limitations

- Nur das Cockpit ist umgestellt; Meldungen des Dirigenten außerhalb des Cockpits nennen den Schlüssel weiter.

## Definition of Done

Fertig ist diese Änderung, wenn:

- [ ] AC-1 bis AC-6 sind durch automatische Tests belegt
- [ ] Ein Bild der laufenden Cockpit-Ansicht auf dem MacBook Pro (AC-7) liegt als Kommentar im Issue
- [ ] Keine bestehende Funktion ist dabei kaputtgegangen (Regressionslauf grün)

## Acceptance Criteria

- **AC-1:** Given eine Rechnerliste, in der „Server“ kein `ssh` hat / When `hc` zusätzlich „rennwienix“ meldet / Then steht genau ein Eintrag „rennwienix“ in der Auslastung und keiner „Server“; debian-ha bleibt
  - Test: `tests/test_dirigent_auslastung_1370.py::test_1532_server_ohne_ssh_nicht_doppelt`
- **AC-2:** Given ein Eintrag mit abweichendem hc-Namen im Feld `hc` / When `hc` diesen Namen meldet / Then erscheint der Rechner nicht ein zweites Mal
  - Test: `tests/test_dirigent_auslastung_1370.py::test_1532_hc_name_gilt_als_bekannt`
- **AC-3:** Given der Dirigent läuft auf dem Server selbst / When die Auslastung ausgegeben wird / Then heißt auch der eigene Rechner „rennwienix“
  - Test: `tests/test_dirigent_auslastung_1370.py::test_1532_eigener_heisst_rennwienix`
- **AC-4:** Given eine Sitzung des Rechners „rennwienix“ und ein Eintrag „Server“ / When das Cockpit Sitzungen und Tickets aufbaut / Then heißt ihr Rechner dort „rennwienix“
  - Test: `tests/test_herdr_app_cockpit_1262.py::test_1532_sitzung_und_ticket_heissen_rennwienix`
- **AC-5:** Given ein noch nicht laufender Leitstand mit Ort „Server“ / When das Cockpit ihn als Empfänger anbietet / Then nennt es den Rechner „rennwienix“
  - Test: `tests/test_herdr_app_cockpit_1262.py::test_1532_startbarer_leitstand_nennt_rennwienix`
- **AC-6:** Given Messwerte für iMac, rennwienix, MacBook Pro und weitere / When die Zeilen gebildet werden / Then stehen sie in der Reihenfolge iMac, MacBook Pro, rennwienix, übrige
  - Test: `tests/test_herdr_app_cockpit_1370.py` (Reihenfolge-Test)
- **AC-7 (nachgelagert):** Given die ausgelieferte Version ist auf dem MacBook Pro eingeschaltet / When die laufende Cockpit-Ansicht aufgenommen wird / Then steht „rennwienix“ je Liste einmal darin und nie „Server“ als Rechnername
  - Test: Bildbeleg per `herdr-app shot` im Issue (nach der Auslieferung, kein zweites Testfenster)

## Test Plan

- `pytest tests/test_dirigent_auslastung_1370.py tests/test_herdr_app_cockpit_*.py tests/test_cockpit_*.py`
- Bildbeleg der laufenden Cockpit-Ansicht als Kommentar im Issue

## Architektur-Entscheidung (ADR)

- **ADR-Nr.:** keine
- **Rationale:** Reine Anzeige-Zuordnung; der interne Schlüssel „Server“ bleibt, damit nichts bricht.

## Changelog

- 2026-12-24: Initial spec created
- 2026-12-24: PO-Korrektur: Anzeigename „rennwienix“ statt „Server“
