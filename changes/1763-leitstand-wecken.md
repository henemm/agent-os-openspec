bump: minor

### Added — Leitstand wird geweckt, wenn sein Ziel steht, und benachrichtigt den PO (#1763)

- Bleibt eine Frage an den PO 5 Minuten unbeantwortet (`OPENSPEC_LEITSTAND_PUSH`), wird der Leitstand zu genau einer `PushNotification` aufgefordert, nach drei Stunden höchstens zu einer zweiten.
- Ruht der Leitstand bei offenem Ziel, ohne Frage und ohne arbeitende Sitzung, heißt die Weckmeldung „Ziel steht: was blockiert?“, in wachsendem Abstand.

### Fixed — „Plätze frei“ ohne startbares Teil (#1763)

- Die Auslastungsprüfung las die startbaren Teile mit `gh issue list --json parent`; gh 2.46 kennt das Feld nicht, deshalb weckte sie alle 30 Minuten. Sie liest jetzt über `gh api`; ist auch das nicht lesbar, meldet sie es einmal.
