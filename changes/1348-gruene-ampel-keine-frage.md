bump: patch
### Fixed — Grüne Ampel ohne offene Frage: keine Freigabe-Bitte an den PO (#1348)
- `auto-approve` = human bei grünem Briefing im Auto-Modus ergibt den neuen Schritt „Auto-Freigabe offen: Grund … beheben“ (Claude, ⏳, kein „Needs you“) statt „approved“ für den PO; rote Ampel und Modus manual bleiben beim PO.
- Die Meldung zu verworfenen Freigabe-Wörtern nennt das einschränkende Wort (z. B. „aber“).
- `30-write-spec` und Leitstand-Anweisung: bei grüner Ampel `auto-approve` statt Stichwort, „Keine offene Frage“-Hinweis im Modus manual.
