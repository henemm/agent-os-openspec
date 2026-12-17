# Adversary Dialog — feat-1118-herdr-app-lagebild
Spec: docs/specs/modules/herdr-app-lagebild.md
Datum: 2026-12-17

## Checkliste
- [x] Input: Datei, Karten, Fokus, Einstellung `dirigent`, Option `--dirigent`
- [x] Output: Karten, Zeile „weitere Sitzungen“, Abschnitt; Feld und Datei stimmen überein
- [x] Side effects: Mod liest nur, nur das Skript schreibt installation.json
- [x] AC-1
- [x] AC-2
- [x] AC-3
- [x] AC-4
- [x] AC-5
- [x] AC-6
- [x] AC-7
- [x] AC-8
- [x] AC-9
- [x] AC-10
- [x] AC-11
- [x] AC-12
- [x] AC-13

## Dialog

### Runde 1
**Adversary:** Testlauf beider Ticket-Spalten-Dateien: 40 passed, 0 failed, 0 übersprungen (inklusive `herdr-app check`). `herdr-app check` führt `lagezeile` und `weitere` ohne Daten nie aus. In einer Kopie im Scratchpad wurden beide mit festen Daten in `render` eingehängt (alle vier Symbole, Meldungen, `blass`, `kein`, `ausfall`): check bestanden. Gegenprobe mit erfundener Methode in `lagezeile`: check schlägt fehl. Layout und Klick sind damit nicht geprüft. Außerdem geprüft: Ladelogik, Umbau in `modell.js` (`gruppen` unverändert), Kartenfilter, Phasenschlüssel und Repo-Name des Dienstes. Die Datei mit dem echten Dienstcode erzeugt (angemeldetes, nie ermitteltes Epic mit `zeitpunkt: null`): das Feld zeigte "Ausfall, Stand 01:00", `dirigent.py lage` "Stand ?" (F001, HIGH). `zustand` "constructor" oder "toString" ließ die Darstellung abbrechen (F002, LOW). Ergebnis: BROKEN.

**Implementierer:** F001 und F002 behoben: `uhr` gibt ohne Zahl "?" zurück, Tabellenzugriffe laufen über `Object.hasOwn`, neuer Test.

### Runde 2
**Adversary:** Diff gelesen, Testlauf: 41 passed, 0 failed, 0 übersprungen. Dieselbe vom Dienst erzeugte Datei ergibt jetzt "Ausfall, Stand ?". `zeitpunkt` fehlend, null oder Text ergibt "?", eine Zahl ergibt die Uhrzeit. `constructor`, `toString`, `__proto__`, `hasOwnProperty`, `valueOf`, null und fehlender Zustand brechen nichts ab, erscheinen unverändert und mit Symbol "wartet". `wartet` und `wartet_auf_po` verhalten sich wie vorher. `main.js` und `modell.js` sind unverändert.

**Implementierer:** keine weitere Änderung nötig.

## Findings

Aus Runde 1, beide in Runde 2 als behoben nachgewiesen. Keine offenen Befunde.
- F001 (HIGH, erfundene Ausfall-Uhrzeit): behoben, Nachweis bei AC-5.
- F002 (LOW, Zustand wie Objektschlüssel): behoben, Nachweis bei AC-4.

## Confirmations

Confirmation:
  AC: AC-1
  Code reference: core/herdr-app/openspec-tickets/lagebild.js:44
  Evidence: `epicVon`: Epic selbst, dann offene Zeile, dann erstes; `bezugVon` (Zeile 38) nimmt Label, sonst "#N". Test grün.
  Status: CONFIRMED

Confirmation:
  AC: AC-2
  Code reference: core/herdr-app/openspec-tickets/lagebild.js:88
  Evidence: `kein` nur bei gezeigtem Stand ohne Treffer; `teile` gibt ohne Epic alle Gruppen zurück.
  Status: CONFIRMED

Confirmation:
  AC: AC-3
  Code reference: core/herdr-app/openspec-tickets/modell.js:66
  Evidence: Ein- und Mehrzahl, keine Zeile ohne Rest; Umschalten in main.js:84. Test grün, der Klick selbst nur im Code geprüft.
  Status: CONFIRMED

Confirmation:
  AC: AC-4
  Code reference: core/herdr-app/openspec-tickets/lagebild.js:60
  Evidence: Texte aller Zustände und neun Phasennamen; unbekannte Zustände und Phasen auch bei Namen wie `constructor` korrekt. Tests grün.
  Status: CONFIRMED

Confirmation:
  AC: AC-5
  Code reference: core/herdr-app/openspec-tickets/lagebild.js:100
  Evidence: Reihenfolge und "N fertig" per Test; Ausfall-Uhrzeit ohne Zahl ist "?" (lagebild.js:17).
  Status: CONFIRMED

Confirmation:
  AC: AC-6
  Code reference: core/herdr-app/openspec-tickets/lagebild.js:88
  Evidence: Meldungen und Schwellen 360 s und 900 s; Test an 5:59, 6:00, 14:59, 15:00.
  Status: CONFIRMED

Confirmation:
  AC: AC-7
  Code reference: core/herdr-app/openspec-tickets/lagebild.js:118
  Evidence: `antwort` behält bei Ablehnung die Daten und verwirft sie bei fehlender oder unlesbarer Datei.
  Status: CONFIRMED

Confirmation:
  AC: AC-8
  Code reference: core/herdr-app/openspec-tickets/main.js:20
  Evidence: `takt` mit Sichtbarkeit und `checking()`, Marke gegen verspätete Antworten. Der Zeitablauf greift beim nächsten sichtbaren Takt.
  Status: CONFIRMED

Confirmation:
  AC: AC-9
  Code reference: core/herdr-app/openspec-tickets/lagebild.js:13
  Evidence: Filter auf Objekte für Vorhaben und Zeilen; Test grün.
  Status: CONFIRMED

Confirmation:
  AC: AC-10
  Code reference: scripts/herdr_app_leiste.py:101
  Evidence: Option, sonst früherer Wert, sonst `rechner: null`; lagebild.js wird mitkopiert. Test grün.
  Status: CONFIRMED

Confirmation:
  AC: AC-11
  Code reference: core/herdr-app/openspec-tickets/modell.js:58
  Evidence: Helfer zählen zur Elternsitzung; die zuletzt fokussierte gilt nur, solange ihre Karte existiert. Test grün.
  Status: CONFIRMED

Confirmation:
  AC: AC-12
  Code reference: core/herdr-app/openspec-tickets/main.js:1
  Evidence: Keine verbotenen Aufrufe, `herdr-app check` grün (nicht übersprungen).
  Status: CONFIRMED

Confirmation:
  AC: AC-13
  Code reference: core/herdr-app/openspec-tickets/lagebild.js:98
  Evidence: Offene Zeilen und Fertig-Zahl aus denselben Zeilen, Kopfuhrzeit aus `daten.zeitpunkt`; Test gegen `dirigent.py lage --json` grün.
  Status: CONFIRMED

## Offen nach der Gegenprüfung (keine Befunde)
- Laufzeitbeleg in der echten App und die Prüfung, ob `readTextFile` mit relativem Pfad am fernen Rechner im Benutzerordner landet (Definition of Done).
- `--dirigent ""` behält den früheren Wert; zurück auf den eigenen Rechner geht nur über `entfernen` und `einrichten`. Die Spec verlangt nichts anderes.

## Herkunft der Vorbedingungen

kein Sprachprofil konfiguriert (`precondition_origins.default_lang`)

## Verdict

VERDICT: VERIFIED
Tests: 41 passed, 0 failed, 0 übersprungen (test_herdr_app_lagebild_1118.py und test_herdr_app_ticketspalte_1117.py)
Edge cases: geprüft, keiner offen
Regressions: keine in den geprüften Dateien
Checklist: 16/16 Punkte belegt

## Geprüfte Dateien

- sha256:f7b64c55b1ea21d9eeb06977f8382fa188d5679693bb1ff01cf56e64e0d2150a  core/herdr-app/openspec-tickets/lagebild.js
- sha256:85e50f30ec96cb3c72916c82fce8f32afc667d63817754c972678501937e4558  core/herdr-app/openspec-tickets/main.js
- sha256:aa105f19b0d1154b1545c57399f31c73fc156d866e8a6ca53ef6942880e1d0e0  core/herdr-app/openspec-tickets/modell.js
- sha256:51e6efa339f64d65064605ab5909d01250f9484f5431fcc856c4a042ca99917b  scripts/herdr_app_leiste.py

## Prüfbasis

- base: e2f821c1cce6c95ad57becc584d3f97296d91fb7
- blob:4364704d13f094f0300d9eb8dad242daa11b7d22  core/herdr-app/openspec-tickets/lagebild.js
- blob:60087ee7e8d035764d58e8b6631a2db1bc7ae030  core/herdr-app/openspec-tickets/main.js
- blob:07fedaa9affebd757f2f2dfe9c70e349ad2c6e85  core/herdr-app/openspec-tickets/modell.js
- blob:d1a87022f75790e518c0f8ad61e0f8a0718f5be4  scripts/herdr_app_leiste.py
- fp:f83bae3bb09951b537506198248492c79af953fcdfdb731b3bd6127781fc3720  core/herdr-app/openspec-tickets/lagebild.js
- fp:bbf8c0c3fe71af508ba225fdc4dff09fa6bc320a472e59d15f75e35196c537d5  core/herdr-app/openspec-tickets/main.js
- fp:0351109c4515f6f6a48782ab019712e11ca98b8bb33c7c11fd35f6f475d891e3  core/herdr-app/openspec-tickets/modell.js
- fp:15df5e0d69f0de2f3d0013a723384ddd244d69524f91dea3534be1b78adc1923  scripts/herdr_app_leiste.py
