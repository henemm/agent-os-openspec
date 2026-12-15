# Mini-Spec: dirigent-cron-rechner-panes (Issue #943)

Abnahme von #943 (Kommentar 2026-12-15): Soll 1 wirkt, Soll 2 und Soll 3 nicht ganz.
Dieser Fix schließt die zwei Lücken. Der Echtlauf mit einer PO-Frage bleibt ein Nachweis
nach der Auslieferung, sobald ein Fall vorkommt, den nur der PO entscheiden kann.

## Scope

- In: `lage_uebersicht._machines()` (Rechnerliste unabhängig vom Arbeitsverzeichnis),
  `dirigent_dienst._starten` und `_zustand_lesen` (Pane der gestarteten Sitzung merken),
  `dirigent_po._panes()` (diese Panes mitprüfen), Tests, CHANGELOG, Patch-Version.
- Out: Meldungstexte, Fragesitzung, Takt-Zeiten, andere Dirigent-Module.

## Risiko

Datenverlust: Nein (schließt nur Bereiche ohne Claude-Agent, wie bisher). Sicherheit: Nein.
Kundenwirkung: Nein (interner Dienst).

## Was ändert sich

1. `_machines()` liest `herdr.plan_pane.machines` zuerst wie bisher; ist die Liste leer
   (Cron startet im Home-Verzeichnis, `find_project_root` findet keine Config), fällt sie auf
   die `config.yaml` im Wurzelordner des Plugins/Repos neben `core/hooks` zurück.
2. `_starten` übergibt ein `info`-Dict an `start_session_remote` und legt bei Erfolg
   `zustand["starts"]["<rechner>|<pane>"] = {"ts": jetzt}` ab; `_zustand_lesen` behält
   `starts` und wirft Einträge älter als 7 Tage weg.
3. `dirigent_po._panes()` nimmt diese Schlüssel hinzu; der bestehende Zwei-Takt-Ablauf
   (`_pruefen`) schließt sie, wenn kein Claude-Agent mehr dort ist, und protokolliert.

## Acceptance Criteria

- **AC-1:** Mit leerem Ergebnis von `plan_pane_settings()` (Arbeitsverzeichnis ohne Config)
  liefert `lage_uebersicht._machines()` die Rechner aus der `config.yaml` des Repos
  (enthält `iMac`); mit gefüllter Liste bleibt das Ergebnis unverändert.
- **AC-2:** `_starten` speichert bei erfolgreichem Start die Pane als `rechner|pane` in
  `zustand.json` unter `starts`; bei Fehlschlag wird nichts gespeichert.
- **AC-3:** `dirigent_po._panes()` enthält die in `starts` gemerkten Schlüssel, und
  `verwaiste()` schließt eine solche Pane ohne Claude-Agent erst im zweiten Takt und
  protokolliert `verwaist_schliessen`; mit lebendem Agenten bleibt sie offen.
- **AC-4:** `_zustand_lesen` behält frische `starts`-Einträge und entfernt solche älter als
  7 Tage; ein altes `zustand.json` ohne `starts` wird fehlerfrei gelesen.

## Test Plan

Unit-Tests in `tests/test_dirigent_cron_rechner_943.py` (zuerst rot): AC-1 mit
`plan_pane_settings` gemockt auf leer, Arbeitsverzeichnis in `tmp_path`; AC-2 bis AC-4 mit
gemocktem `herdr_bridge` und eigenem Datenordner. Danach `pytest -n 4` über die
Dirigent-Tests.

## Definition of Done

Neue Tests grün, bestehende Dirigent-Tests grün, CHANGELOG-Eintrag, Patch-Version erhöht,
PR gemergt und Version veröffentlicht.
