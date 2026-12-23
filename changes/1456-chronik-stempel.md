bump: patch

### Fixed — Chronik-Dateien machen den Dialog-Nachweis nicht mehr ungültig (#1456)

- Neue Einstellung `adversary_coverage_gate.chronicle_paths` (Liste von Mustern relativ zum Repo, Standard leer): Ändert sich nach der Gegenprüfung nur eine dort benannte Datei wie `stand.md`, bleibt der Nachweis gültig und es wird keine Nachprüfung fällig.
- Code-Dateien sind nie ausgenommen, auch wenn ein Muster auf sie passt; eine gelöschte oder unlesbare Chronik-Datei macht den Nachweis weiter ungültig. Ohne Eintrag bleibt alles wie bisher.
