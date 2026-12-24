bump: patch

### Fixed — sync-main sichert abweichende unversionierte Dateien (#1559)
- `sync-main` legt unversionierte Dateien, die von main abweichen, beim Sichern in `agentos-reste` beiseite, statt das Nachziehen zu blockieren.
