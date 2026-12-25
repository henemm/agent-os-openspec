bump: patch
### Fixed — Standard-Testbefehl in der Repo-Config (#1589)
- `qa_gate.test_command` steht jetzt auf `bash scripts/run_tests.sh`; `qa_gate.py --run` funktioniert damit in Arbeitskopien ohne lokale Überschreibung.
- Neu: `scripts/run_tests.sh` nimmt ein Python mit pytest, pyyaml und xdist, sonst legt es einmalig ein venv unter `~/.cache/openspec-test-venv` an, und startet `pytest tests/ -n 4`.
