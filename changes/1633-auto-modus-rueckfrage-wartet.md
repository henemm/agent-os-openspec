bump: patch
### Fixed — Leitstand erkennt Rückfrage „Run anyway?“ sofort als Wartepunkt (#1633)
- Eine ruhende Sitzung, auf deren Bildschirm „Run anyway?“ steht, wird sofort als „wartet auf Erlaubnis des PO“ gemeldet (ohne 10 Minuten Ruhefrist), `openspec.turn=du` wird gesetzt, die Stillstandsmeldung entfällt; Meldung einmalig, die Sitzung wird nie automatisch beantwortet.
