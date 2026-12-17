# Übergabe #758 (Stand nach Schritt Prüfen)

## Ziel
Acceptance Criteria mit Ankreuzkästchen (`- [ ] **AC-1:** …`) werden erkannt (Issue #758).

## Entscheidungen
- Urteil VERIFIED, 10/10 Punkte (Grund: `adversary-dialog.md`, Gesamtlauf 7167 bestanden, 0 rot).
- Keine Doku-Änderung nötig (CHANGELOG steht; nichts, was Benutzer tippen oder einstellen).
- Workflow steht in `phase8_complete`, `ship_status` offen.

## Offene Punkte
- Hauptstand (#1144, belegt 4.67.1) ist eingeholt, Stand trägt 4.67.2; die Commit-Meldung des Fix nennt noch „Release 4.67.1“, beim PR-/Squash-Titel 4.67.2 setzen.
- PR #1171 (#1077) will ebenfalls 4.67.1 oder höher; Nummer kurz vor dem Merge prüfen.
- Lokal auf macOS 43 rote Tests in `tests/test_evidence_gate_447.py` (auch am Basisstand): `_xc_env` wirft `/usr/bin` samt git aus dem PATH. Umweg: git-Verweis in eigenem Ordner vorn im PATH. Eigenes Issue wert.

## Dateien
- Spec: `docs/specs/modules/ac-ankreuzkaestchen-758.md`
- Code: `core/hooks/hook_utils.py`, `core/agents/spec-writer.md` (+ Generate, Versionsstellen, CHANGELOG)
- Test: `tests/test_ac_ankreuzkaestchen_758.py`
- Prüfprotokoll: `docs/artifacts/issue-758-ac-ankreuzkaestchen/adversary-dialog.md`

## Nächster Schritt
Ausliefern.
