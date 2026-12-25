---
entity_id: dirigent-herdr-entfernen-1614
type: module
created: 2026-12-25
updated: 2026-12-25
status: draft
version: "1.0"
tags: [dirigent-abbau, loeschung]
---

# Dirigent-Abbau 1/6: neuen Dirigenten (dirigent_herdr) entfernen

## Approval

- [ ] Approved

## Purpose

Der nie in Betrieb gegangene neue Dirigent der Herdr-App (Erprobung #1150–#1188, gestrichen 24.12.2026, Entscheidung #1160) wird samt Tests und Doku entfernt. Schritt 1 von 6 aus #1161 (Epic #1156).

## Source

- **Files:** `core/hooks/dirigent_herdr.py`, `dirigent_herdr_abnahme.py`, `dirigent_herdr_epic.py`, `dirigent_herdr_limit.py`, `dirigent_herdr_plaetze.py`, `dirigent_herdr_schritte.py`, `dirigent_meldung.py`

## Dependencies

| Entity | Type | Purpose |
|--------|------|---------|
| `tests/conftest.py` | Test | Fixture `_abnahme_ohne_gh_1152` verweist auf das Modul und entfällt |
| `docs/dirigent.md` | Doku | Abschnitt „Neuer Dirigent in der Herdr-App (Erprobung)“ entfällt; Label-Vertrag-Zeilen `openspec.rolle`/`openspec.stand` des Leitstands bleiben |
| `docs/architektur.md` | Doku | Zeilen 572–573 mit Verweis auf das Modul entfallen |

## Scope

- **Affected Files:** 7 Module in `core/hooks/`, 8 Testdateien `tests/test_dirigent_herdr_*.py`, `tests/conftest.py`, `docs/dirigent.md`, `docs/architektur.md`, `changes/1614-dirigent-herdr-entfernen.md`
- **Estimated Changes:** rund −1 750 Zeilen App-Code, reine Löschung; lebender Code nur in `tests/conftest.py` und Doku

## Implementation Details

Dateien löschen, Fixture und Doku-Abschnitte entfernen, Notizdatei `changes/` anlegen. Kein anderer Code importiert die Module (Beleg 25.12.2026: nur untereinander, Tests, `conftest.py`); kein Eintrag in `hooks/hooks.json`.

## Expected Behavior

- **Input:** Framework nach dem Update.
- **Output:** Keine der sieben Dateien mehr vorhanden, keine Verweise in Code, Tests, `hooks/hooks.json`, `docs/architektur.md`; Testsuite grün.
- **Side effects:** keine; Migrationspfad nicht nötig (Programm lief nur von Hand). Cockpit-Label `openspec.dirigent` bleibt bis Schritt 5.

## Acceptance Criteria

- **AC-1:** Die sieben Module `dirigent_herdr*.py` und `dirigent_meldung.py` existieren in `core/hooks/` nicht mehr.
- **AC-2:** Alle acht Testdateien `tests/test_dirigent_herdr_*.py` und die Fixture `_abnahme_ohne_gh_1152` in `tests/conftest.py` sind entfernt; die übrige Testsuite läuft grün.
- **AC-3:** Weder Code, Tests, `hooks/hooks.json` noch `docs/architektur.md` und `docs/dirigent.md` enthalten Verweise auf die gelöschten Module; die Label-Vertrag-Zeilen des Leitstands in `docs/dirigent.md` bleiben erhalten.

## Known Limitations

Alter Dirigent-Dienst, Rollen-Befehle und Cockpit-Label bleiben bis Schritte 2–5.

## Test Plan

- Test (pytest): prüft, dass die sieben Moduldateien nicht existieren und keine Datei in `core/`, `tests/`, `hooks/`, `docs/architektur.md`, `docs/dirigent.md` die Modulnamen mehr nennt (Ausnahme: historische `docs/artifacts/`, `CHANGELOG.md`, `changes/`).
- Betroffene Tests und Komplettlauf der Suite (`-n 4`) grün.

## Definition of Done

- [ ] AC-1 bis AC-3 erfüllt, Suite grün
- [ ] Notizdatei `changes/1614-dirigent-herdr-entfernen.md` vorhanden
- [ ] Version veröffentlicht
