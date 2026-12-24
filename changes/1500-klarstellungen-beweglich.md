bump: patch
### Fixed — „Klarstellungen“ in freigegebener Spec hält das Briefing gültig (#1500)
- `klarstellungen` und `clarifications` sind verschiebbare Spec-Abschnitte (`SPEC_MOVABLE_SECTIONS`); ein Nachtrag macht das PO-Briefing nicht mehr „veraltet“.
- Neue Tests `tests/test_klarstellungen_beweglich_1500.py` (AC-1 bis AC-3).
