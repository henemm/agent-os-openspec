# Lastfester Subprozess-Timeout in Tests (#860)

Tests starten `workflow.py`, Hooks und Stubs als Subprozesse mit festen Grenzen
(meist `timeout=60`). Auf einem belasteten Rechner (z. B. `pytest -n 4` bei hoher
Last) misst eine feste Grenze die Rechnerlast, nicht das Verhalten. Deshalb
skaliert eine autouse-Fixture in `tests/conftest.py` diese Grenzen.

## Faktor

- Ein `timeout`, das ein Test an `subprocess.run`, `Popen.communicate` oder
  `Popen.wait` übergibt, wird mit dem Faktor multipliziert.
- Standard: **4** (aus `timeout=60` werden 240 s).
- `timeout=None` und ein fehlendes `timeout` bleiben unverändert.
- Einzelne Testdateien werden nicht angepasst; die Grenzen im Testcode bleiben
  die Grenzen für einen unbelasteten Rechner.

## Schalter

- Umgebungsvariable `OPENSPEC_TEST_TIMEOUT_FACTOR` (ganze Zahl > 0), wird bei
  jedem Aufruf gelesen.
- `OPENSPEC_TEST_TIMEOUT_FACTOR=1` schaltet die Skalierung ab (Original-Grenzen).
- Ein ungültiger Wert (Text, leer, 0 oder negativ) fällt auf den Standard 4 zurück.

## Grenze des Verfahrens

- Skaliert wird nur, wenn der **direkte Aufrufer** in `tests/` liegt (Prüfung
  am Aufrufer-Frame). App- und Hook-Code, der im selben Prozess
  `subprocess.run(timeout=T)` aufruft, behält seine echte Grenze `T`; dessen
  Zeitlimit-Verhalten wird so geprüft, wie es ausgeliefert wird.
- Zeitlimits **innerhalb** gestarteter Subprozesse (z. B. ein Hook, der selbst
  einen Stub mit Grenze startet) werden nicht skaliert; die Fixture wirkt nur im
  pytest-Prozess.
- Nicht erfasst: Module, die `run` per `from subprocess import run` vor dem
  Test gebunden haben, sowie Zeitgrenzen ohne `subprocess` (z. B. Wanduhr-
  Assertions, siehe #816).
- Der Faktor verlängert nur die Wartezeit im Fehlerfall; ein hängender Test
  scheitert weiterhin, nur später.
- `subprocess.check_output`, `call` und `check_call` werden nicht skaliert (ihr direkter
  Aufrufer ist `subprocess.py`); in `tests/` nutzt sie keine Stelle mit `timeout`.
