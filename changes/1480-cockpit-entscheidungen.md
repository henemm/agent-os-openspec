bump: patch

### Fixed — Cockpit zählt beantwortete Entscheidungen nicht mehr mit (#1480)

- Ein Leitstand, der nur auf eine laufende Arbeitssitzung desselben Tickets verweist („Tippe approved in die Arbeitssitzung zu #N“), erzeugt keine eigene Karte mehr; fragt die Arbeitssitzung wirklich, hat sie ihre eigene.
- Eine Freigabe, die der Hook schon angenommen hat („Freigabe gilt; die Umsetzung läuft in einer frischen Sitzung weiter.“), bleibt nicht mehr als offene Karte stehen, auch nicht über das Label `openspec.turn`.
- Ein lokaler Kurzbefehl wie `/reload-plugins` nach der Fußzeile verdeckt sie nicht mehr; die Fußzeile davor gilt weiter.
