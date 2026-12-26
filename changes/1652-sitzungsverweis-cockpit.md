bump: patch

### Fixed — Sitzungsverweis im Cockpit-Text anklickbar (#1652)

- Der Verweis `http://sitzung/<repo>/<ticket>` in einer Leitstand-Antwort, einer Themenkarte oder einem Issue-Stand im Cockpit öffnet jetzt die Sitzung. Bisher galt die Verweis-Erkennung nur für Terminal-Text; das Cockpit zeigt Markdown ohne Klick-Behandlung, nackte oder in Backticks gesetzte Verweise waren dort kein Link.
- `sitzung.js`: `verlinkeVerweise(md)` macht nackte und in Backticks stehende Verweise zu Markdown-Links; `main.js` gibt Klicks darauf an `handleLink` aus `link.js`, andere Links an den Browser.
