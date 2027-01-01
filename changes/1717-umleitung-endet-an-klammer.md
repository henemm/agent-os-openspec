bump: patch

### Fixed — Umleitung in einer Befehlsersetzung endet an der Klammer (#1717)
- `G=$(ls -d x 2>/dev/null)/core/guard.py` wird nicht mehr als Schreiben auf eine fremde Datei gesperrt (auch mit Backticks). Echte Schreibziele dahinter (`$(…)>/etc/foo`, `| tee`) bleiben gesperrt, ebenso eine Ersetzung direkt hinter `>` oder `tee` (`> $(…)/foo`).
