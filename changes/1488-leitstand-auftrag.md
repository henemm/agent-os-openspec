bump: patch
### Fixed — Laufende Leitstände bekommen geänderte Regeln automatisch (#1488)

- Ein Leitstand behielt bis zu seinem Ende den Auftrag vom Start und bat deshalb nach einem Plugin-Update weiter den PO um `approved`. Der neue Hook `leitstand_auftrag.py` vergleicht den Startauftrag mit der aktuellen Rolle und weist bei Abweichung einmal je Sitzung und Textstand auf die neue Fassung hin, nach `/clear` und Komprimierung erneut.
- `docs/bedienung.md` sagt jetzt richtig, dass der Leitstand Specs mit `approved` freigibt.
