# Adversary Dialog — fix-979-abnahme-wartet-fehlalarm
Spec: docs/specs/fast/dirigent-abnahme-wartet-979.md
Datum: 2026-12-16 18:00

## Checkliste
- [x] **AC-1:** Eine Abnahmesitzung, die länger als 30 Minuten ruht, während ein Hintergrundlauf aktiv ist, wird innerhalb der Obergrenze nicht als ergebnislos gemeldet.
- [x] **AC-2:** Endet der Hintergrundlauf und die Sitzung ruht weiter, erfolgt die Meldung erst 30 Minuten nach dem Ende, nicht sofort.
- [x] **AC-3:** Läuft der Hintergrundlauf länger als die Obergrenze (auch mit kurzen Unterbrechungen), wird die Sitzung als ergebnislos gemeldet.
- [x] **AC-4:** Arbeitet eine gemeldete Sitzung wieder, startet während dieser Zeit keine weitere Fragesitzung.
- [x] **AC-5:** Ruht sie danach erneut 30 Minuten ohne Ergebnis, startet der nächste Anlauf mit fortgeschriebenem Zähler, sodass nach höchstens drei Anläufen die Frage an den PO folgt.
- [x] **AC-6:** Eine ruhende Abnahmesitzung ohne Hintergrundlauf sowie eine verschwundene Sitzung werden wie bisher gemeldet.
- [x] **AC-7:** AC-1, AC-4 und AC-5 gelten ebenso für die Epic-Abnahmesitzung.

## Dialog

### Runde 1
**Adversary:** Haelt der Diff gegen HEAD (nach #983, #989, #1012) stand? Die neuen Aufrufe von `aufraeumen`/`behandeln` muessen zu den Signaturen mit `pausiert`/`gesperrt` passen; `_starten` muss Teile (#989) und HG_FELDER zusammen richtig behandeln.
**Implementierer:** (Code gelesen) `aufraeumen(..., repos, eigene_roh)` belegt `roh`, `pausiert` wird aus `zustand.json` gelesen; `behandeln(..., roh=eigene_roh)` liest `gesperrt` selbst. `_starten` raeumt HG_FELDER und setzt `teile_von(info)`. `tests/test_dirigent*.py`: 644 passed, 6 skipped.

### Runde 2
**Adversary:** Nutzungslimit: eine Limit-Pane meldet `pane_lesen` als `working`. Entsteht waehrend des Limits eine Fragesitzung, geht der Zaehler verloren, wird eine Frage-Pane am Limit geschlossen (AC-4, AC-5, AC-7)?
**Implementierer:** (Sonde im Scratchpad, `pane_lesen` mit echter `dirigent_limit.am_limit`-Logik) Abnahme und Epic: waehrend des Limits keine neue Fragesitzung, `anlauf` bleibt 1, Frage-Pane unberuehrt, nach Limit-Ende und 30 min Ruhe Anlauf 2. Limit waehrend Hintergrundlauf setzt `hg_seit` zurueck (wie Arbeiten), danach Meldung nach 30 min Ruhe. Alle 5 Sonden gruen.

### Bestaetigungen

Confirmation:
  AC: AC-1
  Code reference: core/hooks/dirigent_abnahme.py:480
  Evidence: Ruht mit Hintergrundlauf unter OBERGRENZE_S: nicht ergebnislos; test_ac1 gruen.
  Status: CONFIRMED

Confirmation:
  AC: AC-2
  Code reference: core/hooks/dirigent_abnahme.py:483
  Evidence: `hg_ende` setzt den Beginn der 30-Minuten-Frist; test_ac2 und test_f003 gruen.
  Status: CONFIRMED

Confirmation:
  AC: AC-3
  Code reference: core/hooks/dirigent_abnahme.py:477
  Evidence: `hg_seit` per setdefault, Luecken verlaengern nicht; test_ac3 gruen.
  Status: CONFIRMED

Confirmation:
  AC: AC-4
  Code reference: core/hooks/dirigent_abnahme.py:572
  Evidence: Laufende, nicht ergebnislose Sitzung geht als `roh` an die Stoerung, keine neue Frage; test_ac4 und Limit-Sonde gruen.
  Status: CONFIRMED

Confirmation:
  AC: AC-5
  Code reference: core/hooks/dirigent_abnahme.py:576
  Evidence: Stoerung dieser Runde bleibt samt Zaehler; test_ac5, test_f001 und Limit-Sonde gruen.
  Status: CONFIRMED

Confirmation:
  AC: AC-6
  Code reference: core/hooks/dirigent_abnahme.py:458
  Evidence: `weg` sofort ergebnislos, ohne Lauf 30 min Ruhe; test_ac6 gruen.
  Status: CONFIRMED

Confirmation:
  AC: AC-7
  Code reference: core/hooks/dirigent_epic.py:297
  Evidence: Epic nutzt `ohne_ergebnis`/`melden`, Pausieren ueber `stoerungen_melden` ({ep}:400); test_ac7 und Limit-Sonde gruen.
  Status: CONFIRMED

## Herkunft der Vorbedingungen

kein Sprachprofil konfiguriert (`precondition_origins.default_lang`)

## Verdict

VERDICT: VERIFIED
AC-1 bis AC-7 auf dem Stand 0bc4ac7f belegt, keine Regression im Zusammenspiel mit #983, #989 und #1012 gefunden.
Tests: 644 passed, 0 failed, 6 uebersprungen (nur tests/test_dirigent*.py; Gesamtsuite laeuft separat)

## Geprüfte Dateien

- sha256:a85455c077ea33c07adc754a4869a8d40f53273939120bac0b04b1423328af7e  core/hooks/dirigent_abnahme.py
- sha256:acf5d767fb66640a4a203fe81390f7213233b444db8edd56dfdf0bf2f2a265a3  core/hooks/dirigent_epic.py

## Prüfbasis

- base: 0bc4ac7f4bd85db8babf8653d8cfed764c94a7b4
- blob:1c5c7cfeb048ee00027643dfe1a2465d0e7b0ebb  core/hooks/dirigent_abnahme.py
- blob:ce746ea3a7d66b8859c9597e28c8b629520c0620  core/hooks/dirigent_epic.py
- fp:9273e61ad5778abf2f210a79d2f83065e3800d96f6a489eb4cfc0fc9ef849b90  core/hooks/dirigent_abnahme.py
- fp:27a9f9ec680f8ab6fa892746360a09a748e9fe2d929da415a62eeb5f54be3db8  core/hooks/dirigent_epic.py
