# Adversary Dialog — fix-1141-heilung-tempo
Spec: docs/specs/fix-1141-heilung-tempo.md
Datum: 2026-12-18 10:23

## Checkliste
- [x] **Input:** Hauptordner mit abgebrochenem Nachziehen, 150 Commits Rückstand, 7 geänderte Dateien, ggf. abweichende `.pyc`.
- [x] **Output:** Reste erkannt und geheilt, Hauptordner zieht nach, in unter 3 s.
- [x] **Side effects:** abweichende `.pyc` liegen danach in `.git/agentos-reste/<Zeit>/`.
- [x] **AC-1:** Given ein Hauptordner mit 7 abgeschnittenen Resten und 150 Commits Rückstand / When die Reste-Heilung läuft / Then wird geheilt und nachgezogen, in unter 3 Sekunden.
- [x] **AC-2:** Given Merge-Commits im Rückstand, die eine der Dateien ändern / When die Heilung die Fassungen sammelt / Then werden auch diese Fassungen erkannt und der Rest geheilt.
- [x] **AC-3:** Given abweichende unversionierte `__pycache__/*.pyc` am Zielpfad eingehender Dateien / When die Heilung läuft / Then liegen sie gesichert in `.git/agentos-reste/` und das Nachziehen gelingt.
- [x] **AC-4:** Given eine abweichende unversionierte Datei, die keine `.pyc` ist / When die Heilung läuft / Then bleibt alles unverändert und die Meldung nennt die Datei.
- [x] **AC-5:** Given ein Fehler im Heil-Modul / When die Heilung läuft / Then wird blockiert wie bisher, nichts gelöscht.

## Dialog

### Runde 1
**Adversary:** Lauf `pytest -n 4 -q` der 3 Testdateien: 46 passed. Eigene Szenarien (Wegwerf-Repos): Pfade mit Leerzeichen/Umlaut/Quote/$ (3 Reste geheilt), 300 Pfade (Blockbildung, 300 gesichert, 0,12 s), 1 Pfad x 150 Commits (0,04 s), geloeschte und umbenannte Dateien im Rueckstand (geheilt, kein Fehler).
**Implementierer:** (keiner, Pruefer-Lauf)

Finding F001:
  ID: F001
  Severity: LOW
  Category: edge_case
  Code reference: core/hooks/main_folder_heal.py:253
  Description: Jedes Feld der -z-Ausgabe, das mit ':' beginnt, wird als Meta-Zeile geparst; ein Pfad wie ':a b' wuerde split(" ") falsch entpacken (ValueError).
  Spec requirement: AC-5 — Fehler blockiert wie bisher
  Conflict: keiner, der Fehler fuehrt zum Blockieren (heal_remnants faengt, nichts verschoben); nur nicht heilbar.
  Remediation: optional Pfadfelder per Position (Meta/Pfad-Paare) statt per Praefix lesen.

### Runde 2
**Adversary:** _classify direkt mit .pyc-Varianten: regulaer (auch 755) -> beiseitelegbar; Symlink, Verzeichnis, Datei als __pycache__-Elternteil -> blockiert und benannt; `x.pyc.bak` kein Treffer als pyc; versionierte .pyc ausgeschlossen, da nur unversionierte (untracked) Treffer in `hits` eingehen (main_folder_heal.py:129). cat-file-Fehler (Blob fehlt -> ValueError, main_folder_heal.py:273) tritt vor _move_aside (Z.372) auf: nichts verschoben/geloescht. Rueckweg restore_remnants unveraendert, getestet (restore -> Datei wieder da). Frist left(8) bestaetigt.
**Implementierer:** (keiner)

Confirmation:
  AC: Input
  Code reference: core/hooks/main_folder_heal.py:243
  Evidence: ein log --raw je Block (_CHUNK) statt Prozess je Commit; 300 Pfade/150 Commits geheilt.
  Status: CONFIRMED

Confirmation:
  AC: Output
  Code reference: core/hooks/main_folder_heal.py:332
  Evidence: Fassungen + ein cat-file --batch; Heilung 0,04-0,12 s in eigenen Laeufen.
  Status: CONFIRMED

Confirmation:
  AC: Side effects
  Code reference: core/hooks/main_folder_heal.py:115
  Evidence: _stray_pyc nur regulaere Dateien __pycache__/*.pyc; Verschiebung nach agentos-reste ueber bestehenden Pfad.
  Status: CONFIRMED

Confirmation:
  AC: AC-1
  Code reference: core/hooks/session_banner.py:564
  Evidence: Frist 8 s; test_heilt_bei_150_commits_schnell gruen.
  Status: CONFIRMED

Confirmation:
  AC: AC-2
  Code reference: core/hooks/main_folder_heal.py:254
  Evidence: --diff-merges=first-parent liefert Merge-Fassungen; Test gruen. Zwischenstaende von Seitenzweigen fehlen, Folge ist nur Blockieren (sicher).
  Status: CONFIRMED

Confirmation:
  AC: AC-3
  Code reference: core/hooks/main_folder_heal.py:137
  Evidence: abweichende regulaere .pyc landen in same; Test gruen; Symlink/Verzeichnis blockiert.
  Status: CONFIRMED

Confirmation:
  AC: AC-4
  Code reference: core/hooks/main_folder_heal.py:138
  Evidence: nicht-pyc abweichend bleibt in differ und wird in der Meldung genannt; Test gruen.
  Status: CONFIRMED

Confirmation:
  AC: AC-5
  Code reference: core/hooks/main_folder_heal.py:381
  Evidence: except -> restore_remnants, Rueckgabe _UNSAVED; cat-file-Fehler vor Verschiebung; Test gruen.
  Status: CONFIRMED

## Herkunft der Vorbedingungen

kein Sprachprofil konfiguriert (`precondition_origins.default_lang`)

Streu-.pyc-Pfad: Bedingung davor: nur unversioniert, regulaer, `__pycache__/*.pyc` (main_folder_heal.py:115). Test: test_abweichende_pyc_wird_gesichert.

## Verdict

Code reference: core/hooks/main_folder_heal.py:137
Code reference: core/hooks/session_banner.py:564

VERDICT: VERIFIED
46 passed, 0 failed. Nur F001 (LOW, sicher: blockiert).

## Geprüfte Dateien

- sha256:8fc9967797a74615795e63aecefd59ae47fa03a909609d1f471216f4dca48be7  core/hooks/main_folder_heal.py
- sha256:b6312e3c1a7f1d164dacf096375f0121e38a9cfd0aa05eb0fe7f38aa592018b1  core/hooks/session_banner.py

## Prüfbasis

- base: 20934e19962070894f39ae1915a176fd18ed9e17
- blob:36ecd6c8ad8fce37f3834b2a5fdcca81dfeeb437  core/hooks/main_folder_heal.py
- blob:89c00a8aa7617c57076eaf1d37ee4d5d9025c3b5  core/hooks/session_banner.py
- fp:5100b15c200b3a36b50dbc2fd690c7ce22db50255c77d737580a4b1317c3c85f  core/hooks/main_folder_heal.py
- fp:2b5c28b341e1b2df1b02662a3faa2be31e09999ea358258f1c16c3fa0e671845  core/hooks/session_banner.py

## Geprüfte Dateien

- sha256:8fc9967797a74615795e63aecefd59ae47fa03a909609d1f471216f4dca48be7  core/hooks/main_folder_heal.py
- sha256:b6312e3c1a7f1d164dacf096375f0121e38a9cfd0aa05eb0fe7f38aa592018b1  core/hooks/session_banner.py

## Prüfbasis

- base: 20934e19962070894f39ae1915a176fd18ed9e17
- blob:36ecd6c8ad8fce37f3834b2a5fdcca81dfeeb437  core/hooks/main_folder_heal.py
- blob:89c00a8aa7617c57076eaf1d37ee4d5d9025c3b5  core/hooks/session_banner.py
- fp:5100b15c200b3a36b50dbc2fd690c7ce22db50255c77d737580a4b1317c3c85f  core/hooks/main_folder_heal.py
- fp:2b5c28b341e1b2df1b02662a3faa2be31e09999ea358258f1c16c3fa0e671845  core/hooks/session_banner.py
