bump: patch

### Added — Stop-Hook hält veraltete Warte-Hinweise des Leitstands an (#1459)

- Nennt eine Leitstand-Antwort ein Terminal als wartend, das nicht mehr wartet, wird die Antwort angehalten („wartet nicht mehr, Hinweis streichen“). Fail-open.
