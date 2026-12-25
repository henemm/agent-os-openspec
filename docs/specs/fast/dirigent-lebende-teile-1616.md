# Fast-Spec: Lebende Teile vom alten Dirigenten lösen (#1616)

## Ziel

Die Teile, die nach dem Abbau des alten Dirigenten weiterleben, hängen nicht mehr an Modulen,
die im nächsten Schritt (Epic #1156, Schritt 4) gelöscht werden. Für Benutzer ändert sich nichts.

## Änderungen

- `core/hooks/nachweis.py`: `_ts` und `ergebnis` (samt `SCHREIBRECHT`, `_ERGEBNIS`) aus
  `dirigent_abnahme.py` übernehmen. Das Original bleibt bis Schritt 4.
- `core/hooks/dirigent_rechner.py`: den Datenordner selbst bestimmen statt über
  `dirigent_dienst.ordner()` (`OPENSPEC_DIRIGENT_DIR`, sonst `~/.openspec/dirigent`).
- `core/hooks/herdr_bridge.py`: Die Umdeutung „Limit-Meldung gilt als arbeitend“ (`_am_limit`)
  entfällt. `pane_lesen` wird nur von alten Dirigent-Modulen aufgerufen; Leitstand und Cockpit
  brauchen sie nicht. Der Parameter `roh` bleibt, weil die alten Module ihn übergeben.
- Tests, die nur diese Umdeutung prüfen, entfallen mit ihr.

## Acceptance Criteria

- **AC-1:** Kein Modul außerhalb der `dirigent*`-Familie und keines der Bleibe-Module (`dirigent_auslastung`, `dirigent_messung`, `dirigent_rechner`) importiert ein anderes `dirigent*`-Modul als ein Bleibe-Modul; ein Test prüft das am Quelltext.
- **AC-2:** Der Nachweisweg in `/00-intake` bewertet Issue-Stand, Merge-Zeiten und Abnahme-Kommentare wie bisher, auch wenn `dirigent_abnahme` nicht importierbar ist.
- **AC-3:** Rechnerdatei und Ordnerzuordnung liegen wie bisher unter `OPENSPEC_DIRIGENT_DIR` bzw. `~/.openspec/dirigent`, auch wenn `dirigent_dienst` nicht importierbar ist.
- **AC-4:** `pane_lesen` meldet den Status, den die Umgebung liefert, unabhängig von einer Limit-Meldung im Text, und lädt dafür kein `dirigent*`-Modul.

## Nicht dabei

- Löschen der alten Dirigent-Module (Schritt 4).
- Umbenennen der Bleibe-Module oder ihres Datenordners.

## Bekannte Folge

Der alte Dirigent (Dauerdienst seit 18.12.2026 angehalten) würde eine Sitzung am Nutzungslimit
nicht mehr als arbeitend ansehen. Er wird im nächsten Schritt entfernt.

## Scope

- `core/hooks/nachweis.py`, `core/hooks/dirigent_rechner.py`, `core/hooks/herdr_bridge.py`
- Tests: neuer Test `tests/test_dirigent_lebende_teile_1616.py`; in
  `tests/test_dirigent_nutzungslimit_1012.py` (und wo sonst nötig) entfallen Fälle zur Umdeutung.
- Deutlich unter 250 Zeilen Code, eine Notizdatei unter `changes/`.

## Test Plan

- AC-1: Quelltext-Prüfung aller Python-Module per `ast` auf verbotene `dirigent*`-Importe.
- AC-2: Nachweis-Bewertung mit gesperrtem Import von `dirigent_abnahme`.
- AC-3: Rechnerdatei und Ordnerzuordnung mit gesperrtem Import von `dirigent_dienst`.
- AC-4: `pane_lesen` mit Limit-Meldung liefert den gemeldeten Status; `dirigent_limit` gesperrt.
- Zuerst rot, dann grün; danach die komplette Testsuite.

## Definition of Done

- Alle AC durch Tests belegt, Testsuite grün.
- Version veröffentlicht, Issue #1616 geschlossen, Leitstand benachrichtigt.
