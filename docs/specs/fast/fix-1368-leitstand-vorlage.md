# Mini-Spec: Leitstand-Vorlage wird bei jeder Plugin-Aktualisierung neu erzeugt (#1368)

Ursache: `scripts/herdr_app_leitstand.py einrichten` lief nur von Hand. Nach einer Auslieferung blieben
`~/.config/herdr-core/templates/leitstand.md` und `leitstand-agent.json` auf altem Stand (altes Freigabeverbot).

Lösung: `core/hooks/plugin_refresh.py update` ruft nach der Aktualisierung das Skript der neuesten
Installation auf (`sync_leitstand`). `run` verteilt `update` auf alle erreichbaren Rechner.

## Scope
- `core/hooks/plugin_refresh.py` (eine Funktion, ein Aufruf), neue Testdatei, CHANGELOG, Version, CLAUDE.md-Version, Skills-Sync

## Acceptance Criteria
- **AC-1:** Given eine installierte Plugin-Version mit `scripts/herdr_app_leitstand.py` / When `update` läuft / Then wird `einrichten` aus der Installation mit der höchsten Version aufgerufen.
- **AC-2:** Given kein Skript oder keine Installationsliste / When `update` läuft / Then kein Absturz, Ergebnis `False`.
- **AC-3:** Given ein fehlschlagendes Skript / When `update` läuft / Then bleibt der Rest der Aktualisierung unberührt (Exit 0).

## Was darf sich nicht ändern
- Ablauf von Aktualisierung, Aufräumen und Reload.

## Manuelle Test-Schritte
1. Keine; alles automatisiert.

## Inline-Test
- [ ] `tests/test_plugin_refresh_leitstand_1368.py`

## Test Plan
- Neue Tests (AC-1, AC-2), dazu `tests/test_plugin_refresh_746.py`.

## Definition of Done
- Tests grün, Release 4.112.5 veröffentlicht, Vorlagen auf iMac und MacBook Pro aktuell.
