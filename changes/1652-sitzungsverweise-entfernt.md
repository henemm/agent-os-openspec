bump: patch

### Fixed — Sitzungs-Verweise gehen nicht mehr an den PO (#1652, #1683)

- Ursache des Browser-Fehlers belegt: Claude Code im Vollbild (`tui: fullscreen`) fängt in der Herdr-App die Maus ab und öffnet angeklickte Links (OSC 8) selbst im Browser, weil die App `TERM_PROGRAM=ghostty` meldet; der Link-Handler `openspec-cockpit/link.js` bekommt den Klick nie. Nachgestellt mit Claude Code 2.1.352 im PTY: Klick ohne und mit Meta-Taste ruft den Link auf, ohne `ghostty`-Kennung nicht.
- Leitstand-Anweisung (Punkt 7), Meldung von `leitstand_warte_hinweis.py` und Anleitung verlangen den Verweis `http://sitzung/<repo>/<ticket>` nicht mehr; der Leitstand schickt ihn nicht mehr. Befehlssuche und Cockpit-Knopf bleiben.

Nebenbei (#1689): Der Klon-Test aus #280 läuft wieder, wenn der Testordner auf einem eigenen Laufwerk liegt.
