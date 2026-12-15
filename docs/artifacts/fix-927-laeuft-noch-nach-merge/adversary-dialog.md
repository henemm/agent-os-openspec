# Adversary Dialog — fix-927-laeuft-noch-nach-merge
Spec: docs/specs/fast/fix-927-laeuft-noch-nach-merge.md
Datum: 2026-12-15 14:00

## Checkliste
- [x] **AC-1:** Workflow in phase8_complete mit `ship_status: open`, Issue geschlossen und PR gemergt: `endstate` meldet danach `SHIP_STATUS=done`, keinen ⏳-Zustand, und der Workflow liegt im Archiv.
- [x] **AC-2:** Ein altes `waiting_on` im Stand hält ⏳ nach dem Abgleich nicht fest; es ist geleert.
- [x] **AC-3:** Bereits archivierter Stand mit offener Auslieferung (`running`/`failed`) wird bei geschlossenem Issue und gemergtem PR ebenfalls auf `done` gesetzt.
- [x] **AC-4:** Issue offen, PR nicht gemergt oder Abfrage `unbekannt`: Ausgabe und gespeicherter Stand bleiben wie bisher, nichts wird geschrieben.
- [x] **AC-5:** Vorgang ohne Issue-Nummer (`unbekannt`) und Workflow in anderer Phase als phase8_complete bleiben unverändert.
- [x] **AC-6:** Ist der Auftrag schon mit `ship_status: done` gespeichert, werden keine `gh`-Abfragen gemacht (Verhalten wie heute).

## Dialog

### Runde 1
**Adversary:** Tests `tests/test_endstate_abgleich_927.py` + `tests/test_ship_status_finalize_691.py`: 18 passed. Randfaelle gelesen: gh fehlt/Timeout/Rueckgabe!=0 -> `_reconcile_*` fangen Exception, liefern `unbekannt` (core/hooks/workflow.py:5259, 5283) -> Stand unveraendert. Issue ohne Nummer -> `unbekannt` (5262/5286). `ship_status: done` -> `_ship_pending` falsch (498) -> frueher Return vor jedem gh-Aufruf (6094). Ausnahme/SystemExit im Helper -> Fallback auf Eingabestand (6118). Archiviertes Argument-Ziel -> `archived` per `_archive_dir()` (6093), `_ship_finalize` hakt nur ab (5868).
**Implementierer:** Bestaetigt, siehe Confirmations.

### Runde 2
**Adversary:** Gegenprobe: Ausnahme nach `_ship_write` aber vor Neulesen gaebe Altstand (open) in der Ausgabe, Platte aber done; naechster Aufruf ist dann no-op -> nur kosmetisch (LOW). `waiting_on` wird nach Finalize per `_patch_state` geleert (6112). `_ship_write` ruft bei done `_claim_release` (Netz, fail-open per Design #461), kein Spec-Verstoss. Worst case bei gh-Timeout: 2x10 s Verzoegerung pro `endstate`, nur in offenem Ship-Zustand.
**Implementierer:** Kein Befund mit Spec-Wirkung.

Finding:
  ID: F001
  Severity: LOW
  Category: edge_case
  Code reference: core/hooks/workflow.py:6118
  Description: Ausnahme nach `_ship_write` (6106) liefert den Eingabestand (ship_status open) fuer die Ausgabe, obwohl auf Platte done steht.
  Spec requirement: AC-1 — endstate meldet SHIP_STATUS=done
  Conflict: Nur im seltenen Fehlerfall; naechster Aufruf zeigt done. Kein Blocker.
  Remediation: Optional nach Ausnahme Stand neu von Platte lesen.

Confirmation:
  AC: AC-1
  Code reference: core/hooks/workflow.py:6106
  Evidence: bei ja/ja `_ship_write done` + `_ship_finalize` (Archiv) + neu bestimmter path/data; Test test_ac1 gruen (tests/test_endstate_abgleich_927.py:122).

Confirmation:
  AC: AC-2
  Code reference: core/hooks/workflow.py:6112
  Evidence: `waiting_on` wird per `_patch_state` entfernt; test_ac2 gruen (tests/test_endstate_abgleich_927.py:143).

Confirmation:
  AC: AC-3
  Code reference: core/hooks/workflow.py:6093
  Evidence: archiviert zaehlt wie phase8_complete, running/failed sind in `_ship_pending`; test_ac3 gruen (tests/test_endstate_abgleich_927.py:160).

Confirmation:
  AC: AC-4
  Code reference: core/hooks/workflow.py:6098
  Evidence: nur bei beiden `ja` wird geschrieben, sonst `return path, data`; test_ac4 gruen (tests/test_endstate_abgleich_927.py:173).

Confirmation:
  AC: AC-5
  Code reference: core/hooks/workflow.py:6094
  Evidence: andere Phase -> frueher Return; ohne Issue -> `unbekannt`; test_ac5 gruen (tests/test_endstate_abgleich_927.py:205).

Confirmation:
  AC: AC-6
  Code reference: core/hooks/workflow.py:498
  Evidence: done nicht in SHIP_PENDING_VALUES -> kein gh-Aufruf; test_ac6 gruen (tests/test_endstate_abgleich_927.py:233).

## Herkunft der Vorbedingungen

kein Sprachprofil konfiguriert (`precondition_origins.default_lang`)

## Verdict

VERDICT: VERIFIED
18 passed, 0 failed. Einziger Befund F001 (LOW, kosmetisch im Fehlerfall).

## Geprüfte Dateien

- sha256:173b0e4188e22a92a20a36cbb3414222dbce9d4fc6acba9c57d337c4afbdc508  core/hooks/workflow.py

## Prüfbasis

- base: b25360919eeb465d2ab00262e3f90aec662909de
- blob:4125520ededea7921c891a72a5f377f224af14c3  core/hooks/workflow.py
- fp:2eeeeb53a1066f6f26ebf3fe9b34b3a88cfe3a3e98f8c77899b1ea128261103f  core/hooks/workflow.py
