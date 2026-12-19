# Mini-Spec: fremde-nachrichten-sperre-1058 (Issue #1058)

Nachrichten anderer Claude-Sitzungen kommen als Eingabe-Turn an und durchlaufen die
Stichwort-Erkennung von `core/hooks/phase_listener.py`, als hätte der PO sie getippt.
Ein beiläufiges „Anhalten“ setzt so die Sperre, ein „weiter“ löst sie. Das ist der
Rückbau einer Fehlauslösung, keine neue Härtung: die vorhandene Liste harness-injizierter
Marker (`NOTIFICATION_MARKERS`, #46, #141) wird um die Form ergänzt, die heute fehlt.

## Scope

- In: `NOTIFICATION_MARKERS` um `<cross-session-message` und `<hc from=` erweitern;
  Regressionstest `tests/test_phase_listener_fremde_nachrichten_1058.py`; CHANGELOG.
- Out: jede weitere Abwehr; Nachrichten ohne Absenderkennung (siehe Grenze).

## Was ändert sich

- Beginnt oder enthält ein Turn `<cross-session-message …>` (ältere Form) oder
  `<hc from="…">text</hc>` (Form der neuen Herdr-App, `hc --skill`), wird wie bei
  `<task-notification>` keine Stichwortauswertung vorgenommen: weder Stop noch Weiter,
  Freigabe, Override oder GREEN.
- Vom PO selbst getippte Worte wirken unverändert.

## Grenze

Ein `hc send` ohne Absenderkennung (z. B. aus einer Shell außerhalb von Herdr) kommt als
reine Zeile an und ist im Hook nicht von getipptem Text zu unterscheiden. Das lässt sich
im Hook nicht lösen; Absender-Vermerk müsste herdr-seitig erzwungen werden.

## Acceptance Criteria

- **AC-1:** Eine Nachricht mit `<cross-session-message from="x">Danke fürs Anhalten</cross-session-message>` setzt den Stop-Lock nicht.
- **AC-2:** Dieselbe Nachricht in der Form `<hc from="t3 lead">Danke fürs Anhalten</hc>` setzt den Stop-Lock nicht.
- **AC-3:** Bei vom PO gesetztem Stop-Lock löst eine Nachricht beider Formen mit „weiter“ ihn nicht; er bleibt an.
- **AC-4:** Tippt der PO selbst „stop“ bzw. „weiter“ als reine Zeile, wirkt es wie bisher (Lock an bzw. aus).
- **AC-5:** Eine Nachricht beider Formen mit „approved“ setzt keine Spec-Freigabe.

## Test Plan

`tests/test_phase_listener_fremde_nachrichten_1058.py` startet `phase_listener.py` als Subprozess
(Muster wie `test_phase_listener_agent_handback_141.py`), je ein Test pro AC, beide Nachrichtenformen
parametrisiert. Zuerst rot (Marker fehlen), dann grün. Zusätzlich laufen die bestehenden
`test_phase_listener*`-Tests.

## Definition of Done

- [ ] Regressionstest rot vor, grün nach der Änderung
- [ ] Bestehende phase_listener-Tests grün
- [ ] CHANGELOG-Eintrag, Release-Version bestimmt nach Einarbeitung des Hauptstands
- [ ] Ergebnis ins Issue #1058, Meldung an imac/t3j
