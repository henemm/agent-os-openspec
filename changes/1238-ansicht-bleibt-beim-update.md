bump: patch

### Fixed — Einrichten der Ticket-Spalte ändert die gewählte Ansicht nicht mehr (#1238)
- `herdr_app_leiste.py einrichten` und `herdr_app_projekte.py einrichten` schalten die Ansicht nur bei der ersten Einrichtung oder von „main“ um; ein Update lässt die gewählte Ansicht, wie sie ist.
- `herdr_app_projekte.py einrichten` bringt eine vorhandene Ticket-Spalte (`openspec-tickets`) mit auf den Stand.
