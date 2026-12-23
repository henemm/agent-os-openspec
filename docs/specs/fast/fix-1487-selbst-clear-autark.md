# Mini-Spec: Selbst-Leeren nicht wegen einer Freigabe ohne Briefing blockieren (#1487)

Im Auto-Modus steht ein Workflow nach dem Schreiben der Spec in `phase3_spec`, das PO-Briefing ist noch
nicht registriert. `next_step()` liefert dann den Freigabeschritt, `_end_state_steps()` in
`core/hooks/workflow.py` macht daraus den Endzustand `you`. Daraus folgen das Label `openspec.turn=du`,
ein Grund aus `herdr_needs_you.workflow_wartet()` und in `herdr_kontext.stop()` „Sitzung wartet auf den
PO“: die Sitzung leert ihren Kontext an der Phasengrenze nicht.

Der PO ist hier nicht dran: im Auto-Modus gilt die Briefing-Pflicht immer (#470), Claude schreibt das
Briefing und ruft `auto-approve`. Erst mit registriertem Briefing ohne greifende Auto-Freigabe wartet
der Workflow auf den PO (wie `awaiting_human_approval`, #628).

Änderung: In `_end_state_steps` liefert der Freigabeschritt im Auto-Modus ohne registriertes Briefing
den Endzustand `waiting` mit dem Text „Claude schreibt das PO-Briefing“.

## Acceptance Criteria
- **AC-1:** Given Auto-Modus, `phase3_spec` mit Spec und ohne registriertes PO-Briefing / When der Endzustand bestimmt wird / Then ist er `waiting` mit „⏳ Läuft noch: Claude schreibt das PO-Briefing“, nicht `you`
- **AC-2:** Given derselbe Stand in einer Herdr-Sitzung über der Kontextschwelle mit gesichertem Stand und einer letzten Nachricht ohne „❗ Du:“-Zeile und ohne Frage / When der Stop-Hook von `herdr_kontext.py` läuft / Then startet das Leeren und das Protokoll nennt nicht „Sitzung wartet auf den PO“
- **AC-3:** Given derselbe Stand / When die Labels der neuen Herdr-App gebaut werden / Then lautet `openspec.turn` nicht mehr `du`
- **AC-4:** Given Auto-Modus und ein registriertes Briefing mit gelber oder roter Ampel / When der Endzustand bestimmt wird / Then bleibt er `you` mit der Freigabe „approved“ (echte Wartestelle)
- **AC-5:** Given manueller Modus (Autonomie nicht `auto`), `phase3_spec` mit Spec ohne Briefing / When der Endzustand bestimmt wird / Then bleibt er wie bisher `you` mit „approved“ (dort darf Fast Track ohne Briefing freigegeben werden)

## Was darf sich nicht ändern
- Grüne Ampel (`Auto-Freigabe der Spec läuft`), human-Vermerk (#1348) und Leitstand-Freigabe (#1368) verhalten sich wie bisher.
- Eine „❗ Du:“-Zeile oder eine Frage am Ende der Nachricht hält das Leeren weiter auf.
- Die Freigabe-Gates selbst (`_check_po_briefing`, `phase_listener`) bleiben unverändert.

## Nicht Teil davon
- Ein registriertes, aber durch eine spätere Spec-Änderung veraltetes Briefing gesondert behandeln.
- Das Label `openspec.next` umbenennen.

## Manuelle Test-Schritte
1. Keine; alles läuft automatisiert.

## Inline-Test (wird während Implementierung geschrieben)
- [ ] Stop-Hook mit Auto-Modus und Spec ohne Briefing startet das Leeren

## Scope
- `core/hooks/workflow.py`: Sonderfall in `_end_state_steps` (geschätzt 5–8 Zeilen)
- `tests/test_fix_1487_selbst_clear_autark.py`: neu
- `changes/1487-selbst-clear-autark.md`: Notizdatei

## Test Plan
- Endzustand direkt über `end_state` mit `auto_mode=True` ohne Briefing (AC-1), mit gelbem Briefing (AC-4), ohne Auto-Modus (AC-5)
- `herdr_kontext.stop` mit nachgebildeter Herdr-Umgebung wie in den bestehenden #1178-Tests (AC-2)
- `herdr_bridge.build_report` und `_app_turn` (AC-3); bestehende Endzustands-, Kontext- und Bridge-Tests bleiben grün

## Definition of Done
- AC-1 bis AC-5 durch automatisierte Tests belegt, betroffene Tests grün, Notizdatei vorhanden, Version veröffentlicht und #1487 geschlossen
