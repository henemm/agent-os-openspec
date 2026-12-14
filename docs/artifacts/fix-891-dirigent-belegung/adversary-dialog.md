# Adversary Dialog — fix-891-dirigent-belegung
Spec: docs/specs/fast/dirigent-belegung-891.md
Datum: 2026-12-14 08:10

## Checkliste
- [x] **AC-1:** Eine Sitzung der eigenen Pane (`HERDR_PANE_ID`) auf dem lokalen Rechner taucht in `_ist` nicht auf und belegt keinen Platz; fremde Panes und gleiche Pane-Kennung auf anderem Rechner bleiben erhalten.
- [x] **AC-2:** `phase_schluessel` liefert für „8 abgeschlossen“, „8/8“ und „phase8_complete“ `phase8_complete`, für „8/8 SHIP“ weiterhin `None`.
- [x] **AC-3:** Eine Sitzung in `phase8_complete` belegt in `_freie_rechner` keinen Platz, hält aber ihre Issue-Nummer belegt (kein Start desselben Issues).
- [x] **AC-4:** Für eine Phase-8-Sitzung entsteht höchstens die Aktion `schliessen` (bei geschlossenem Issue), nie `melden_wartet`, `melden_steht` oder `melden_haenger`.
- [x] **AC-5:** `dirigent_uebernehmen(None, …)` mit Projektwurzel ohne `.git` und mit `.claude-plugin/plugin.json` schreibt keine Datei und gibt False zurück; in einem normalen Projekt arbeitet sie unverändert.

## Dialog

### Runde 1
**Adversary:** Probeaufrufe: phase_schluessel("8/8")/"8 abgeschlossen"/"phase8_complete"/" 8/8 " -> phase8_complete; "8/8 SHIP", "8/8 ship" -> None; "Phase8_complete" -> None (Gross-Schreibung, harmlos, herdr liefert klein). Phase-8-Sitzung mit wartet_auf_dich: geschlossenes Issue -> schliessen, offen -> None. dirigent_uebernehmen(None) mit plugin.json ohne .git -> False, Ordner unveraendert; mit .git -> True (normales Projekt).
**Implementierer:** Tests test_891_* (6) gruen, 33 passed in tests/test_dirigent.py.

### Runde 2
**Adversary:** Angriff auf AC-1: ohne HERDR_PANE_ID wird nichts gefiltert (kein Match auf None) - korrekt. Gleiche Pane auf anderem Rechner bleibt (Test belegt). AC-3: _freie_rechner ueberspringt PHASE8, `sichtbar`/`belegt` (dirigent.py:168) enthalten weiter jede Sitzungs-Issue-Nummer -> kein Doppelstart. Kein Befund.
**Implementierer:** keine Aenderung noetig.

## Confirmations
Confirmation:
  AC: AC-1
  Code reference: core/hooks/dirigent.py:254
  Evidence: Filter pane==HERDR_PANE_ID und machine==LOCAL_MACHINE; Test + Probe
  Status: CONFIRMED

Confirmation:
  AC: AC-2
  Code reference: core/hooks/dirigent.py:48
  Evidence: Einzeiler-Probe, SHIP bleibt None
  Status: CONFIRMED

Confirmation:
  AC: AC-3
  Code reference: core/hooks/dirigent.py:140
  Evidence: Platz nicht gezaehlt, Issue bleibt in sichtbar/belegt (Zeile 168)
  Status: CONFIRMED

Confirmation:
  AC: AC-4
  Code reference: core/hooks/dirigent.py:108
  Evidence: schliessen vor Phase-8-Rueckgabe None; Probe
  Status: CONFIRMED

Confirmation:
  AC: AC-5
  Code reference: core/hooks/hook_utils.py:3372
  Evidence: Probe Plugin-Cache False/keine Datei, normales Projekt True
  Status: CONFIRMED


## Herkunft der Vorbedingungen
kein Sprachprofil konfiguriert (`precondition_origins.default_lang`)

## Verdict
VERDICT: VERIFIED
Alle 5 ACs bewiesen, 33 Tests in test_dirigent.py gruen, keine Befunde. Hinweis: volle Suite nicht gelaufen (Auftrag: gezielt).

Code reference: core/hooks/dirigent.py:254
Code reference: core/hooks/hook_utils.py:3372

## Geprüfte Dateien

- sha256:b7972e39d756e0336f8b5f714d067273c4d9273e8c52aec136eb1d9f587e91bf  core/hooks/dirigent.py
- sha256:787cc218bc3a05abd6e881d093cd8f7a1b29d9e83b1b306e0fde423a8ae4d6cb  core/hooks/hook_utils.py

## Prüfbasis

- base: 0ebf37496148781522f9fa7f082199d3df3fa868
- blob:c9fdf707d3606cf062850e7c4ab1fa8540e84d13  core/hooks/dirigent.py
- blob:50c032b67d26a8a256ced19a9b49096e551fd15c  core/hooks/hook_utils.py
- fp:ec62bfe2a30a547c354b4731493d5908ca3ab1a541b082ad46b9b26e25f07e60  core/hooks/dirigent.py
- fp:9d0f1692e6d9423927e51c99b85083c180d7d1f222e0ea0e567baedcf096f026  core/hooks/hook_utils.py

## Geprüfte Dateien

- sha256:b7972e39d756e0336f8b5f714d067273c4d9273e8c52aec136eb1d9f587e91bf  core/hooks/dirigent.py
- sha256:787cc218bc3a05abd6e881d093cd8f7a1b29d9e83b1b306e0fde423a8ae4d6cb  core/hooks/hook_utils.py

## Prüfbasis

- base: 0ebf37496148781522f9fa7f082199d3df3fa868
- blob:c9fdf707d3606cf062850e7c4ab1fa8540e84d13  core/hooks/dirigent.py
- blob:50c032b67d26a8a256ced19a9b49096e551fd15c  core/hooks/hook_utils.py
- fp:ec62bfe2a30a547c354b4731493d5908ca3ab1a541b082ad46b9b26e25f07e60  core/hooks/dirigent.py
- fp:9d0f1692e6d9423927e51c99b85083c180d7d1f222e0ea0e567baedcf096f026  core/hooks/hook_utils.py
