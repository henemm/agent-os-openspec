bump: patch

### Fixed — Edit-Gate erkennt Python-Testdateien neben dem Code (#1519)

- `test_*.py` und `*_test.py` gelten in `phase5_tdd_red` als Testdateien; Hook-Ordner (`hooks/`) bleiben ausgenommen.
