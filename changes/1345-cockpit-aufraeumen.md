bump: patch

### Fixed — Cockpit räumt nach beantworteter Entscheidung auf (#1345)

- Nach einer im Cockpit beantworteten abgelegten Entscheidung (zugestellt oder schon erledigt) löscht das Cockpit ihre Grundlage-Datei auf dem Rechner der Sitzung, nur den eigenen Pfad `<Kennung>.json`; ein gescheitertes Löschen ändert das Ergebnis nicht.
- Der gemerkte Eintrag der Grundlage im Cockpit wird dabei mit entfernt; Briefings zur Freigabe bleiben unberührt.
