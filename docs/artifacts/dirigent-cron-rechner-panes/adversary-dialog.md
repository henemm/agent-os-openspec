# Adversary Dialog — dirigent-cron-rechner-panes
Spec: docs/specs/fast/dirigent-cron-rechner-panes.md
Datum: 2026-12-15 20:31

## Checkliste
- [x] **AC-1:** Mit leerem Ergebnis von `plan_pane_settings()` (Arbeitsverzeichnis ohne Config) liefert `lage_uebersicht._machines()` die Rechner aus der `config.yaml` des Repos (enthält `iMac`); mit gefüllter Liste bleibt das Ergebnis unverändert.
- [x] **AC-2:** `_starten` speichert bei erfolgreichem Start die Pane als `rechner|pane` in `zustand.json` unter `starts`; bei Fehlschlag wird nichts gespeichert.
- [x] **AC-3:** `dirigent_po._panes()` enthält die in `starts` gemerkten Schlüssel, und `verwaiste()` schließt eine solche Pane ohne Claude-Agent erst im zweiten Takt und protokolliert `verwaist_schliessen`; mit lebendem Agenten bleibt sie offen.
- [x] **AC-4:** `_zustand_lesen` behält frische `starts`-Einträge und entfernt solche älter als 7 Tage; ein altes `zustand.json` ohne `starts` wird fehlerfrei gelesen.

## Dialog

### Runde 1
**Adversary:** Beweise je AC gefordert (Tests im venv, Randfälle kaputtes zustand.json, falsches ts, Fehlschlag, leere Config, erster Takt darf nicht schließen).
**Implementierer:** 9/9 neue Tests grün, `-k "dirigent or lage"` 297 passed. 
Code reference: core/hooks/lage_uebersicht.py:217
Code reference: core/hooks/dirigent_dienst.py:299
Code reference: core/hooks/dirigent_po.py:135
Code reference: core/hooks/dirigent_dienst.py:207 

### Runde 2
**Adversary:** Randfälle ausgeführt: kaputte/fehlende Config -> [], ts String/None/Nicht-Dict verworfen, erster Takt schließt nicht, lebender Agent bleibt offen. Alle 4 Punkte bewiesen. Hinweis (LOW): geschlossene Panes bleiben bis 7 Tage in starts, harmlos.
**Implementierer:** Keine Änderung nötig. 
Code reference: core/hooks/dirigent_po.py:145
Code reference: core/hooks/dirigent_dienst.py:233

## Herkunft der Vorbedingungen

Keine externen Vorbedingungen; Daten stammen aus zustand.json und config.yaml im Repo.

## Verdict
VERDICT: VERIFIED

## Geprüfte Dateien

- sha256:103640cb69935d0fd6118f166d85a2e22860d949ec6e2ce5420550b5d00f1cbb  core/hooks/dirigent_dienst.py
- sha256:10c6f54027786b818568c9313f0e71ad211f97c6ccaabfe52bcf7275a80d80b2  core/hooks/dirigent_po.py
- sha256:43cf89d35bcf97d0992a90b6b6b9aae0c36bc2075fadd5300370afb231998461  core/hooks/lage_uebersicht.py

## Prüfbasis

- base: 2043bde3e76c66e68414face4205f0fd8c122771
- blob:eef264496a6a2d4ba635b1047774de2ddddb9e82  core/hooks/dirigent_dienst.py
- blob:d4912128f701c4e3c5ecd171eebc9e25bc625582  core/hooks/dirigent_po.py
- blob:9e7a2dd2a5e51e634e98ab0429c0a20a0d979cc2  core/hooks/lage_uebersicht.py
- fp:4913b5789331a3d01d6119f1583180e41eef7f751f9a8696d5f0c6c1795f721e  core/hooks/dirigent_dienst.py
- fp:0867e66e43baa8d538fc0bdced2b0637fbd7d8eb421539ce25d8040a155b3f63  core/hooks/dirigent_po.py
- fp:d241d945e09fcdc4ddf997bcdc11d51acec1fd725af80cdbdf9e8afe34069b0d  core/hooks/lage_uebersicht.py
