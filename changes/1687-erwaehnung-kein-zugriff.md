bump: patch

### Fixed — Erwähnen einer Geheimnisdatei ist kein Zugriff (#1687)
- `bash_gate.py` und `secrets_guard.py` sperren einen Befehl nicht mehr, wenn er eine Geheimnisdatei nur nennt: Auftragstext (`herdr-app … --task`, `hc send`, `claude "…"`, `workflow.py melden`), `echo`/`printf`-Text, Suchmuster von `grep`/`rg`/`git grep`, Heredoc-Skripte, die die Datei nicht öffnen, und Attribute wie `self.env` im Programmtext.
- Echte Zugriffe bleiben gesperrt, auch über Variable, Schleife, `xargs`, `$(…)`, `ssh`, `bash -c` oder ein Skript, das die Datei öffnet. Im Zweifel gilt eine Erwähnung als Zugriff. Neu erkannt: `cat server.pem; ls`.
- Die Prüfung liegt jetzt einmal in `core/hooks/secret_refs.py` statt doppelt in beiden Hooks.
