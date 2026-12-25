bump: patch

### Fixed — Selbst-/clear bleibt nicht mehr hängen, Leitstand meldet Stillstand (#1613)

- Schlägt `hc keys /clear` fehl (etwa Zeitablauf), liest der Kontext-Helfer die Eingabezeile bis zu `OPENSPEC_KONTEXT_NACHLAUF` Sekunden (Standard 15) weiter; kommt `/clear` verspätet an, drückt er enter wie sonst.
- Kommt nach enter kein SessionStart und steht noch genau `/clear` in der Zeile, wird enter genau einmal wiederholt.
- Scheitert das Leeren endgültig bei unveränderter Marke, übernimmt eine frische Ersatzsitzung (Rückfall aus #1178); bei neuer Eingabe bleibt es beim Zurücknehmen ohne Ersatzsitzung.
- Der Leitstand-Warter meldet eine ruhende Sitzung (`done`/`idle`) mit `openspec.turn=claude` und `openspec.next` nach `OPENSPEC_LEITSTAND_STILLSTAND` Sekunden (Standard 600) genau einmal je Stillstand.
