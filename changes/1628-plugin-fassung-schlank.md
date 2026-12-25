bump: minor

### Changed — Schlanke Plugin-Fassung über den Auslieferungszweig (#1628)

- Das installierte Plugin ist deutlich kleiner (bisher rund 57 MB, jetzt unter 20 MB): Prüfnachweise, Specs, Übergaben, Briefings und Tests werden nicht mehr mitgeliefert. Befehle, Hooks, Einstellungen und die Doku unter `docs/befehle/` bleiben gleich.
- Der Marktplatz zeigt dafür auf den Zweig `plugin-dist`; `release.yml` aktualisiert ihn nach jeder Veröffentlichung mit `scripts/build_plugin_dist.py` (normaler Push, nachholbar über einen manuellen Lauf). Auf `main` bleibt alles wie bisher.
- Migration: keine Handarbeit. Die automatische Aktualisierung holt die nächste Version schon aus dem schlanken Zweig.
