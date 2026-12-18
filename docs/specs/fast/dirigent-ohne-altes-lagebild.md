# Mini-Spec: Neuer Dirigent läuft ohne aktuelles Lagebild des alten

Issue: #1154 · Workflow: `dirigent-ohne-altes-lagebild` · Track: Fast

## Ausgangslage

Der alte Dirigent ist seit 18.12.2026 abgeschaltet (henemm/henemm-infra#772). Sein
`lagebild.json` wird nicht mehr erneuert. Der neue Dirigent (`dirigent_herdr.py`) verweigert
aber jeden Start, wenn das Lagebild fehlt oder älter als 15 Minuten ist
(`core/hooks/dirigent_herdr.py:125`). Damit kann er seit dem Abschalten kein Epic führen.
Zusätzlich zählt `dirigent_herdr_plaetze._alt_belegt` (`core/hooks/dirigent_herdr_plaetze.py:39`)
die Plätze aus einem beliebig alten Lagebild weiter als belegt.

PO-Entscheidung 18.12.2026 (über Steuerung t3d, Wortlaut in #1154): „Sei nicht zu zögerlich,
nicht erproben sondern einfach machen!“ – neuer Dirigent direkt in den echten Betrieb, auf dem iMac.

## Was ändert sich

Betroffen: `core/hooks/dirigent_herdr.py`, `core/hooks/dirigent_herdr_plaetze.py`, `docs/dirigent.md`.

1. **Fehlt das Lagebild oder ist es 15 Minuten oder älter, gilt der alte Dirigent als nicht aktiv.**
   `_sperre` verweigert deshalb nicht mehr; die Lagebild-Vorhaben werden dann nicht geprüft.
   Die Prüfung von `auftraege.json` und die Prüfung „anderes Terminal führt dasselbe Epic“ bleiben.
2. **Ist das Lagebild frisch (jünger als 15 Minuten), bleibt alles wie bisher:** führt der alte
   das Epic oder eine Kette mit einer Aufgabe daraus, verweigert der neue; `vorhaben` keine Liste
   → verweigert.
3. **Plätze:** `_alt_belegt` zählt nur aus einem frischen Lagebild (gleiche Grenze, 15 Minuten);
   aus einem fehlenden oder veralteten zählt es 0.
4. Doku `docs/dirigent.md`, Abschnitt „Was er verweigert“, sagt das in einem Satz.

## Acceptance Criteria

- **AC-1:** Lagebild fehlt → `pruefen` gibt `None` (führbar), sofern sonst nichts sperrt.
- **AC-2:** Lagebild 16 Minuten alt und nennt `epic:<Repo>#<Epic>` → `pruefen` gibt `None`.
- **AC-3:** Lagebild frisch und nennt das Epic → `pruefen` verweigert (unverändert).
- **AC-4:** `auftraege.json` nennt das Epic, Lagebild fehlt → verweigert (unverändert).
- **AC-5:** `_alt_belegt` liefert bei veraltetem Lagebild 0, bei frischem `plaetze - frei` wie bisher.
- **AC-6:** Echtbetrieb: Auf dem iMac startet `dirigent_herdr.py` für ein echtes Epic und startet
  die erste Aufgabe (Beleg im Issue).


## Scope

- In: `core/hooks/dirigent_herdr.py` (`_sperre`), `core/hooks/dirigent_herdr_plaetze.py`
  (`_alt_belegt`), `docs/dirigent.md`, neue Tests, CHANGELOG und Versionsnummer.
- Out: Abbau weiterer Altlasten des alten Dirigenten (#1155).

## Test Plan

Neue Datei `tests/test_dirigent_herdr_ohne_lagebild_1154.py` mit der Testumgebung aus
`tests/test_dirigent_herdr_1150.py` und `tests/test_dirigent_herdr_1153.py`: je ein Test für AC-1
bis AC-5. Die bestehenden Tests `test_ac4_lagebild_fehlt` und `test_ac4_lagebild_veraltet` in
`tests/test_dirigent_herdr_1150.py` erwarten das alte Verhalten und werden auf das neue umgestellt.
AC-6 wird im echten Betrieb auf dem iMac belegt.

## Definition of Done

- Neue Tests zuerst rot, dann grün; die ganze Suite grün.
- Ausgeliefert als neue Plugin-Version, auf dem iMac installiert.
- Der neue Dirigent führt auf dem iMac ein echtes Epic; Beleg im Issue #1154.
