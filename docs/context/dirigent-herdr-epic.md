# Notizen für /50-implement #1150 (aus der Spec-Sitzung t27)

- Neu `core/hooks/dirigent_herdr.py` (Ziel ≤250 Zeilen). Wiederverwenden: `dirigent._soll(dirigent_dienst.repo_ordner(repo), epic)`, `dirigent._bereit(soll, belegt)`, `dirigent._erledigt`, `lage_uebersicht.repo_from_path`.
- Alter Dirigent führt Epic: Schlüssel `epic:<repo>#<E>` bzw. `<repo>#<N>` in `kette:…` in `~/.openspec/dirigent/lagebild.json` (`vorhaben[].schluessel`, `zeitpunkt`; Server verteilt es, ≥15 Min = veraltet) oder lokaler `auftraege.json`. Ordner: `dirigent_dienst.ordner()`. Je Runde prüfen.
- Start: `hc run --bg --no-parent --outlive-parent --no-notify --cwd <repo> --label openspec.dirigent_ticket=<repo>#<N> --label openspec.epic=<repo>#<E> --label openspec.ticket=<N> --label herdr.space=<eigener> -- claude "/00-intake #<N> …nur diese Aufgabe…"` (ohne Shell). Eigenes Label `openspec.dirigent_ticket`, weil die Hooks `openspec.ticket` überschreiben oder leeren.
- Lesen: `hc ls --label k=v` liefert keine Labels, aber address/cwd/status; `hc get <t>` liefert labels, argv, created_ms, status.state. Übergabe-Nachfolgerin erkennbar an `OPENSPEC_HANDOFF_PREV_PANE=<t>` in argv; dann per `hc label` übernehmen.
- Ein Platz: belegt durch lebendes Terminal; Sitzung zu geschlossenem Issue, die ruht, hält den Platz nicht.
- Aufwachen: `hc events` lesen, spätestens alle 60 s neu planen. Eigenes Label `openspec.dirigent=<repo>#<E>`, bei zweien gewinnt die kleinere Nummer.
- Vorhandener hc-Aufruf mit Zeitlimit: `herdr_app._call`, `herdr_app.info`.
