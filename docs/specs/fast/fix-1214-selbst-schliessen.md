# Mini-Spec: Sitzung schließt sich nach korrektem Abschluss selbst (#1214, Teil von #1149)

## Befund (Issue #1214, 18.12.2026)

- In der neuen Herdr-App blieben 26 beendete Sitzungen mit längst geschlossenen Aufgaben stehen. Die Anweisung „Sitzung schließt sich selbst“ ist nur auf das alte herdr (`herdr workspace close`) zugeschnitten; drei Sitzungen kündigten das Aufräumen an und taten es nicht.
- Laut `hc --skill`: „Once work is accepted: hc kill, then hc rm“.
- Zuschnitt: dieses Issue liefert nur das Selbst-Schließen per Code. Das Netz im Dirigenten und das Wegräumen eigener Helfer ist #1221.

## Lösung

1. Neuer Zugende-Hook `core/hooks/herdr_selbst_schliessen.py` nach Vorbild `herdr_needs_you.py` (#1176), registriert in `hooks/hooks.json` (Stop und UserPromptSubmit).
2. Der Hook greift nur, wenn: neue App (`HC_TERMINAL_ID`), interaktive Sitzung, Framework an, letzte Fußzeile „✅ Erledigt“, die Sitzung Issues trägt, ein aktiver Workflow im Endzustand `done` ist (falls es einen gibt) und jedes Issue der Sitzung laut GitHub CLOSED ist.
3. Dann setzt er eine Marke je Terminal und startet einen losgelösten Schließer. `UserPromptSubmit` setzt eine neue Marke und bricht ihn so ab.
4. Der Schließer wartet, bis das eigene Terminal `done`/`idle` meldet, dann 20 s Abstand, prüft Marke und Zustand erneut, danach `hc kill <t>` und `hc rm <t>`, prüft per `hc get`, dass das Terminal nicht mehr da ist, und schreibt eine Protokollzeile.
5. Abschalten mit `OPENSPEC_SELBST_SCHLIESSEN=0`. Fehler führen nie zur Sperre (fail-open).

Verworfen: nur Anweisung in Skills (drei Sitzungen taten es nicht). Würde kippen, wenn der Dirigent alle Sitzungen führt und das Netz (#1221) allein genügt.

## Scope

- **Affected Files:** `core/hooks/herdr_selbst_schliessen.py` (neu), `hooks/hooks.json`, `docs/bedienung.md`, CHANGELOG, Version; Tests `tests/test_herdr_selbst_schliessen_1214.py`
- **Estimated Changes:** ~150 LoC App-Code

## Acceptance Criteria

- **AC-1:** Given eine interaktive Sitzung in der neuen Herdr-App, letzte Fußzeile „✅ Erledigt“, Workflow im Endzustand `done` und alle Issues der Sitzung CLOSED / When der Zug endet und das Terminal `done`/`idle` meldet / Then entfernt der Schließer nach 20 s das eigene Terminal per `hc kill` und `hc rm` und bestätigt per `hc get`, dass es weg ist.
- **AC-2:** Given ein Issue der Sitzung ist noch offen, der Workflow nicht im Endzustand `done`, die Fußzeile nicht „✅ Erledigt“ (auch nur im Zitat oder Codeblock) oder die Sitzung trägt keine Issues / When der Zug endet / Then bleibt das Terminal stehen und es wird nichts gestartet.
- **AC-3:** Given ein Schließer wartet / When der PO eine neue Eingabe macht (`UserPromptSubmit`) oder ein neuer Zug beginnt / Then bricht der Schließer ab und entfernt nichts.
- **AC-4:** Given altes herdr, keine Herdr-App, kein Terminal, nicht interaktive Sitzung, abgeschaltetes Framework oder `OPENSPEC_SELBST_SCHLIESSEN=0` / When der Zug endet / Then endet der Hook mit Exit 0 ohne Ausgabe und ohne Schließer.
- **AC-5:** Given `hc`, `gh` oder die Statusabfrage fehlen oder schlagen fehl / When der Hook oder der Schließer läuft / Then wird nichts entfernt, der Hook endet mit Exit 0 und blockiert nie.
- **AC-6:** Given nur das eigene Terminal ist betroffen / When der Schließer läuft / Then bleiben alle anderen Terminals, auch die der Vorgängerin und anderer Sitzungen, unberührt.

## Was darf sich nicht ändern

- Altes herdr und seine Schließregeln, `herdr_needs_you.py`, `footer_gate.py`, `klartext_gate.py`.
- Kein Gate und keine Sperre; Phasen- und Freigabelogik unverändert.

## Manuelle Test-Schritte

Führt Claude selbst aus: Wegwerf-Sitzung mit installiertem Stand und geschlossenem Wegwerf-Issue; nach „✅ Erledigt“ verschwindet das Terminal aus `hc ls`; mit offenem Issue bleibt es.

## Inline-Test (wird während Implementierung geschrieben)

- [ ] Tests für AC-1 bis AC-6 mit simuliertem `hc`/`gh`

## Test Plan

Unit-Tests mit simuliertem `hc` und `gh` (AC-1 bis AC-6), danach Durchlauf in einer Wegwerf-Sitzung der neuen App mit dem installierten Stand.

## Definition of Done

- Alle Tests grün, Durchlauf in der Wegwerf-Sitzung belegt (Terminal verschwindet bzw. bleibt).
- `docs/bedienung.md`, CHANGELOG und Version aktualisiert; #1214 geschlossen, Folgearbeit in #1221.
