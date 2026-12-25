bump: minor

### Removed — Rollen-Sitzungen /klaeren, /bauen, /pruefen entfernt (#1615)

- Die ungenutzten Rollenbefehle `/klaeren`, `/bauen` und `/pruefen` (#1158) samt Skills, Alias-Kopien und `docs/befehle/rollen.md` sind entfernt; die Arbeit läuft wie gewohnt über `/00-intake` bis `/60-validate`.
- `workflow.py` wertet das State-Feld `ablauf` nicht mehr aus: alte Stände mit `ablauf=rollen` laufen mit den normalen Befehlen weiter, `chain` stoppt nicht mehr wegen einer Rolle, und `ablauf` ist nach der Freigabe kein gesperrtes Feld mehr.
- Die Übergabe-Datei enthält den Abschnitt „Testen“ nicht mehr.
- Migration: `setup.py --refresh-aliases` bzw. der Start-Hinweis löscht markierte Alias-Kopien `klaeren.md`, `bauen.md`, `pruefen.md`; unmarkierte, projekteigene Befehle gleichen Namens bleiben.
