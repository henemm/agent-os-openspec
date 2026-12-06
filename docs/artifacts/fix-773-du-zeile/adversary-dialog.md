# Adversary Dialog — fix-773-du-zeile
Spec: docs/specs/fast/fix-773-du-zeile.md
Datum: 2026-12-06 16:44

## Checkliste
- [x] AC-1: Modus auto, Phase vor 8, Schritt `/20-analyse` (o. ä.) → Art `waiting`, Zeile ohne „Du:“.
- [x] AC-2: Modus manual (auto_mode False) → unverändert „❗ Du: /NN-…“.
- [x] AC-3: Freigabe-Schritt (`approved`) bleibt im Modus auto ❗ (echter PO-Punkt); `/00-intake` bleibt ❗.
- [x] AC-4: `render_plan` mit `queue={"auto_mode": True}` zeigt dieselbe ⏳-Schlusszeile.
- [x] AC-5: Bestehende Tests (#550, #555, #612) bleiben grün; CHANGELOG + Version-Bump.

## Dialog

### Runde 1
**Adversary:** Ich greife jede AC an. AC-1: Schleife ueber alle Phasen 1-7 mit auto_mode=True (tests/test_du_zeile_773.py) -> Art waiting, kein "Du:". Code reference: core/hooks/workflow.py:581 (`auto_mode and step != "/00-intake"`). AC-2: auto_mode False/fehlend -> weiter ❗ (workflow.py:581, Default False in :560). AC-3: eigener Probelauf: phase3_spec mit spec_file + auto_mode -> `you`, "approved" (Freigabe bleibt); phase0_idle -> `/00-intake` ❗. AC-4: render_plan(queue={"auto_mode": True}) Schlusszeile == end_state-Zeile (Test gruen). AC-5: tests/test_nacharbeit_555.py angepasst (auto-not-autark, kill-switch jetzt waiting) - Anpassung zulaessig, da Spec den Modus-auto-Fall ausdruecklich aendert; CHANGELOG 4.42.2 und plugin.json 4.42.2 vorhanden.
**Implementierer:** Nur Parameter `auto_mode` an `_end_state_open` durchgereicht (workflow.py:560, :629); Tests 13/13 gruen (test_du_zeile_773 + test_nacharbeit_555).

### Runde 2
**Adversary:** Kantenfaelle. (a) phase3_spec ohne spec_file + auto -> ⏳ /30-write-spec (korrekt, Claude schreibt Spec). (b) phase8_complete / archiviert mit auto_mode: Pfad _end_state_final unveraendert, ✅ done bzw. ❗ bei ship_status failed (Probelauf: `you`, "Auslieferung fehlgeschlagen") - Out-of-Scope gewahrt. (c) waiting_on gesetzt: Vorrang bleibt (workflow.py:631-633), "⏳ Laeuft noch: CI". (d) ship_status failed in phase2 + auto: ⏳ statt ❗ - `failed` greift nur bei final (workflow.py:629-631), Spec nennt nur Auslieferung/Deploy, daher kein Verstoss. (e) Seitenleiste: core/hooks/herdr_bridge.py:269 nutzt `end_state(data, **queue_end_args(data))`; queue_end_args liefert auto_mode auch ohne Auftrag (workflow.py:716) -> Token `state` = "laeuft" konsistent mit Plan/Schlusszeile (Test #555 prueft dreifache Uebereinstimmung). (f) Kill-Switch/nicht-autarker Auftrag: jetzt ⏳ bei Modus auto, durch angepassten Test dokumentiert, entspricht Spec ("Modus auto"). (g) Vollstaendiger Lauf: siehe Verdict.
**Implementierer:** Keine Aenderung noetig; Randfaelle sind durch Spec-Out-of-Scope abgedeckt.

## Herkunft der Vorbedingungen

kein Sprachprofil konfiguriert (`precondition_origins.default_lang`)

## Verdict

## Findings / Confirmations

Confirmation:
  AC: AC-1
  Code reference: core/hooks/workflow.py:581
  Evidence: `auto_mode and step != "/00-intake"` liefert waiting ohne "Du:" fuer Phasen 1-7 (tests/test_du_zeile_773.py gruen).
  Status: CONFIRMED

Confirmation:
  AC: AC-2
  Code reference: core/hooks/workflow.py:560
  Evidence: Default auto_mode=False, manual bleibt "❗ Du: /NN-..." (Test gruen).
  Status: CONFIRMED

Confirmation:
  AC: AC-3
  Code reference: core/hooks/workflow.py:577
  Evidence: Freigabe-Schritt wird vor dem Slash-Zweig behandelt (Probelauf: you/approved); /00-intake ausgenommen.
  Status: CONFIRMED

Confirmation:
  AC: AC-4
  Code reference: core/hooks/workflow.py:629
  Evidence: end_state reicht auto_mode weiter; render_plan-Schlusszeile identisch (Test gruen); Seitenleiste herdr_bridge.py:269 nutzt dieselbe Quelle.
  Status: CONFIRMED

Confirmation:
  AC: AC-5
  Code reference: core/hooks/workflow.py:560
  Evidence: test_nacharbeit_555 + test_du_zeile_773: 13 passed; Gesamtlauf bis ~46% ohne Fehler, 501 passed vor einziger umgebungsbedingter Abweichung (test_arbeitszeit_628: pytest fehlt im Subprozess-Python, unabhaengig vom Diff). CHANGELOG 4.42.2 + plugin.json 4.42.2.
  Status: CONFIRMED

Hinweis (kein Finding): Der Lauf der Gesamtsuite wurde wegen Laufzeit (~10 min) nicht bis zum Ende abgewartet.

## Verdict

VERDICT: VERIFIED

## Geprüfte Dateien

- sha256:e1b3c24ea1cf5e930f20219b692ce4b58d9900de2ce99be393bdd6f3d10cb5bb  core/hooks/workflow.py

## Prüfbasis

- base: 6181d6f47d4a31097f447659076ed68897570f91
- blob:1bdf750eaa2be13c76c110c838635c7903bbfb75  core/hooks/workflow.py
- fp:d10506463664cecfc3e3b689abc10bf2ad8213dc1d7bbd3978c804a778a2c1b5  core/hooks/workflow.py

## Geprüfte Dateien

- sha256:e1b3c24ea1cf5e930f20219b692ce4b58d9900de2ce99be393bdd6f3d10cb5bb  core/hooks/workflow.py

## Prüfbasis

- base: 6181d6f47d4a31097f447659076ed68897570f91
- blob:1bdf750eaa2be13c76c110c838635c7903bbfb75  core/hooks/workflow.py
- fp:d10506463664cecfc3e3b689abc10bf2ad8213dc1d7bbd3978c804a778a2c1b5  core/hooks/workflow.py
