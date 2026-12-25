bump: patch
### Fixed — entscheidung.py pruefen erledigt kurz geschlossene Tickets nicht mehr (#1592)
- Ein Thema wird erst erledigt, wenn sein Ticket seit mindestens 10 Minuten geschlossen ist (`closedAt`); sofort wieder geöffnete Tickets bleiben offen.
