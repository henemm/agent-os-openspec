bump: patch

### Fixed — Verteilen trotz belegter SSH-Weiterleitung, keine Kette von Folgeläufen (#1403, #1397)

- Das Verteilen auf andere Rechner scheitert nicht mehr, wenn deren SSH-Konfiguration eine schon belegte Weiterleitung fordert (#1403).
- Eine nicht löschbare Auftragsdatei startet keine Folgeläufe mehr (#1397).
