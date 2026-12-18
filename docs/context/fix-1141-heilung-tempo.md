# Kontext: fix-1141-heilung-tempo (Issue #1141, Folgearbeit nach Abnahme)

## Anfrage

Die Reste-Heilung (`main_folder_heal.heal_remnants`, auf main seit 4.70.2) heilt auf dem Server-Hauptordner nicht: Befund im Issue (2026-12-18).

1. **Zeit:** `session_banner._heal_remnants` gibt 3 s Frist. `_classify_remnants` braucht bei 140 Commits Rückstand und 7 Dateien ~5 s (gemessen 4,97 s), läuft in den Timeout, fällt still auf „ungespeicherte Änderungen“. Mit 30 s Frist heilt es sauber.
2. **Abweichende .pyc:** Im Hauptordner liegen unversionierte `core/hooks/__pycache__/*.pyc`, die vom neuen Stand abweichen (versionierte .pyc, #980). `_classify` stuft abweichende unversionierte Dateien als Blocker ein; `heal_untracked` greift nur bei byteweise gleichen Dateien.

## Ursache im Code (belegt)

- `_versions` (main_folder_heal.py:234): je geänderter Datei ein `git log HEAD..upstream -- rel`, dann je Commit ein `ls-tree` (`_tree`). Bei N Dateien × M Commits sind das Hunderte git-Aufrufe.
- `_remnant_kind` (:247): je Fassung ein `cat-file blob` (je Aufruf ein Prozess).
- `_classify` (:114): `abweichende` unversionierte Dateien → Grund `_reason(differ)`, kein Sonderfall für `__pycache__/*.pyc`.
- Aufrufer: `session_banner._pull_forward` (:~585) → `_heal` (heal_untracked, `left(3)`) und `_heal_remnants` (`left(3)`).

## Plan (aus Intake)

- Schnell: ein `git log --raw --no-abbrev --no-renames -z --diff-merges=first-parent --format= HEAD..upstream -- <alle Pfade>` liefert (Modus, Blob) je Pfad; Blobs in einem `cat-file --batch`. Zielwert unter 3 s bei ~150 Commits Rückstand; Frist ggf. großzügiger.
- .pyc: reguläre Dateien unter `__pycache__/` mit Endung `.pyc` am Zielpfad eingehender Dateien zählen auch bei abweichendem Inhalt als beiseitelegbar (Verschieben nach `.git/agentos-reste/<Zeit>/`, Rückweg wie bisher). Alle anderen abweichenden Dateien blockieren weiter.
- Nichts wird gelöscht; jeder Fehler im Heil-Modul → heutiges Verhalten (blockieren).

## Betroffene Dateien

`core/hooks/main_folder_heal.py` (Kern), `core/hooks/session_banner.py` (Frist/Aufruf, ggf.), Tests: `tests/test_hauptordner_reste_1121.py`, `tests/test_reste_nachziehen_1141.py` (Vorlagen, echtes Git). Doku/Version: CHANGELOG, plugin.json, ggf. `docs/bedienung.md` nur wenn sich Sichtbares ändert (Meldungstext).

## Risiken / Alternativen

- Alternative: nur Frist erhöhen (einfach, aber Banner wird langsamer; Aufrufer-Budget `_MIN_MERGE_S`). Verworfen als alleinige Lösung: Aufwand wächst linear mit Rückstand.
- Alternative: .pyc vorab per `git ls-files`-Muster ignorieren; verworfen, Dateien müssen wegen Nichts-löschen gesichert werden.
- Risiko: `--diff-merges=first-parent` und Rename-Verhalten bei Merge-Commits; Test mit Merge im Rückstand.
- Betriebsnachweis Server danach; iMac bleibt an #1034.

## Analysis

**Art:** Bugfix (Folgearbeit), voller Prozess, Risiko mittel (Hauptordner-Nachziehen, aber nichts wird gelöscht, jeder Fehler → heutiges Blockieren).

**Ursache 1 (Zeit), im Code belegt:** `_classify_remnants` (main_folder_heal.py:~265) ruft je geänderter Datei `_versions` (1× `git log HEAD..upstream -- rel`, dann je Commit 1× `_tree`/ls-tree) und `_remnant_kind` (je Fassung 1× `cat-file blob`). Aufwand = Dateien × Commits, jeder Aufruf ein Prozess; gemessen 4,97 s bei 7 Dateien/140 Commits, Frist `left(3)` (session_banner.py:559ff).

**Ursache 2 (.pyc), im Code belegt:** `_classify` (:114) liefert abweichende unversionierte Dateien in `hits`, nur byteweise gleiche (`same`) werden beiseitegelegt; abweichende `__pycache__/*.pyc` blockieren daher.

**Varianten:**

| Variante | Aufwand | Wirkung | Urteil |
|---|---|---|---|
| A: nur Frist 3 → 30 s | minimal | heilt heute, wächst linear mit Rückstand, Banner wird langsam | verworfen allein |
| B: 1× `git log --raw -z` für alle Pfade + `cat-file --batch` (feste Prozesszahl) | mittel (1 Datei, ~60 Zeilen) | O(1) Prozesse, Ziel < 1 s bei 150 Commits | **Empfehlung**, Frist moderat erhöhen (z. B. 8 s) als Sicherheitsnetz |
| C: .pyc per Muster ignorieren | klein | Dateien blieben ungesichert, verletzt „nichts löschen“ | verworfen |

**.pyc-Regel (Empfehlung):** reguläre Datei unter `__pycache__/`, Endung `.pyc`, am Zielpfad einer eingehenden Datei: auch bei abweichendem Inhalt beiseitelegen (nach `.git/agentos-reste/<Zeit>/`, Rückweg wie bisher). Alle anderen abweichenden Dateien blockieren weiter.

**Kippt die Entscheidung:** Würde `--diff-merges=first-parent` Merge-Commits mit abweichender Fassung übersehen (Test mit Merge im Rückstand nötig), wäre A+Teilbeschleunigung der Rückfall.

**Umfang:** `core/hooks/main_folder_heal.py` (Kern), `session_banner.py` (Frist), 1 Testdatei neu/erweitert, CHANGELOG, plugin.json (4.70.3). Unter Grenze (≤5 Dateien, ≤250 Zeilen). Keine Meldungstext-Änderung → `docs/bedienung.md` unverändert.

**Tests (TDD):** echtes Git, ≥150 Commits Rückstand + Merge, 7 geänderte Dateien, Zeitmessung < 3 s; abweichende .pyc wird gesichert und heilt; abweichende Nicht-.pyc blockiert weiter.
