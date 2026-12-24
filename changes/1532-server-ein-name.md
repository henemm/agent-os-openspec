bump: patch

### Fixed — Cockpit nennt den Server überall „rennwienix“ (#1532)

- Der Hetzner-Server stand im Cockpit als „Server“ und als „rennwienix“, von einem Mac aus sogar doppelt in der
  Auslastung. Er erscheint jetzt je Liste genau einmal und heißt überall „rennwienix“: in der Auslastung, bei
  Sitzungen und Tickets und beim Starten eines Leitstands.
- Die Rechnerliste des Dirigenten bleibt unverändert; „Server“ ist dort weiter der interne Schlüssel.
