# Mini-Spec: Abnahme: formale Luecken zaehlen nicht als gescheitertes Ziel (#944)

Epic #894. Befund: Die zweite Abnahme von #926 endete allein durch die Vorpruefung
(`dirigent_abnahme.vorpruefung`, offene Kaestchen in `## Definition of Done`) mit
"nicht erreicht". Das Ziel wurde nie geprueft, der Versuch zaehlte, das Issue ging an den PO.
Ursache: `vorpruefung` liefert fuer offene Kaestchen `befund`; `_geschlossen` ruft darauf
`_nicht_erreicht(..., selbst=True)` auf (Befund-Kommentar, Issue oeffnen, `versuche + 1`).

## Acceptance Criteria
- **AC-1:** Given ein geschlossenes Issue mit gemergtem PR, dessen Spec offene Kaestchen unter
  "Definition of Done" hat / When die Vorpruefung laeuft / Then liefert sie die Art `hinweis`
  (nicht `befund`) mit dem Text der offenen Kaestchen; echte Befunde (PR nicht gemergt, Release
  fehlt) bleiben `befund`, `warten` und `kein_pr` bleiben unveraendert.
- **AC-2:** Given Art `hinweis` / When der Dirigent das Issue verarbeitet / Then startet er die
  Abnahme-Sitzung, oeffnet das Issue nicht, schreibt keinen "nicht erreicht"-Kommentar und
  erhoeht `versuche` nicht; der Status wird `laeuft`.
- **AC-3:** Given der Auftrag der Abnahme-Sitzung bei `hinweis` / When er erzeugt wird / Then
  nennt er die offenen Kaestchen als Hinweis: Ziel am laufenden Stand pruefen, Kaestchen mit
  Beleg im Ergebniskommentar nachtragen, formale Luecken allein sind kein Grund fuer "nicht
  erreicht".
- **AC-4:** Given ein Issue mit `hinweis` und bereits einem gezaehlten Versuch / When die
  Abnahme "erreicht" meldet / Then bleibt der Zaehler unveraendert und es gibt kein
  Wieder-Oeffnen durch die Vorpruefung (kein Weg in Status `po` allein durch Kaestchen).

## Was darf sich nicht aendern
- Echte Vorpruefungs-Befunde (nicht gemergt, Release fehlt nach 30 Minuten) zaehlen weiter als
  Versuch und oeffnen das Issue.
- Zweimal inhaltlich "nicht erreicht" fuehrt weiter zum Status `po`.
- Der Ablauf unabhaengig von der Workflow-Phase: die Vorpruefung liest nur PR und Spec, daher
  gilt die Aenderung gleich fuer Issues, die in phase3, phase6, phase6b oder phase7 endeten.

## Manuelle Test-Schritte
1. Automatisierte Tests in `tests/test_dirigent_abnahme_915.py` (Fall `dod_offen` neu gefasst).
2. Nachspielen mit den Daten von #926: Vorpruefung mit der gemergten Spec liefert `hinweis`.

## Inline-Test (wird waehrend Implementierung geschrieben)
- [ ] `vorpruefung` Art `hinweis` bei offenen Kaestchen, `befund` sonst unveraendert
- [ ] Dirigent startet Sitzung statt zu oeffnen, `versuche` bleibt 0, Auftrag nennt Hinweis
- [ ] AC-4: Issue mit `versuche` = 1 und `hinweis`: nach Ergebnis "erreicht" bleibt `versuche` = 1, Status `erreicht`, kein Oeffnen, kein Status `po`

## Scope
- `core/hooks/dirigent_abnahme.py` (Vorpruefung, `_geschlossen`, `auftrag_text`, `_starten`)
- `tests/test_dirigent_abnahme_915.py` (Fall `dod_offen`) plus neue Tests
- CHANGELOG, Version

## Definition of Done
- [ ] Tests gruen (Unit, rot vor gruen)
- [ ] Altfall #926 mit den echten Daten nachgespielt
- [ ] CHANGELOG und Version aktualisiert

## Test Plan
- Unit: `vorpruefung` (hinweis/befund/warten/kein_pr), Dirigent-Lauf mit `Welt`-Fixture:
  Sitzung startet, nichts oeffnet, `versuche` bleibt, Auftrag enthaelt den Hinweis.
- AC-4: Lauf mit Vorstand `versuche` = 1, Spec mit offenen Kaestchen, Sitzung meldet "Abnahme: erreicht"; geprueft: Zaehler, Status, keine Oeffnung.
- Regression: bestehende Faelle `nicht_gemergt` und `release_fehlt` unveraendert.
