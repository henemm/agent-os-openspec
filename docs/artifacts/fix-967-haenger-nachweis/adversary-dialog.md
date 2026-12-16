# Adversary Dialog — fix-967-haenger-nachweis
Spec: docs/specs/fast/fix-967-haenger-nachweis.md
Datum: 2026-12-16 10:40

## Checkliste
- [x] **AC-1:** Given eine Sitzung, die über die Obergrenze oder doppelte Phasen-Schwelle hinaus unverändert ist / When der Dirigent plant / Then enthält `melden_haenger` `agent_status` und `hintergrund` mit den Werten dieser Sitzung.
- [x] **AC-2:** Given eine angestoßene oder nach Fristablauf geweckte Sitzung ohne Wirkung / When der Dirigent `melden_haenger` erzeugt / Then enthält die Aktion ebenfalls `agent_status` und `hintergrund`.
- [x] **AC-3:** Given dieselben Eingaben wie vor der Änderung / When der Dirigent plant / Then sind Art, Zeitpunkt, `minuten` und `befehl` jeder Aktion unverändert und der Störungsschlüssel hängt nicht an den neuen Feldern.
- [x] **AC-4:** Given ein Protokoll mit mehr als 5000 Zeilen / When der Dirigent eine Zeile schreibt / Then bleiben genau die letzten 5000 Zeilen erhalten.
- [x] **AC-5:** Given ein Protokoll mit mehr als 1000 älteren Zeilen vor denen des laufenden Laufs / When die Wiederholungs-Zählung läuft / Then ist ihr Ergebnis dasselbe wie ohne die älteren Zeilen.

## Dialog

### Runde 1
**Adversary:** Beweise je Punkt: gibt es eine vierte Erzeugungsstelle, ändert sich die Meldelogik, kappt die Grenze exakt?
**Implementierer:** (Belege aus Code und eigenen Läufen; kein Implementierer-Text eingesehen.)
- Suche nach `melden_haenger` in `core/hooks`: Erzeugung nur an drei Stellen (dirigent.py:137, :164, :195), alle mit `_nachweis`.
- Tests gezielt (`tests/test_dirigent*.py`, `test_fix_886_dirigent_handoff.py`): 485 passed, 0 failed, 6 skipped (Takt-Skript am erwarteten Pfad fehlt). Ausgabe: `test-run-output.txt`. RED-Stand (`red.txt`): 8 failed.
- Differenzprobe `_sitzung_aktion` alt (HEAD) gegen neu, 100000 Zufallseingaben, davon 6638 `melden_haenger`: 0 Abweichungen außer den zwei neuen Feldern.
- Kappung: Ausgangsstand 0/4998/4999/5000/5001/9000 Zeilen ergibt 1/4999/5000/5000/5000/5000; die neueste Zeile bleibt, die ältesten fallen.

### Runde 2
**Adversary:** Kommen die Felder wirklich im Protokoll an, auch mit ungewöhnlichem Status, und vertragen Leser und Schreiber die Länge?
**Implementierer:** (Belege aus eigenen Läufen.)
- Durchgehende Probe `_ist` -> `plan` -> `_ausfuehren` -> `dirigent.log` mit ersetzter herdr-Abfrage: working -> `"working"/false`, idle mit Hintergrundlauf -> `"idle"/true`, done ohne -> `"done"/false`.
- Status `None`, `unknown`, `blocked` werden unverändert durchgereicht. Abgelaufene Frist bei arbeitender Sitzung läuft über dirigent.py:195 und trägt die Felder.
- Anstoß-Pfad: bei Hintergrundlauf schon vorher ausgeschlossen (dirigent.py:131), dort also immer `hintergrund: false`.
- Störungsschlüssel nutzt nur Auftrag, Art, Issue/Text (dirigent_stoerung.py:69-71); Zählung schließt `melden_haenger` aus (dirigent_wiederholung.py, `NIE`). Die neuen Felder erscheinen im Beleg-Text der Fragesitzung (`auftrag_text`), was unschädlich ist.
- Schreiben bei vollem Protokoll (5000 Zeilen, 1,16 MB): rund 5 ms je Zeile. Echtes Protokoll (nur gelesen): 1000 Zeilen über 17 Stunden, 5000 Zeilen reichen also für die Nacht.

## Bestätigungen

Confirmation:
  AC: AC-1
  Code reference: core/hooks/dirigent.py:195
  Evidence: Obergrenze/doppelte Schwelle hängt `_nachweis(s)` an; drei AC-1-Tests und Endprobe.
  Status: CONFIRMED

Confirmation:
  AC: AC-2
  Code reference: core/hooks/dirigent.py:138
  Evidence: Anstoß-Pfad (:138) und Frist-Pfad (:165) hängen `_nachweis(s)` an; drei AC-2-Tests.
  Status: CONFIRMED

Confirmation:
  AC: AC-3
  Code reference: core/hooks/dirigent.py:123
  Evidence: Nur Zusatzfelder; Differenzprobe ohne Abweichung; Schlüssel-Tests grün.
  Status: CONFIRMED

Confirmation:
  AC: AC-4
  Code reference: core/hooks/dirigent_dienst.py:28
  Evidence: `LOG_MAX_ZEILEN = 5000`, Kappung `[-LOG_MAX_ZEILEN:]` in `_log` (:193); Grenzwertprobe und test_ac8.
  Status: CONFIRMED

Confirmation:
  AC: AC-5
  Code reference: core/hooks/dirigent_wiederholung.py:66
  Evidence: `_zeilen_des_laufs` verwirft jede Zeile mit `zeit != jetzt`; test_ac5 mit über 1200 älteren Zeilen grün.
  Status: CONFIRMED

## Hinweise (keine Befunde gegen die Spec)

- LOW, vorbestehend: `_log` liest und schreibt ohne eigene Sperre; ein gleichzeitiger Aufruf außerhalb des Dienstlaufs kann eine Zeile verlieren. Die längere Datei vergrößert dieses Zeitfenster (rund 5 ms).
- Volle Suite nicht gelaufen (Auftrag: nur gezielt); die Definition of Done verlangt sie vor dem Ausliefern. Zusätzlich `-k "version or sync or changelog or skill or readme"`: 374 passed.

## Herkunft der Vorbedingungen

kein Sprachprofil konfiguriert (`precondition_origins.default_lang`)

## Verdict

VERDICT: VERIFIED

Tests: 485 passed, 0 failed, 6 übersprungen (gezielt). Checkliste 5/5 belegt. Keine Regression gefunden.

## Geprüfte Dateien

- sha256:f66d45c06301579704203c24b99c4d7090150229657d050792da1f3f12b37489  core/hooks/dirigent.py
- sha256:5200a3c39730722e629ad02a1ff14314e83511dca5ecd56543690d9ab7be46cc  core/hooks/dirigent_dienst.py
- sha256:7819c9c86161d5c8d2e749500d7435388183d319550260ef0fef4e464902db7c  core/hooks/dirigent_wiederholung.py

## Prüfbasis

- base: bf4ff01a406798c2dff61a2755dc653eb2333f67
- blob:0307798b79cf259817c3d0e6cbbb2cd8639e4dad  core/hooks/dirigent.py
- blob:0712a7aaa42b35cb50cbee1e569eb9ff8bc8324a  core/hooks/dirigent_dienst.py
- blob:444404830cc23b275e5278fcde9bc2bc95c1c782  core/hooks/dirigent_wiederholung.py
- fp:347347726977884f875bebf53d105084ec21ced220c73c6184ba6a61e632a5e7  core/hooks/dirigent.py
- fp:0ceb95d812701cfb32a15892bf5f64b4179a59b670c9c5b4c2122260a8bc268e  core/hooks/dirigent_dienst.py
- fp:e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855  core/hooks/dirigent_wiederholung.py

## Geprüfte Dateien

- sha256:f66d45c06301579704203c24b99c4d7090150229657d050792da1f3f12b37489  core/hooks/dirigent.py
- sha256:5200a3c39730722e629ad02a1ff14314e83511dca5ecd56543690d9ab7be46cc  core/hooks/dirigent_dienst.py
- sha256:7819c9c86161d5c8d2e749500d7435388183d319550260ef0fef4e464902db7c  core/hooks/dirigent_wiederholung.py

## Prüfbasis

- base: bf4ff01a406798c2dff61a2755dc653eb2333f67
- blob:0307798b79cf259817c3d0e6cbbb2cd8639e4dad  core/hooks/dirigent.py
- blob:0712a7aaa42b35cb50cbee1e569eb9ff8bc8324a  core/hooks/dirigent_dienst.py
- blob:444404830cc23b275e5278fcde9bc2bc95c1c782  core/hooks/dirigent_wiederholung.py
- fp:347347726977884f875bebf53d105084ec21ced220c73c6184ba6a61e632a5e7  core/hooks/dirigent.py
- fp:0ceb95d812701cfb32a15892bf5f64b4179a59b670c9c5b4c2122260a8bc268e  core/hooks/dirigent_dienst.py
- fp:e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855  core/hooks/dirigent_wiederholung.py
