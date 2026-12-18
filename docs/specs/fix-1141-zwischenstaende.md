---
entity_id: fix-1141-zwischenstaende
type: bugfix
created: 2026-12-18
updated: 2026-12-18
status: draft
version: "1.0"
tags: [hauptordner, nachziehen, sync-main, reste]
workflow: fix-1141-zwischenstaende
---

# Reste von Zwischenständen erkennen (#1141, Folgearbeit)

## Approval

- [ ] Approved

## Purpose

Die ausgelieferte Erkennung (4.70.1) vergleicht jede geänderte Datei nur mit dem Stand an der Spitze von `origin/main`. Der echte Rest im Server-Hauptordner stammt aber von einem Zwischenstand (9b2296f7, 129 Commits hinter der Spitze): gegen die Spitze gilt jede der 7 Dateien als abweichend, der Ordner bleibt blockiert. Künftig gilt eine Datei als Rest, wenn sie byteweise gleich einer beliebigen Fassung aus `HEAD..origin/main` ist oder deren abgeschnittener Anfang (Länge > 0, Vielfaches von 4096).

## Source

- **File:** `core/hooks/main_folder_heal.py`
- **Identifier:** `_remnant_kind`, `_classify_remnants`, neu `_versions`

## Dependencies

| Entity | Type | Purpose |
|--------|------|---------|
| `docs/specs/fix-1141-reste-nachziehen.md` | spec | Vorgänger; dessen AC-1 („Upstream-Blob“) wird auf „jede Fassung in HEAD..upstream“ erweitert, alle übrigen AC gelten unverändert |
| `main_folder_heal._run`, `_tree`, `_same_kind` | function | Git-Aufrufe mit Zeitbudget, Modus-Prüfung |

## Scope

### Affected Files

| File | Change Type | Description |
|------|-------------|-------------|
| `core/hooks/main_folder_heal.py` | MODIFY | `_versions` (Fassungen je Pfad aus `git log HEAD..upstream`), `_remnant_kind` prüft gegen alle, ca. +25 |
| `tests/test_reste_nachziehen_1141.py` | MODIFY | Tests mit Zwischen-Commit in echtem Git |
| `CHANGELOG.md`, `.claude-plugin/plugin.json` | MODIFY | Eintrag und Bump 4.70.2 |

### Estimated Changes

- Files: 4 (1 App-Code), LoC ca. +25/-8 App-Code

**Nicht in Scope:** iMac-Hauptordner auf fremdem Zweig (#1034); Betriebsnachweis (erst nach Release, auf dem Server).

## Implementation Details

`_versions(folder, upstream, rel, deadline)` liefert die Liste `(Modus, Blob-ID)` aller Fassungen von `rel` in den Commits `HEAD..upstream` (`git log --format=%H HEAD..upstream -- rel`, je Commit `ls-tree`; Commits, in denen der Pfad fehlt, zählen nicht), neueste zuerst, die Spitze ist immer enthalten. `_remnant_kind` setzt dann: „voll“, wenn die Datei zu einer Fassung passt (Modus und Bytes); „anfang“, wenn Länge > 0, Vielfaches von 4096 und echter Anfang einer Fassung; „leer“ bei Länge 0 oder fehlend; sonst „abweichend“. Voll hat Vorrang vor Anfang. Alle übrigen Regeln aus `_classify_remnants` (gestagt blockiert, Kandidatenmenge, mindestens ein „voll“) bleiben.

### Varianten

| Variante | Wirkung | Risiko |
|---|---|---|
| A (gewählt): alle Fassungen je Pfad prüfen | trifft jeden Zwischenstand | gering; mehr Git-Aufrufe, durch Zeitbudget begrenzt |
| B: nur älteste Fassung | weniger Aufrufe | verfehlt mittlere Stände |
| C: `ORIG_HEAD` nutzen | ein Aufruf | wird von anderen Befehlen überschrieben, unzuverlässig |

## Expected Behavior

- **Input:** Hauptordner mit Resten eines Zwischenstands, Upstream weiter voraus.
- **Output:** Reste gesichert unter `.git/agentos-reste/<Zeit>/`, Ordner auf Upstream.
- **Side effects:** keine neuen; unversionierte Dateien bleiben.

## Known Limitations

Pfade, die in `HEAD..upstream` umbenannt oder gelöscht wurden, haben für den alten Namen keine Fassung und gelten als abweichend. Sehr lange Verläufe können das Zeitbudget aufbrauchen; dann wird blockiert wie bisher.

## Definition of Done

- [ ] Alle AC durch automatische Tests belegt, Test mit Zwischen-Commit zuerst rot
- [ ] Bestehende Tests (`test_reste_nachziehen_1141`, `test_hauptordner_reste_1121`, `test_main_folder_sync_1069`, `test_sync_main_169`) grün
- [ ] Auf dem Server-Hauptordner liefert die lesende Einstufung „heilbar“ (nach Release)

## Acceptance Criteria

- **AC-1:** Given ein Hauptordner mit Resten von Commit 2, während `origin/main` auf Commit 3 steht (Dateien dort geändert) / When `sync_folder` läuft / Then ist er auf dem Upstream, die Reste liegen unter `agentos-reste`
- **AC-2:** Given Dateien, die teils volle Fassung von Commit 2, teils 4096er-Anfang einer Fassung von Commit 1 sind / When nachgezogen werden soll / Then wird geheilt und nachgezogen
- **AC-3:** Given eine Datei, die zu keiner Fassung in HEAD..upstream passt, neben passenden / When nachgezogen werden soll / Then bleibt alles unverändert und die Meldung nennt den Pfad
- **AC-4:** Given eine Datei, die nur Anfang einer Fassung ist, ohne dass eine Datei voll passt / When nachgezogen werden soll / Then wird blockiert
- **AC-5:** Given eine Datei mit Länge 4095 oder 4097, die Anfang einer Fassung wäre / When nachgezogen werden soll / Then gilt sie als abweichend und es wird blockiert
- **AC-6:** Given der Spitzenfall (Rest gleich dem Stand an der Spitze) / When nachgezogen werden soll / Then verhält es sich wie bisher (keine Regression)

## Test Plan

Erweiterung von `tests/test_reste_nachziehen_1141.py` (echtes Git, tmp-Repos, Fixtures aus `test_main_folder_sync_1069`); Lauf mit `pytest -n 4` über die vier genannten Testdateien.

## Changelog

- 2026-12-18 v1.0: Entwurf
