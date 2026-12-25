# Mini-Spec: Neuer Zug setzt `openspec.turn=claude` (#1623)

## Problem

Die Auslastungsprüfung (`leitstand_warten.ist_bauend`) zählt eine Sitzung nur als bauend, wenn `status=working` und `openspec.turn` weder `wartet` noch `du` ist. `openspec.turn` wird nur am Zugende gesetzt (`herdr_bridge._app_turn`). Läuft die Sitzung danach weiter (Hintergrund-Job, Nachricht, Freigabe), bleibt das alte `wartet` stehen und die Sitzung zählt als frei.

## Lösung

Der Prompt-Hook `core/hooks/herdr_needs_you.py` setzt beim Ereignis `UserPromptSubmit` per `hc label <t> openspec.turn=claude` (fail-open, kurzer Timeout). Das Zugende setzt das Label weiter über `herdr_bridge` (keine Änderung dort, #1616 bleibt unberührt). `ist_bauend` bleibt unverändert.

Verworfen: `ist_bauend` die Turn-Angabe ignorieren lassen, sobald `working`; das würde auch wirklich wartende Sitzungen zählen, die kurz `working` melden (#1563).

## Scope

- **Affected Files:** `core/hooks/herdr_needs_you.py`; Tests `tests/test_turn_label_1623.py`, `tests/test_herdr_needs_you_1205.py` (eine Prüfung erlaubt den Label-Aufruf)
- **Estimated Changes:** ~10 LoC App-Code

## Acceptance Criteria

- **AC-1:** Given `openspec.turn=wartet` aus einem früheren Zug / When ein neuer Zug beginnt (`UserPromptSubmit`) / Then wird `openspec.turn=claude` am eigenen Terminal gesetzt, und `ist_bauend("working", "claude")` ist wahr.
- **AC-2:** Given eine Sitzung, die wirklich wartet (Zug beendet, `wartet`) / When `ist_bauend` prüft / Then bleibt sie nicht bauend (#1563).
- **AC-3:** Given Ereignis `Stop` oder `SessionEnd` / When der Hook läuft / Then setzt er `openspec.turn` nicht.
- **AC-4:** Given `hc label` scheitert oder hängt / When der Prompt-Hook läuft / Then endet er ohne Fehler (fail-open).

## Was darf sich nicht ändern

`herdr_bridge.py`, `leitstand_warten.ist_bauend`, die anderen Labels, Needs-you-Verhalten.

## Inline-Test

`tests/test_turn_label_1623.py`
