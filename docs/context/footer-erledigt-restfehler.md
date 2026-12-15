# Kontext: footer-erledigt-restfehler (#948, Restfehler nach Abnahme 4.48.68)

## Problem
`footer_gate._done_line_hint` (core/hooks/footer_gate.py ~209-223) ruft `end_state(data)` nackt auf.
`cmd_endstate` (core/hooks/workflow.py ~6188-6212) übergibt `deploy=deploy_mode()`, `autonomous=deploy_autonomous()` und `**queue_end_args(data)` (auto_mode, self_driven, queue_next …).
Folge: im Auto-Modus nennt der Hook eine ❗-Zeile, `endstate` sagt ⏳.

## Fix-Ansatz
Gemeinsamer Helfer in workflow.py (`endstate_kwargs(data)` bzw. `current_end_line(data)`), den `cmd_endstate` und `footer_gate` beide nutzen; kein Netzzugriff im Hook (die `_refresh_*`-Aufrufe wirken nur auf die ✅-Zeile, also Phase 8).

## Dateien
- core/hooks/footer_gate.py (`_done_line_hint`, Import Zeile 27)
- core/hooks/workflow.py (`cmd_endstate`, `end_state`, `queue_end_args`, `deploy_mode`, `deploy_autonomous`)
- tests/test_footer_gate_948.py (Erwartungswert muss aus echter `workflow.py endstate`-Ausgabe kommen, Auto-Modus)
- tests/test_footer_gate_234.py

## Risiko
Gate-Datei betroffen (Sicherheit: ja) → voller Prozess. Klein: 2 Dateien App-Code, Tests.

## Analysis
**Root Cause (belegt):** core/hooks/footer_gate.py:220 `end_state(data)` ohne `deploy`, `autonomous`, `**queue_end_args(data)`; `cmd_endstate` (workflow.py:6201-6212) übergibt sie. Im Auto-Modus liefert `auto_mode`/`self_driven` ⏳ statt ❗.
Zusatzursache: Test bildet Erwartung ebenfalls mit nacktem `end_state` (tests/test_footer_gate_948.py:114,128), merkt die Lücke nicht.

**Varianten**
| | Aufwand | Netz im Hook | Drift-Risiko |
|---|---|---|---|
| A: gemeinsamer Helfer `end_state_kwargs(data)` in workflow.py, von `cmd_endstate` und Hook genutzt (Empfehlung) | ~15 Zeilen App-Code | nein | keins, eine Quelle |
| B: Hook ruft `workflow.py endstate` per Subprozess | ~10 Zeilen | ja (Suggest/Facts-Refresh) | keins, aber langsam, fehleranfällig |
| C: Kwargs im Hook nachbauen | ~5 Zeilen | nein | Drift wie heute |

Empfehlung A. Kippt, wenn `cmd_endstate`-Refresh (`_refresh_*`) vor Phase 8 die Zeile ändern würde: das tut er nur für Art `done` (Phase 8).
**Test:** Erwartung aus echter Ausgabe von `workflow.py endstate` (Subprozess, Auto-Modus) für Phase 3, 6, 7; Phase 8, Archiv, ohne Workflow bleiben unbeanstandet.
**Scope:** 2 App-Dateien (workflow.py, footer_gate.py), 2 Testdateien. Unter Grenze.
