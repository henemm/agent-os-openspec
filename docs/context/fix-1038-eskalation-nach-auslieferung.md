# Context: fix-1038-eskalation-nach-auslieferung (#1038)

## Nachgestellt (2026-12-16, iMac, Hook-Stand dieses Zweigs)
- `endstate 981` -> ❗ "PO-Entscheidung nach zweitem BROKEN", `SHIP_STATUS=done`.
- `endstate 1011` -> ❗ "/60-validate #1011 — ausgeliefert, nicht abgeschlossen".
- Beide Stände liegen im Hauptordner des Repos, phase7_validate. Unverändert lassen (Nachweis).

## Ursache
- `core/hooks/workflow.py:next_step` (ab 311) liefert in phase6/6b/7 bei `_second_broken` den `ESCALATION_STEP`.
- `_end_state_open` (648) wendet die #1015-Regel nur bei `kind == "waiting"` an; die Eskalation ist `you`.
- `expected_footer_command` reicht den Freitext-Schritt durch, `_end_state_shipped` fällt dann auf `/00-intake #N`.
- `next_step` speist auch Plan, Seitenleiste, Fußzeilen-Prüfung.

## Abschluss liegen gebliebener Stände (AC 3)
- `ship-sweep` (`_ship_sweep_candidates`, 6526) nimmt nur `ship_status` open/running/failed in phase8 oder Archiv; gestartet von `session_banner.start_ship_sweep`.
- `_ship_finalize` (6190) schließt nur phase8_complete ab (Log, `_finalize_archive`).
- Prüfhelfer vorhanden: `_reconcile_issue_closed`, `_own_pr_state` (PR aus `ship_note`), `_reconcile_unsecured_work`.
- "Arbeitet eine Sitzung?": Issue-Register (`issue_claim.status_lines`), Sitzungs-Locks (`session_singleton_guard`); beide Stände ohne `session_id`, `last_updated` Stunden alt.
- #1015 hat automatischen Abschluss bewusst ausgeschlossen (verdeckt offene Prüfung). Bei geschlossenem Issue und gemergtem PR ist nichts mehr offen.

## Bestehende Tests / Specs
- tests/test_ship_endstate_1015.py, test_ship_sweep_947.py, test_ship_sweep_984.py, test_endstate_abgleich_927.py, test_adversary_eskalation_794.py
- docs/specs/fast/endstand-nach-auslieferung-1015.md

## Risiken / Abgrenzung
- Automatischer Abschluss darf keinen Stand treffen, an dem noch gearbeitet wird (fail-open bei `unbekannt`).
- Nicht Teil: warum Adversary-Runde 4 bei #981 nicht eingetragen wurde.
- PR #1036 (#988) offen: CHANGELOG/Version-Konflikt möglich.

## Analysis

Bug; Ursache oben nachgestellt (kein zusätzliches bug-intake). Bewertung durch Plan-Agent (Sonnet) eingearbeitet.

### Ansatz
1. `next_step`: kein `ESCALATION_STEP` bei `ship_status == "done"`. #1021 entfernt die Auslieferungsfelder bei Rücksprung, #794 bleibt vor der Auslieferung unverändert.
2. Abschluss liegen gebliebener Stände **nur** in `cmd_ship_sweep`, eigene Kandidatenliste, nicht in `_endstate_outcome` (sonst könnte `endstate` den eigenen Workflow archivieren).
   - Bedingungen: phase7_validate, `done`, Issue geschlossen, PR gemergt (Nummer aus `ship_note`; ohne Nummer: gemergter PR zur Issue-Nummer und keine Commits `#N` außerhalb `origin/main`), nicht der aktive Workflow, kein lebender Sitzungs-Lock zu Workflow/Issue.
   - Ruhefrist 24 h ab dem jüngsten von `ship_at`, `last_updated`, `waiting_at`. Jedes „unbekannt“ → nichts tun.
   - Archivieren **ohne** `phase8_complete`; Log mit Ausgang `shipped-unverified` (keine „success“-Buchung trotz offener Prüfung).
   - Löst den Ausschluss aus #1015 ab (in der Spec ausdrücklich nennen).

### Scope
1 App-Datei (`core/hooks/workflow.py`), ca. 60 Zeilen, plus Tests (`tests/test_ship_sweep_*`, `test_ship_endstate_1015.py`), CHANGELOG, Version.

### Risiko
Mittel: automatisches Abschließen; abgesichert durch die Bedingungen oben.

### Nachweis
Stände #981/#1011 (iMac) sind jünger als 24 h: Nachweis des Abschlusses nach Ablauf der Frist oder an Kopien mit zurückdatierter Zeit über die CLI.
