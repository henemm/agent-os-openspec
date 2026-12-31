bump: minor

### Added — Prüffenster für die Herdr-App mit echtem Klick und echter Taste (#1772)

- `python3 scripts/herdr_fenster.py starten <schritte.txt>` spielt die Linux-Fassung der Herdr-App auf einem GitHub-Rechner mit virtuellem Bildschirm durch, mit dem Stand der Arbeitskopie, und holt Bilder und Protokoll. Kein Fenster auf den Macs (#1514).
- Behoben, damit gefunden: Bilder groß ansehen (#1311, #1448, #1693) scheiterte in der App immer, weil der Mod `TextEncoder` nutzte, das es dort nicht gibt. Belegt unter Linux im Prüffenster, auf dem Mac noch offen (#1693).
