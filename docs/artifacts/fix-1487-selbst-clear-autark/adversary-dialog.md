# Adversary Dialog — fix-1487-selbst-clear-autark
Spec: docs/specs/fast/fix-1487-selbst-clear-autark.md
Datum: 2026-12-23 22:12

## Checkliste
- [x] **AC-1:** Given Auto-Modus, `phase3_spec` mit Spec und ohne registriertes PO-Briefing / When der Endzustand bestimmt wird / Then ist er `waiting` mit „⏳ Läuft noch: Claude schreibt das PO-Briefing“, nicht `you`
- [x] **AC-2:** Given derselbe Stand in einer Herdr-Sitzung über der Kontextschwelle mit gesichertem Stand und einer letzten Nachricht ohne „❗ Du:“-Zeile und ohne Frage / When der Stop-Hook von `herdr_kontext.py` läuft / Then startet das Leeren und das Protokoll nennt nicht „Sitzung wartet auf den PO“
- [x] **AC-3:** Given derselbe Stand / When die Labels der neuen Herdr-App gebaut werden / Then lautet `openspec.turn` nicht mehr `du`
- [x] **AC-4:** Given Auto-Modus und ein registriertes Briefing mit gelber oder roter Ampel / When der Endzustand bestimmt wird / Then bleibt er `you` mit der Freigabe „approved“ (echte Wartestelle)
- [x] **AC-5:** Given manueller Modus (Autonomie nicht `auto`), `phase3_spec` mit Spec ohne Briefing / When der Endzustand bestimmt wird / Then bleibt er wie bisher `you` mit „approved“ (dort darf Fast Track ohne Briefing freigegeben werden)

## Dialog

### Runde 1
**Adversary:** VERIFIED. AC-1…AC-5 belegt (Code reference: core/hooks/workflow.py:840, `_end_state_steps`; Zweig steht nach AUTO_APPROVAL/AUTO_FIX/RECHECK/Leitstand/DIRECT). AC-2 per Subprozess-Stop-Hook (CLEAR_KEYS, ein ENTER, kein „Sitzung wartet auf den PO“); „❗ Du:“-Zeile hält weiter auf. AC-4 gelb/rot bleibt `you`, AC-5 manuell bleibt `you`. Randfälle po_briefing fehlt/{}/String/Liste/ohne file → waiting ohne Exception. Läufe: 11 passed, breit 1875 passed, 0 failed. F001 (LOW, edge_case): `awaiting_human_approval` (workflow.py:1814) vs. `_briefing_registered` (workflow.py:815) bei Briefing-dict ohne `file`; Registrierung setzt `file` immer (workflow.py:5255).
**Implementierer:** F001 hypothetisch; Eintrag ohne `file` gilt als nicht registriert. Keine Änderung. Anpassung in tests/test_du_zeile_773.py nur Testdaten (registriertes rotes Briefing), Assertion unverändert.

### Runde 2
**Adversary:** Neue Angriffe (a) Sackgasse: next_step bleibt APPROVAL_STEP, `_auto_approval_pending` ohne Briefing False, kein Konflikt (Code reference: core/hooks/workflow.py:840); (b) footer_gate/Stop-Hook: ⏳-Zeile löst keine Blockade aus, `workflow_wartet` liefert bei `waiting` None; (c) Autonomie: Config-Eintrag hat Vorrang, `manual` lässt den Zweig nicht greifen (workflow.py:2954 ff.). Keine neuen Befunde, VERIFIED. Bewusstes Risiko aus der Spec: schreibt Claude nie ein Briefing, bleibt es dauerhaft ⏳.
**Implementierer:** Keine Änderungen.

## Herkunft der Vorbedingungen

Keine neuen Vorbedingungen; der Endzustand liest nur `po_briefing` aus dem Workflow-State.

Code reference: core/hooks/workflow.py:840

## Verdict
VERDICT: VERIFIED

## Geprüfte Dateien

- sha256:295b323576452b53a934749e0e699938623754e1570a17e991f03903dd5c2bca  core/hooks/workflow.py

## Prüfbasis

- base: b97fcad1f98b7ff84b132de76f9a62dc0cf38716
- blob:9cdfbf97eba9f156d8cecd20ba96a3e70af6eb33  core/hooks/workflow.py
- fp:702023befed530a2d90dfc8d4218e695df376586534d180a43df4a00df74f907  core/hooks/workflow.py
