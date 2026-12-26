bump: patch

### Fixed — Plugin-Aufräumer wiederholt das Löschen bei „Directory not empty“ (#1664)
- Beim Neustart schrieb ein anderer Prozess noch in einen Fassungsordner; der Lauf endete mit Exit 1. Das Löschen wird jetzt bis zu dreimal versucht.
