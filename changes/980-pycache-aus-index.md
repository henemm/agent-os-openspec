bump: patch

### Fixed — keine eingecheckten `__pycache__`-Dateien mehr (#980)

- 19 versehentlich versionierte `__pycache__/*.pyc` (`core/hooks/`, `tests/`) sind aus dem Index entfernt; lokale Dateien bleiben. `.gitignore` nennt den Ordner schon, wirkt aber nicht auf bereits erfasste Dateien. Die Aussage im CHANGELOG 4.48.68 („entfernt“) stimmt damit erst jetzt.
- Neuer Test `tests/test_keine_pycache_im_index_980.py` hält sie draußen. Weder Hooks noch Plugin-Paket erwarten die `.pyc`-Dateien aus dem Repo (Suche ohne Treffer).
