bump: patch

### Changed — Texte und Einstellungen des alten herdr bereinigt (#1387)

- Rollenbefehle `/bauen`, `/klaeren`, `/pruefen` schließen die eigene Sitzung nur noch mit `hc kill <eigenes Terminal>`.
- `/60-validate` und `/80-workflow` nennen beim Start der Folgesitzung nur noch den eigenen Arbeitsbereich, keinen Tab-/Split-Rückfall mehr.
- Der Start-Hinweis kennt nur noch neue Herdr-App oder gewöhnliches Terminal; der Zweig mit Befehlen des alten herdr ist entfernt.
- `config.yaml`: wirkungsloser Block `herdr.auto_clear` gestrichen, Kommentar zur Sidebar-Meldung ohne alten Befehl; Doku, Docstrings und Tests ohne `OPENSPEC_HERDR_AUTO_CLEAR`.
