# Übergabe #758 (Stand nach Schritt Bauen)

## Ziel
Acceptance Criteria mit Ankreuzkästchen (`- [ ] **AC-1:** …`) werden erkannt (Issue #758).

## Entscheidungen
- Variante A: Kästchen in beiden Mustern optional, nicht Teil von `raw` (Grund: sonst doppeltes Kästchen, Ausnahme für nachgelagerte ACs bräche; siehe Spec).
- `[x]` in der Spec ist kein Beweis, Checkliste startet offen (Spec).
- Patch-Version 4.67.1 im selben Zug (Vorgabe Rolle Bauen).

## Offene Punkte
- Gegenprüfung steht aus. Gesamte Testsuite nicht gelaufen, nur gezielte Dateien (248 grün).

## Dateien
- Spec: `docs/specs/modules/ac-ankreuzkaestchen-758.md`; Briefing: `docs/briefings/issue-758-ac-ankreuzkaestchen.md`
- Code: `core/hooks/hook_utils.py`, `core/agents/spec-writer.md` (+ Generate, Versionsstellen, CHANGELOG)
- Test: `tests/test_ac_ankreuzkaestchen_758.py`
- Läufe (nur lokal): `test-red-output.txt`, `green-targeted.txt` in diesem Ordner

## Nächster Schritt
Prüfen: Workflow `issue-758-ac-ankreuzkaestchen` steht in `phase6_implement`, GREEN automatisch freigegeben; weiter ab `/50-implement` Step 7.
