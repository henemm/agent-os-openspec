# Mini-Spec: fix-1465-spec-ruecksprung (Issue #1465)

Nach einem Rücksprung auf `phase3_spec` verlangt der Workflow heute immer eine neue PO-Freigabe,
auch wenn sich an der Spec nichts Freigabepflichtiges geändert hat. Der PO beantwortet dann
dieselbe Frage zweimal. Teil von Epic #1460, Leitlinie „Flow vor Abwehr“ (#734): keine neue Härtung.

## Scope

- In: `workflow.py` (Rücksprung merkt sich den freigegebenen Stand; `auto-approve` übernimmt die
  Freigabe, wenn der eingefrorene Spec-Teil – Ziele, Scope, Akzeptanzkriterien, sichtbarer Wortlaut –
  unverändert ist), ein Test, Notizdatei `changes/`.
- Out: Änderung der Spec-Freeze-Regeln (`frozen_spec_sha256`), Phase-Listener, Rücksprung ohne
  vorherige Freigabe, Briefing-Inhalte. Ändert sich der eingefrorene Teil, bleibt alles wie heute
  (neues Briefing, neue PO-Freigabe).

## Acceptance Criteria

- **AC-1:** Given eine freigegebene Spec und ein Rücksprung auf phase3_spec, When nur bewegliche
  Teile der Spec (z. B. Testzuordnung) geändert wurden und `auto-approve` läuft, Then meldet es
  `AUTO_APPROVE=done`, der Workflow steht in phase4_approved und die PO-Freigabe wird nicht erneut verlangt.
- **AC-2:** Given derselbe Rücksprung, When ein Akzeptanzkriterium, der Scope oder ein anderer
  eingefrorener Abschnitt geändert wurde, Then bleibt `auto-approve` bei `human` und `spec_approved`
  bleibt false (neue PO-Freigabe wie bisher).
- **AC-3:** Given eine übernommene Freigabe, Then steht im Freigabe-Protokoll (`approvals`) ein Eintrag
  mit dem Grund „übernommen“ und der Hash des unveränderten Spec-Teils, und das alte PO-Briefing ist
  wieder registriert, sodass die Folgephasen nicht am Briefing-Gate scheitern.
- **AC-4:** Given ein Workflow im Modus manual oder ein Rücksprung ohne vorherige Freigabe, When
  `auto-approve` läuft, Then gilt: ohne vorherige Freigabe unverändert wie heute; mit vorheriger
  Freigabe und unverändertem eingefrorenen Teil wird auch im Modus manual übernommen.

## Definition of Done

- Neuer Test grün (zuerst rot), betroffene Bestandstests (Rücksprung, auto-approve) grün,
  Notizdatei `changes/` vorhanden, Version veröffentlicht.

## Test Plan

- `tests/test_freigabe_uebernahme_1465.py`: hermetische Subprozess-Tests nach Vorbild
  `tests/test_rueckspruung_405.py` für AC-1 bis AC-4.
