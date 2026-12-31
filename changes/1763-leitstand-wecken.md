bump: minor

### Added — Leitstand wird geweckt, wenn sein Ziel steht, und benachrichtigt den PO (#1763)

- Bleibt eine Frage an den PO 5 Minuten unbeantwortet (`OPENSPEC_LEITSTAND_PUSH`), wird der Leitstand zu genau einer `PushNotification` aufgefordert, nach drei Stunden höchstens zu einer zweiten. Über alle Fragen liegen mindestens 30 Minuten dazwischen, ohne Eingabe des PO kommen höchstens vier in 24 Stunden.
- Ruht der Leitstand bei offenem Ziel, ohne Frage und ohne arbeitende Sitzung, heißt die Weckmeldung „Ziel steht: was blockiert?“, danach in wachsendem Abstand (30 Minuten, 1 Stunde, 2 Stunden, dann alle 4 Stunden).
- `OPENSPEC_LEITSTAND_PO=0` schaltet beides ab.

### Fixed — „Plätze frei“ ohne startbares Teil (#1763)

- Die Auslastungsprüfung las die startbaren Teile mit `gh issue list --json parent`; gh 2.46 kennt das Feld nicht, deshalb weckte sie alle 30 Minuten. Sie liest jetzt über `gh api`; ist auch das nicht lesbar, meldet sie es einmal.
