# Adversary Dialog — fix-1011-wartevermerk-nach-auslieferung
Spec: docs/specs/fast/wartevermerk-nach-auslieferung-1011.md
Datum: 2026-12-16 13:53

## Checkliste
- [x] **AC-1:** Given ein Workflow in phase8 mit gesetztem Wartevermerk / When `ship-status running` und danach `ship-status done` laufen / Then nennt `endstate` den Vermerk nicht mehr und zeigt den Stand nach der Auslieferung.
- [x] **AC-2:** Given ein Workflow mit gesetztem Wartevermerk / When `ship-status skipped` läuft / Then nennt `endstate` den alten Vermerk nicht mehr, und der State enthält weder `waiting_on` noch `waiting_until`.
- [x] **AC-3:** Given eine bereits abgeschlossene Auslieferung / When danach `waiting "Warten auf den Deploy"` gesetzt wird / Then zeigt `endstate` diesen neuen Vermerk als wartenden Zustand an.
- [x] **AC-4:** Given ein liegender Altstand mit `ship_status: done` oder `skipped` und Vermerk ohne `waiting_at` / When `endstate` ohne weiteren Handgriff aufgerufen wird / Then erscheint nicht mehr der wartende Zustand.
- [x] **AC-5:** Given derselbe Altstand / When die Seitenleiste ihren Stand bildet / Then ist der Wert `wartet` leer und es wird keine Wartefrist aus dem veralteten Vermerk angezeigt.
- [x] **AC-6:** Given eine Auslieferung im Stand `open`, `running` oder `failed` mit Wartevermerk / When `endstate` läuft / Then gilt der Vermerk unverändert wie bisher.
- [x] **AC-7:** Given derselbe Altstand / When die Planansicht gezeichnet wird / Then steht in ihrer Schlusszeile nicht der veraltete Vermerk, sondern der Stand nach der Auslieferung.
- [ ] **AC-8:** Given die veröffentlichte Version auf den Rechnern mit den Fällen #912 (MacBook Pro) und #967 (iMac) / When dort `endstate 912` bzw. `endstate 967` läuft / Then zeigt keiner der beiden mehr den wartenden Zustand aus dem alten Vermerk; die Ausgabe wird im Issue belegt. — NACHGELAGERT


## Dialog

Bericht des implementation-validator, gekürzt übernommen. Risiko hoch, 2 Runden.

### Runde 1
**Adversary:** Beweis je Punkt, per Test und am Code.
**Implementierer:** Gezielter Lauf (test_ship_waiting_1011, test_endstate_*, test_ship_*, test_herdr_sidebar_466, -n 4): 172 passed, 1 skipped. Changelog/Version: 39 passed. red.txt: 6 rot, 1 grün.

- AC-1 CONFIRMED. Code reference: core/hooks/workflow.py:6054 (`_ship_write` entfernt die Vermerkfelder bei done/skipped; test_ac1, eigene Probe)
- AC-2 CONFIRMED. Code reference: core/hooks/workflow.py:6055 (test_ac2; ship-sweep und endstate-Abgleich in 4 Fällen)
- AC-3 CONFIRMED. Code reference: core/hooks/workflow.py:6300 (`cmd_waiting` setzt waiting_at; test_ac3)
- AC-4 CONFIRMED. Code reference: core/hooks/workflow.py:674 (`waiting_note`; test_ac4, State unverändert)
- AC-5 CONFIRMED. Code reference: core/hooks/herdr_bridge.py:310 (Altstand selbst gebaut: wartet und wartet_bis leer)
- AC-6 CONFIRMED. Code reference: core/hooks/workflow.py:674 (test_ac6)
- AC-7 CONFIRMED. Code reference: core/hooks/workflow.py:710 (plan selbst ausgeführt, Schlusszeile = endstate-Fußzeile)
- AC-8 offen: erst nach der Veröffentlichung prüfbar.

### Runde 2
**Adversary:** Ränder, Zustandswechsel, Deploy-Vorrang, andere Leser von waiting_on.
**Implementierer:** Deploy-Vorrang (3 Stände x 3 Modi) hält; leere/fehlende Werte unauffällig; --clear, Phasenwechsel und Übergabe selbst ausgeführt; complete nur am Code geprüft.
Code reference: core/hooks/workflow.py:2839
Code reference: core/hooks/workflow.py:5674
Code reference: core/hooks/workflow.py:8170
Code reference: core/hooks/herdr_bridge.py:246

## Findings (alle LOW, nicht blockierend)
- F001 core/hooks/handoff_file.py:138: Übergabe-Datei liest waiting_on roh (außerhalb der Spec, nur am Code geprüft).
- F002 core/hooks/workflow.py:8170: kein Test dafür, dass die Übergabe waiting_at setzt.
- F003 core/hooks/workflow.py:6378: überflüssiger zweiter waiting_on-Pop in `_endstate_reconcile`.

## Herkunft der Vorbedingungen

kein Sprachprofil konfiguriert (`precondition_origins.default_lang`)

## Verdict
VERDICT: VERIFIED
AC-1 bis AC-7 belegt, AC-8 offen bis nach der Veröffentlichung.

## Geprüfte Dateien

- sha256:38ce54f58b0fd7049c08c6b98c2f34b98b3e1cd1c3712a1cfc9086a4e02b810c  core/hooks/herdr_bridge.py
- sha256:5121fe85ebf482dd31d03d5d455f92cadec3ef3199c337bc2eaba23dc1173787  core/hooks/workflow.py

## Prüfbasis

- base: bd02c6a03e0dd390b4017698769169bd74409571
- blob:78516ee1a531fa13d760959a50e037a27a3343ae  core/hooks/herdr_bridge.py
- blob:9691e0914b3f994126264d56125c9f99b9a331ed  core/hooks/workflow.py
- fp:187de690cb7228675e1666b0e66645f0cf3a31112bb19650a2317c36fbcf3822  core/hooks/herdr_bridge.py
- fp:4753f9e66129a81442d47f939813e2c5a90f484c2dfdae61d31156f19bbc7d7e  core/hooks/workflow.py
