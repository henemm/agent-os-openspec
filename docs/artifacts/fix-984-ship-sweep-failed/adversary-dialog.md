# Adversary Dialog — fix-984-ship-sweep-failed
Spec: docs/specs/fast/fix-984-ship-sweep-failed.md
Datum: 2026-12-16 10:04

## Checkliste
- [x] **AC-1:** Given ein archivierter oder in phase8_complete liegender Stand auf `open`, `running` (älter als 3600 s) oder `failed`, Issue zu und PR gemergt / When `ship-sweep` läuft / Then steht der Stand auf `done`.
- [x] **AC-2:** Given je ein Stand auf `open`, `running` und `failed`, dessen in `ship_note` genannter PR noch offen ist, Issue zu und ein älterer PR zum Issue gemergt / When `ship-sweep` oder `endstate` läuft / Then bleibt der Stand unverändert.
- [x] **AC-3:** Given ein Stand auf `failed` mit Notiz `PR <N>: …`, PR N gemergt und Issue wieder geöffnet / When `ship-sweep` läuft / Then steht der Stand auf `done`.
- [x] **AC-4:** Given ein Stand auf `open`, `running` oder `failed`, Issue offen, und entweder kein PR in `ship_note` oder (bei `open`/`running`) ein gemergter PR / When `ship-sweep` läuft / Then bleibt der Stand unverändert.
- [x] **AC-5:** Given ein Stand auf `running` mit `ship_at` jünger als 3600 s, Issue zu und PR gemergt / When `ship-sweep` läuft / Then bleibt der Stand unverändert und wird nicht archiviert.
- [x] **AC-6:** Given mehr als `SHIP_SWEEP_LIMIT` unlösbare Stände mit älterem `ship_at` und ein lösbarer neuerer Stand, der alphabetisch zuletzt kommt / When `ship-sweep` läuft / Then wird der neuere Stand abgeglichen.

## Dialog

### Runde 1
**Adversary:** Beweise je Punkt (neue Tests plus #947: 44 passed).
- AC-1: alle SHIP_PENDING_VALUES sind Kandidaten; test_ac1_* grün.
Code reference: core/hooks/workflow.py:6371
- AC-2: eigener PR offen/unklar ergibt None; test_ac2_*, test_pr_view_unklar_* grün.
Code reference: core/hooks/workflow.py:6299
- AC-3: failed mit gemergtem eigenem PR wird done.
Code reference: core/hooks/workflow.py:6301
- AC-4: ohne PR-Nummer bzw. open/running entscheidet das Issue; test_ac4_* grün.
Code reference: core/hooks/workflow.py:6303
- AC-5: frisches running ist kein Kandidat.
Code reference: core/hooks/workflow.py:6376
- AC-6: Sortierung nach ship_at vor der Obergrenze.
Code reference: core/hooks/workflow.py:6379
- Unverändert (fail-open, skipped-Regeln, ohne PR-Nummer wie bisher): Proben mit kaputten Ständen, Exit 0.
Code reference: core/hooks/workflow.py:6403
Verdict Runde 1: VERIFIED
**Implementierer:** Keine Nachbesserung nötig.

### Runde 2
**Adversary:** Gezielte Angriffe. Sechs Mutationen (nur open, ohne PR-offen-Prüfung, ohne failed+MERGED, Abkürzung auch für open/running, ohne Altersgrenze, ohne Sortierung) werden alle von Tests gefangen.
- F001 LOW edge_case: ship_at in der doppelten Stunde beim Sommerzeitende um 3600 s zu alt.
Code reference: core/hooks/workflow.py:6352
- F002 LOW edge_case: Sweep schreibt ohne erneutes Lesen unter Sperre.
Code reference: core/hooks/workflow.py:6330
- F003 LOW edge_case: mehr als 20 neuere unlösbare Stände verdrängen ältere (Reihenfolge laut Spec).
Code reference: core/hooks/workflow.py:6380
Verdict Runde 2: VERIFIED
**Implementierer:** Nur LOW-Befunde, kein Fix (Adversary-Limit: nach VERIFIED Schluss).

## Herkunft der Vorbedingungen

Kein Sprachprofil konfiguriert. ship_status entsteht in _mark_ship_open (core/hooks/workflow.py:5914) und _ship_write (core/hooks/workflow.py:5995); ship_at und ship_note schreibt nur _ship_write. Notizformen der Tests stammen aus scripts/ship.py.

## Verdict

VERDICT: VERIFIED

## Geprüfte Dateien

- sha256:6c477111346b85e1794305d592d2c6819bcb3d2c2feb9f88069ab550a029e44d  core/hooks/workflow.py

## Prüfbasis

- base: 23cd98c19308414ff36ff1a2b9640411cb074ffb
- blob:e6868b6228f64360f86628537b2504fb0c73dc56  core/hooks/workflow.py
- fp:ec7fefad3af9a2e2912ef5aedd35a4dcc7237e2208e26d39cf37cdb6c485153c  core/hooks/workflow.py

## Geprüfte Dateien

- sha256:6c477111346b85e1794305d592d2c6819bcb3d2c2feb9f88069ab550a029e44d  core/hooks/workflow.py

## Prüfbasis

- base: 45605a38797e66d84addb4a022973fe55ed37900
- blob:e6868b6228f64360f86628537b2504fb0c73dc56  core/hooks/workflow.py
- fp:ec7fefad3af9a2e2912ef5aedd35a4dcc7237e2208e26d39cf37cdb6c485153c  core/hooks/workflow.py
