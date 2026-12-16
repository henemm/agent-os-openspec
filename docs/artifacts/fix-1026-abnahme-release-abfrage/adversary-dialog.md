# Adversary Dialog — fix-1026-abnahme-release-abfrage
Spec: docs/specs/fast/abnahme-release-abfrage-1026.md
Datum: 2026-12-16

## Checkliste
- [x] **AC-1:** Given ein Repo, dessen juengstes Release in der REST-Liste nicht unter den ersten zehn steht / When `letztes_release` laeuft / Then fragt es nach Erstellzeit absteigend sortiert ab und liefert den Veroeffentlichungszeitpunkt dieses juengsten Release.
- [x] **AC-2:** Given die Antwort enthaelt einen Entwurf oder ein spaeter veroeffentlichtes aelteres Release / When `letztes_release` laeuft / Then zaehlen Entwuerfe nicht und das groesste `publishedAt` gewinnt.
- [x] **AC-3:** Given ein Repo ohne veroeffentlichtes Release / When `letztes_release` laeuft / Then liefert es `None` und wirft keinen Fehler.
- [x] **AC-4:** Given die Abfrage scheitert (gh-Fehler oder GraphQL-Fehler) / When die Vorpruefung laeuft / Then wird der Fehler protokolliert und das Issue weder geoeffnet noch als "nicht erreicht" gezaehlt.

## Dialog

### Runde 1
**Adversary:** Gesamtsuite `pytest tests/ -n 4`: 6285 passed, 0 failed, 13 skipped. Gezielt 93 passed. Echter Aufruf liefert das jüngste Release, gleich dem Maximum über alle Releases (REST, alle Seiten). Fehler am lebenden Repo nachgestellt: `releases?per_page=10` führt 4.48.100 nicht. Echter GraphQL-Fehler: gh Exit 1 samt `errors`.
**Implementierer:** Kein Einwand.

### Runde 2
**Adversary:** Mutationen (Entwurfsfilter, Sortierrichtung, Maximum, `errors`-Prüfung, alter Stand) werden alle von der neuen Testdatei erkannt; `first: 10` nicht (ohne Auswirkung auf die ACs). Randwerte der gh-Antwort: jede Ausnahme fängt `_geschlossen`. `vorpruefung`: bei 1799 s warten, ab 1800 s Befund; Release nach dem Merge ok. Einziger Aufrufer `_geschlossen`, Signatur unverändert.
**Implementierer:** F001 (Versionsstand hinter main) behoben: auf main gesetzt, Version 4.49.1.

## Bestätigungen

Confirmation: AC-1
Code reference: core/hooks/dirigent_abnahme.py:269
Evidence: (Abfrage, Aufruf per `api graphql` ab Zeile 276). CONFIRMED
Confirmation: AC-2
Code reference: core/hooks/dirigent_abnahme.py:284
Evidence: (`not r.get("isDraft")`, `max` in Zeile 286). CONFIRMED
Confirmation: AC-3
Code reference: core/hooks/dirigent_abnahme.py:286
Evidence: (leere Liste ergibt `None`). CONFIRMED
Confirmation: AC-4
Code reference: core/hooks/dirigent_abnahme.py:471
Evidence: (Ausnahme wird protokolliert, kein Öffnen, keine Zählung). CONFIRMED
Confirmation: Unverändert
Code reference: core/hooks/dirigent_abnahme.py:174
Evidence: (`vorpruefung` nicht im Diff). CONFIRMED

## Befunde
- F001 MEDIUM (Version hinter main): behoben durch Rebase und 4.49.1.
- F002 LOW (core/hooks/dirigent_abnahme.py:277): gh Exit 0 mit leerer Antwort ohne `errors` zählt wie "kein Release"; kein AC-Verstoss, Verhalten wie zuvor.

## Herkunft der Vorbedingungen

kein Sprachprofil konfiguriert (`precondition_origins.default_lang`)

## Verdict

VERDICT: VERIFIED

## Geprüfte Dateien

- sha256:61950dc3ff622c125702559ffb7e0ccbd810003d84728245a31aea4cd14e6cd0  core/hooks/dirigent_abnahme.py

## Prüfbasis

- base: 0bc4ac7f4bd85db8babf8653d8cfed764c94a7b4
- blob:e90a46d2a9242d573b096b66674dacffe186aafb  core/hooks/dirigent_abnahme.py
- fp:668e28b7aab1ffbd1ea5deb40101e2e7a23d174c518c8f196d37acb49f8a1295  core/hooks/dirigent_abnahme.py
