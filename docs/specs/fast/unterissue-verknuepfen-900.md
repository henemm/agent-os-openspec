# Mini-Spec: unterissue-verknuepfen-900 (Issue #900)

Anlass: Beim Epic #894 standen die Schritte nur mit „Teil von #894“ im Text, hingen aber nicht als
Unter-Issue am Epic; die Seitenleiste (liest GitHub-Unter-Issues) zeigte sie nicht. Statt Vorsatz
eine Mechanik: Nach `gh issue create` verknüpft eine PostToolUse-Prüfung in `post_bash.py` das neue
Issue automatisch.

## Scope

- In: `core/hooks/post_bash.py` (neue Funktion, Aufruf in `main`), Test `tests/test_unterissue_verknuepfen_900.py`,
  CHANGELOG, Patch-Version.
- Out: `dirigent.py` (#895), nachträgliche Verknüpfung bestehender Issues, andere Hooks.

## Acceptance Criteria

- **AC-1:** Nach `gh issue create`, dessen Titel, `--body` oder `--body-file` „Teil von #N“ oder „Part of #N“
  (ohne Beachtung der Groß-/Kleinschreibung) enthält, wird das neue Issue (Nummer aus der ausgegebenen Issue-URL)
  per GitHub-Sub-Issue-API unter #N gehängt.
- **AC-2:** Schlägt das Verknüpfen fehl (API-Fehler, Issue-ID nicht ermittelbar), meldet der Hook das als
  Hinweis an Claude (additionalContext) mit Issue-Nummer und Epic; nichts wird verschluckt, der Exit-Code bleibt 0.
- **AC-3:** Ein Kommando ohne `gh issue create`, ohne „Teil von #N“ oder ohne Issue-URL in der Ausgabe
  löst keinen API-Aufruf aus.
- **AC-4:** Gelingt das Verknüpfen, meldet der Hook das in einer Zeile („#M als Unter-Issue von #N verknüpft“).

## Nebenwirkungen

Geänderte Dateien: `post_bash.py`, ein Testfile, CHANGELOG, `plugin.json`. Neue GitHub-Schreibaktion
(Sub-Issue-Verknüpfung), nur bei ausdrücklichem „Teil von #N“ im selben Befehl. Keine neuen Abhängigkeiten.

## Test Plan

Unit-Tests in `tests/test_unterissue_verknuepfen_900.py` mit gemocktem `gh`-Aufruf: Treffer („Teil von #N“, „Part of #N“,
Body-Datei), Kein-Treffer-Fälle (AC-3), API-Fehler → Hinweis (AC-2), Erfolg → Meldung (AC-4). Zuerst rot, dann grün.

## Definition of Done

Tests grün, `pytest -n 4` ohne neue Fehler, CHANGELOG und Version angehoben, PR gemergt und Version veröffentlicht.
