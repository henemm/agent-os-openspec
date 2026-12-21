# Mini-Spec: TAP-Direktive an ok/not-ok-Zeile ist kein Platzhalter (#708)

Befund: `_find_placeholder()` in `core/hooks/tdd_enforcement.py` prüft auch die TAP-Testzeile selbst.
`node --test` hängt bei todo-/skip-Tests die TAP-Direktive an (`not ok 3 - name # TODO Fehler: …`).
Das ist legitimer Runner-Rahmen, matcht aber `_PLACEHOLDER_RE` (`\bTODO\b`); ein echtes RED-Artefakt wird abgelehnt.

## Acceptance Criteria
- **AC-1:** Given eine `not ok`/`ok`-Zeile mit angehängter Direktive `# TODO …` oder `# SKIP …` / When `_find_placeholder` läuft / Then ist das kein Platzhalter-Fund (Ergebnis None).
- **AC-2:** Given ein echter Platzhalter (`TODO` im Testnamen vor der Direktive, `<test_output>`, freie Zeile mit `TODO`/`FIXME`) / When `_find_placeholder` läuft / Then wird er weiterhin gefunden.
- **AC-3:** Given eine Zeile, die keine ok/not-ok-Testzeile ist und `# TODO` enthält / When `_find_placeholder` läuft / Then wird sie weiterhin gefunden.

## Was darf sich nicht ändern
- Fehler-Evidenz-Prüfung (`_FAILURE_RE`) läuft weiter auf dem Originalinhalt.
- Bestehende Zitat-Regeln (#262, #421, #508) bleiben unverändert.

## Manuelle Test-Schritte
Automatisiert in `tests/test_tdd_enforcement_tap_directive_708.py`.

## Inline-Test (wird während Implementierung geschrieben)
- [ ] Direktive TODO/SKIP an Testzeile wird ignoriert
- [ ] Echte Platzhalter bleiben erkannt
