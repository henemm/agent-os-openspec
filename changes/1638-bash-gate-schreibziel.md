bump: patch
### Fixed — bash_gate: kein Fehlalarm bei bloßer Erwähnung geschützter Pfade (#1638)
- Der Schutz „Direct state file manipulation“ schlägt nur noch an, wenn ein geschützter Pfad echtes Schreibziel ist (Umleitung, bekannte Schreiber); reine Leser wie `grep`/`cat` bleiben frei.
- Unbekannte Befehle und Substitutionen (`$(…)`, Backticks) bleiben fail-closed.
