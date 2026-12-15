# Mini-Spec: Test-Simulatoren nach Ticket-Abschluss löschen (#939)

## Acceptance Criteria
- **AC-1:** Given ein Workflow mit Issue-Nummer N legte Simulator-Geräte mit eigenem Namen an (Name enthält Workflow-Name oder `issue<N>`/`feat<N>`) / When der Workflow auf phase8_complete wechselt / Then werden diese Geräte per `xcrun simctl delete` gelöscht, sofern sie nicht gebootet sind und ihr Name nicht auch zu einem anderen aktiven Workflow gehört (dann bleibt das Gerät stehen).
- **AC-2:** Given Standardgeräte (Name gleich Gerätetyp-Name, z. B. "iPhone 17 Pro") und gebootete Geräte / When aufgeräumt wird / Then bleiben sie unangetastet, auch bei passendem Namen.
- **AC-3:** Given ein Gerät mit eigenem Namen, das seit mehr als 3 Tagen nicht benutzt wurde (maßgeblich ist die letzte Nutzung `lastUsedAt` laut simctl; fehlt sie, wird nie gelöscht), nicht gebootet ist und zu keinem aktiven Workflow gehört / When aufgeräumt wird / Then wird es gelöscht; jüngere oder aktiven Workflows zugeordnete Geräte bleiben.
- **AC-4:** Given kein `xcrun` (Linux, Cloud) oder ein Fehler im Aufräumen / When phase8_complete erreicht wird / Then wird der Abschluss nie blockiert (Meldung höchstens als Hinweis).

## Was darf sich nicht ändern
- Der Phasenwechsel und `complete` laufen unverändert; Simulator-Systeme, DerivedData, Zeitmaschinen-Kopien werden nicht angefasst.

## Manuelle Test-Schritte
1. Keine manuellen Schritte; Tests mit simuliertem `simctl` (Pytest).

## Inline-Test (wird während Implementierung geschrieben)
- [ ] tests/test_sim_cleanup_939.py: Auswahl (Workflow-Zuordnung, Standard, gebootet, Alter, aktive Workflows, Gerät gehört auch anderem aktiven Workflow) und Löschaufruf (AC-1 bis AC-3).
- [ ] AC-4: Test ohne `xcrun` und mit simctl-Fehler: Abschluss läuft durch, nichts wird gelöscht.
