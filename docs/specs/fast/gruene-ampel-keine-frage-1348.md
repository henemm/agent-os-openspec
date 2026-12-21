# Mini-Spec: Grüne Ampel ohne offene Frage bittet den PO nicht um Freigabe (#1348)

## Problem
Am Hauptstand 4.106.1 nachgestellt (die vier Punkte aus dem Ticket):
1. Auftragstexte steuernder Sitzungen verlangten „Freigabe durch den PO“ trotz grüner Ampel: durch den Leitstand (#1368) weitgehend überholt, die Anweisung nennt `auto-approve` aber nicht ausdrücklich.
2. Liefert `auto-approve` bei grünem Briefing `human` (z. B. Spec nach dem Briefing geändert), setzt `next_step` den Schritt „Freigabe der Spec (Stichwort: approved)“ für den PO (#1176). Der Grund ist aber immer von Claude behebbar. Übergaben und Herdr („Needs you“) zeigen dann dem PO eine Frage ohne Frage.
3. Die Freigabe-Ausgabe zeigt „Freigabe-Frage: Keine – Ampel grün“ und verlangt darunter `approved`.
4. „approved - aber …“ gilt wegen des Wortes „aber“ (Negationswort, #170/#175) nicht als Freigabe; das ist gewollt, die Meldung nannte das Wort aber nicht.

## Was ändert sich
- `core/hooks/workflow.py`: neuer Schritt `AUTO_FIX_STEP` („Auto-…“, Claude behebt den Grund aus `auto-approve`). Bei grünem Briefing im Auto-Modus ersetzt er nach `human` den PO-Schritt; Endzustand ⏳, keine ❗-Zeile, kein „Needs you“. Rote Ampel, Modus manual und veraltetes Briefing bleiben beim PO.
- `core/hooks/phase_listener.py`: die Verwerfen-Meldung nennt das einschränkende Wort.
- `core/commands/30-write-spec.md`: bei grüner Ampel nie `approved` vom PO erbitten; im Modus manual steht „Keine offene Frage“ in der Freigabe-Ausgabe.
- `core/agents/leitstand.md`: Aufträge an Sitzungen nennen bei grüner Ampel `auto-approve`, nie das Stichwort.

## Was darf sich nicht ändern
- Freigabe bei roter Ampel, offener Frage oder Modus manual bleibt beim PO.
- Die Regel für Freigabe-Wörter (#170) bleibt; keine neue Sperre, kein neuer Hook.

## Acceptance Criteria
- **AC-1:** Given Auto-Modus, grünes registriertes Briefing und `auto-approve` = human, When `next_step`, `status_note`, `end_state` und `awaiting_human_approval` gelesen werden, Then ist der Schritt `AUTO_FIX_STEP`, ohne ❗, Endzustand ⏳ und kein Warten auf den PO.
- **AC-2:** Given dieser Zustand, When `set-briefing` neu läuft, Then ist der Schritt wieder `AUTO_APPROVAL_STEP`.
- **AC-3:** Given rote Ampel oder Modus manual, Then bleibt der Schritt `APPROVAL_STEP` beim PO.
- **AC-4:** Given „approved - aber …“, When die Verwerfen-Meldung gebildet wird, Then nennt sie 'aber'.
- **AC-5:** Given Befehlstext 30-write-spec und Leitstand-Anweisung, Then verbieten sie die Frage nach `approved` bei grüner Ampel und nennen `auto-approve`.
