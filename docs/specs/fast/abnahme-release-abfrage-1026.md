# Mini-Spec: Abnahme findet das juengste Release unabhaengig von der Versionsnummer (#1026)

Epic #894. Befund: Bei #1021 meldete die Abnahme-Vorpruefung "kein Release nach dem Merge",
obwohl 4.48.100 sechzehn Sekunden nach dem Merge veroeffentlicht war. Ursache:
`dirigent_abnahme.letztes_release` liest `releases?per_page=10` und nimmt das Maximum von
`published_at`; die REST-Liste ist nicht nach Zeit sortiert und fuehrt 4.48.100 nicht unter
den ersten zehn Eintraegen.

Loesung: Abfrage per `gh api graphql`, `releases(first: 100, orderBy: {field: CREATED_AT,
direction: DESC})` mit `publishedAt` und `isDraft`; Ergebnis ist das juengste `publishedAt`
der Nicht-Entwuerfe. Am 16.12.2026 gegen das Repo geprueft: erster Treffer 4.48.100.

Verworfen: `releases/latest` (liefert ebenfalls 4.48.100, uebergeht aber Vorab-Versionen und
antwortet ohne Release mit 404) und alle Seiten der REST-Liste lesen (mehrere Aufrufe je Lauf,
wachsend mit jedem Release).

## Scope
- Betroffen: `core/hooks/dirigent_abnahme.py` (nur `letztes_release`), neuer Test
  `tests/test_dirigent_abnahme_release_1026.py`, `CHANGELOG.md` und Versionsnummer.
- Nicht betroffen: Bewertung in `vorpruefung`, Abnahme-Sitzung, Zaehlung der Versuche.

## Acceptance Criteria
- **AC-1:** Given ein Repo, dessen juengstes Release in der REST-Liste nicht unter den ersten zehn steht / When `letztes_release` laeuft / Then fragt es nach Erstellzeit absteigend sortiert ab und liefert den Veroeffentlichungszeitpunkt dieses juengsten Release.
- **AC-2:** Given die Antwort enthaelt einen Entwurf oder ein spaeter veroeffentlichtes aelteres Release / When `letztes_release` laeuft / Then zaehlen Entwuerfe nicht und das groesste `publishedAt` gewinnt.
- **AC-3:** Given ein Repo ohne veroeffentlichtes Release / When `letztes_release` laeuft / Then liefert es `None` und wirft keinen Fehler.
- **AC-4:** Given die Abfrage scheitert (gh-Fehler oder GraphQL-Fehler) / When die Vorpruefung laeuft / Then wird der Fehler protokolliert und das Issue weder geoeffnet noch als "nicht erreicht" gezaehlt.

## Was darf sich nicht aendern
- Signatur `letztes_release(repo) -> float | None` und die Bewertung in `vorpruefung`.
- Ein tatsaechlich fehlendes Release bleibt nach 30 Minuten ein Befund.

## Test Plan
- Automatisierte Tests in `tests/test_dirigent_abnahme_release_1026.py`, gh-Antwort als Attrappe.
- Bestehende Abnahme- und Dirigent-Tests bleiben gruen.

## Manuelle Test-Schritte
1. Automatisierter Test `tests/test_dirigent_abnahme_release_1026.py` (gh-Antwort als Attrappe).
2. `letztes_release` einmal echt gegen dieses Repo aufrufen: Zeitpunkt entspricht dem juengsten Release.
3. Nach der Auslieferung #1021 schliessen.

## Inline-Test (wird waehrend Implementierung geschrieben)
- [ ] AC-1 bis AC-3: Zeitpunkt aus der sortierten Antwort, Entwurf ignoriert, leere Liste `None`
- [ ] AC-4: gh-Fehler wird als Ausnahme weitergereicht, die Vorpruefung zaehlt keinen Versuch

## Definition of Done
- [ ] AC-1 bis AC-4 durch automatisierte Tests belegt
- [ ] Echter Aufruf liefert den Zeitpunkt des juengsten Release
- [ ] CHANGELOG und Version erhoeht, ausgeliefert
