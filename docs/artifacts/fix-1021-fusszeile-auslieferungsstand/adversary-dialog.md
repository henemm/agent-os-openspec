# Adversary Dialog — fix-1021-fusszeile-auslieferungsstand
Spec: docs/specs/fast/fusszeile-auslieferungsstand-1021.md
Datum: 2026-12-16 16:51

## Checkliste
- [x] **AC-1:** Nach `ship-status done` im Direkt-Weg und anschließendem `upgrade` enthält der Workflow-Stand weder `ship_status`, `ship_at` noch `ship_note`.
- [x] **AC-2:** Nach diesem `upgrade` meldet die Fußzeile nicht mehr „ausgeliefert“, und der Plan zeigt «Ausliefern» wieder als offen.
- [x] **AC-3:** Bei `ship_status: done` vor Phase 8 zeigt der Plan die Zeile `✔ Ausliefern`; ohne Marker oder mit anderem Stand bleibt sie `○ Ausliefern`.
- [x] **AC-4:** Ein ausgelieferter, nicht abgeschlossener Direkt-Workflow mit Issue-Nummer nennt in der Fußzeile den Befehl `/00-intake #N`.

## Dialog

### Runde 1
**Adversary:** Beweis je AC: Rot-Lauf (red.txt: AC-1 bis AC-3 rot, 3 failed / 2 passed), Gesamtlauf jetzt 6277 passed, 0 failed, 13 übersprungen (test-run-output.txt, direkt per pytest, da qa_gate.test_command leer ist).
**Implementierer:** `cmd_upgrade` und Rücksprung nutzen `_drop_delivery_fields`; `_plan_ship_line` zeigt `done` auch vor Phase 8 als erledigt.

Confirmation:
  AC: AC-1
  Code reference: core/hooks/workflow.py:5183
  Evidence: `cmd_upgrade` entfernt ship_status/ship_at/ship_note; test_ac1 grün, ohne den Aufruf rot.
  Status: CONFIRMED

Confirmation:
  AC: AC-2
  Code reference: core/hooks/workflow.py:5183
  Evidence: Fußzeile nach upgrade ohne „ausgeliefert“, Plan `○ Ausliefern`; test_ac2 grün, ohne den Aufruf rot.
  Status: CONFIRMED

Confirmation:
  AC: AC-3
  Code reference: core/hooks/workflow.py:958
  Evidence: nur `done` ergibt `✔ Ausliefern`; ohne Marker, running, failed, skipped, open bleibt `○ Ausliefern`.
  Status: CONFIRMED

Confirmation:
  AC: AC-4
  Code reference: core/hooks/workflow.py:647
  Evidence: Rückfall liefert `/00-intake #N`; test_ac4 grün, bei entferntem Rückfall oder fehlender Nummer rot.
  Status: CONFIRMED

### Runde 2
**Adversary:** Gegenproben. Mutationen auf einer Kopie im Scratchpad: kein Entfernen beim upgrade, nur `ship_status` in der Feldliste, jeder Stand als ✔, Rückfall ohne Nummer, Rückfall entfernt: jede macht mindestens einen neuen Test rot. Proben: skipped/open vor Phase 8 zeigen `○`; upgrade nach running/failed/skipped/done mit deploy-status failed hinterlässt kein ship_*/deploy_*-Feld; Rücksprung phase7 -> phase6 entfernt die Felder weiterhin.
**Implementierer:** Verhalten des Rücksprungs ist unverändert (gleiche sechs Felder, `_reset_approvals_on_backstep`).

Confirmation:
  AC: AC-1
  Code reference: core/hooks/workflow.py:4567
  Evidence: `DELIVERY_FIELDS` enthält die sechs Felder, die der Rücksprung bisher entfernte.
  Status: CONFIRMED

Keine Findings. Hinweis ohne Befundrang: Die neue Testdatei prüft das Entfernen der deploy_*-Felder beim upgrade nicht selbst (Mutation ohne sie bleibt dort grün); die Spec-ACs verlangen nur die ship_*-Felder, die Probe oben belegt das Verhalten.

## Herkunft der Vorbedingungen

kein Sprachprofil konfiguriert (`precondition_origins.default_lang`)

## Verdict

VERDICT: VERIFIED
Tests: 6277 passed, 0 failed, 13 übersprungen
Checklist: 4/4 points proven

## Geprüfte Dateien

- sha256:af42a8a80d2793a733cca3fb81fc3138e70b1c510269c81a63a64a76f0691ef1  core/hooks/workflow.py

## Prüfbasis

- base: a4df0a555e0df12a07b1fdbf0984a7d40d410bd6
- blob:e9edbf5c49342c3b980624d5d894e1f21fc10a6e  core/hooks/workflow.py
- fp:ae6f0bdf210752c15a6700a1fc5710cf3955ab780053bd3f5d936960facaa1f5  core/hooks/workflow.py
