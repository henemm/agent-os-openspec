bump: patch
### Fixed — Grüne Ampel gibt die Spec in jedem Modus selbst frei (#1497)
- `auto-approve` und die Ampel-Prüfung gelten auch im Modus manual; der PO tippt bei grüner Ampel kein `approved` mehr.
- `set-briefing` meldet die Spec bei grüner Ampel nicht mehr dem Leitstand; Texte (`30-write-spec`, Leitstand, PO-Briefer, `docs/bedienung.md`) ziehen mit.
