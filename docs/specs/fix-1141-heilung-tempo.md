---
entity_id: fix-1141-heilung-tempo
type: module
created: 2026-12-18
updated: 2026-12-18
status: draft
version: "1.0"
tags: [main_folder_heal, session_banner, 1141]
---

# Heilung der Reste: Tempo und abweichende .pyc

## Approval

- [ ] Approved

## Purpose

Die Reste-Heilung im Hauptordner soll auch bei vielen Commits Rückstand schnell genug fertig werden und abweichende, unversionierte `__pycache__/*.pyc`-Dateien sichern statt blockieren. Heute läuft sie auf dem Server in die Frist und blockiert still.

## Source

- **File:** `core/hooks/main_folder_heal.py`, `core/hooks/session_banner.py`
- **Identifier:** `_classify_remnants`, `_versions`, `_remnant_kind`, `_classify`, `_heal_remnants`

## Dependencies

| Entity | Type | Purpose |
|--------|------|---------|
| git (log --raw, cat-file --batch) | CLI | Fassungen aller Pfade mit konstant vielen Prozessen |
| fix-1141-reste-nachziehen | Spec | bestehendes Verhalten der Reste-Heilung (unverändert) |

## Scope

- **Affected Files:** `core/hooks/main_folder_heal.py`, `core/hooks/session_banner.py`, `tests/test_heilung_tempo_1141.py`, `CHANGELOG.md`, `.claude-plugin/plugin.json`
- **Estimated Changes:** ~90 LoC App-Code

## Implementation Details

1. `_versions`/`_remnant_kind` ersetzen: ein `git log --raw --no-abbrev --no-renames -z --diff-merges=first-parent --format= HEAD..upstream -- <alle geänderten Pfade>` liefert (Modus, Blob) je Pfad und Commit; die Blobs aller Fassungen werden in einem `git cat-file --batch` gelesen. Die Klassifizierung (voll, anfang, leer, abweichend) bleibt unverändert.
2. `_classify`: reguläre unversionierte Dateien unter `__pycache__/` mit Endung `.pyc` am Zielpfad eingehender Dateien gelten auch bei abweichendem Inhalt als beiseitelegbar (Verschieben nach `.git/agentos-reste/<Zeit>/`, Rückweg wie bisher). Alle anderen abweichenden Dateien blockieren weiter.
3. `session_banner._heal_remnants`: Frist `left(3)` auf `left(8)`, als Sicherheitsnetz.
4. Jeder Fehler im Heil-Modul führt wie bisher zum Blockieren; nichts wird gelöscht.

## Expected Behavior

- **Input:** Hauptordner mit abgebrochenem Nachziehen, 150 Commits Rückstand, 7 geänderte Dateien, ggf. abweichende `.pyc`.
- **Output:** Reste erkannt und geheilt, Hauptordner zieht nach, in unter 3 s.
- **Side effects:** abweichende `.pyc` liegen danach in `.git/agentos-reste/<Zeit>/`.

## Known Limitations

- Die Frist von 8 s bleibt eine Obergrenze; darüber blockiert die Heilung wie bisher.

## Definition of Done

Fertig ist diese Änderung, wenn:

- [ ] Der Hauptordner auf dem Server heilt mit dem echten Rückstand statt „ungespeicherte Änderungen“ zu melden
- [ ] Jede Acceptance Criterion unten ist durch einen automatischen Test belegt
- [ ] Keine bestehende Funktion ist dabei kaputtgegangen (Regressionslauf grün)

## Acceptance Criteria

- **AC-1:** Given ein Hauptordner mit 7 abgeschnittenen Resten und 150 Commits Rückstand / When die Reste-Heilung läuft / Then wird geheilt und nachgezogen, in unter 3 Sekunden.
  - Test: tests/test_heilung_tempo_1141.py::test_heilt_bei_150_commits_schnell
- **AC-2:** Given Merge-Commits im Rückstand, die eine der Dateien ändern / When die Heilung die Fassungen sammelt / Then werden auch diese Fassungen erkannt und der Rest geheilt.
  - Test: tests/test_heilung_tempo_1141.py::test_merge_im_rueckstand_wird_erkannt
- **AC-3:** Given abweichende unversionierte `__pycache__/*.pyc` am Zielpfad eingehender Dateien / When die Heilung läuft / Then liegen sie gesichert in `.git/agentos-reste/` und das Nachziehen gelingt.
  - Test: tests/test_heilung_tempo_1141.py::test_abweichende_pyc_wird_gesichert
- **AC-4:** Given eine abweichende unversionierte Datei, die keine `.pyc` ist / When die Heilung läuft / Then bleibt alles unverändert und die Meldung nennt die Datei.
  - Test: tests/test_heilung_tempo_1141.py::test_andere_abweichende_datei_blockiert
- **AC-5:** Given ein Fehler im Heil-Modul / When die Heilung läuft / Then wird blockiert wie bisher, nichts gelöscht.
  - Test: tests/test_heilung_tempo_1141.py::test_fehler_blockiert_wie_bisher

## Test Plan

- `pytest tests/test_heilung_tempo_1141.py tests/test_hauptordner_reste_1121.py tests/test_reste_nachziehen_1141.py -n 4`

## Architektur-Entscheidung (ADR)

- **ADR-Nr.:** keine
- **Rationale:** Beschleunigung und Sonderfall innerhalb des bestehenden Moduls, keine neue Architektur.

## Changelog

- 2026-12-18: Initial spec created
