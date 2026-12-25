# Mini-Spec: Schlanke Plugin-Fassung über Auslieferungszweig (#1628)

Befund (25.12.2026): `.claude-plugin/marketplace.json` liefert mit `"source": "."` das ganze Repo aus;
die Fassung 4.119.3 im Zwischenspeicher des MacBook ist 57 MB groß (`docs/artifacts` 33 MB, `tests` 8 MB,
`docs/specs` 5,4 MB, `docs/context` 1,9 MB, `docs/briefings` 1,8 MB; `core` nur 2,7 MB).

Laufzeit-Lesezugriffe belegt (grep über `core/`, `hooks/`, `scripts/`, `skills/`, `modules/`):
alle Verweise auf `docs/artifacts`, `docs/specs`, `docs/context`, `docs/briefings`, `docs/stories`,
`tests/` meinen das **Projekt** des Anwenders (cwd bzw. Projekt-Root, z. B. `qa_gate.py:855`,
`evidence_gate.py:235`, `config_loader.py:818`), nie den Plugin-Ordner. Aus dem Plugin-Ordner selbst
werden nur `docs/befehle/*.md`, `docs/bedienung.md`, `docs/dirigent.md` u. ä. als Hintergrund gelesen
(„Hintergrund: `docs/befehle/…` im Plugin“); diese bleiben drin.

Claude-Code-Doku (code.claude.com/docs, plugin-marketplaces/marketplace-reference): Ein Plugin-Eintrag
darf `{"source": "github", "repo": "owner/repo", "ref": "<Zweig>"}` nutzen; kopiert wird der Stand dieses
Zweigs, die Version kommt aus dessen `.claude-plugin/plugin.json`. Einen Ausschluss-Mechanismus
(`.claudeignore` o. ä.) gibt es nicht.

## Entscheidung
Auslieferungszweig `plugin-dist` statt Unterordner-Quelle. Unterordner hieße, `core/`, `hooks/`,
`skills/` … zu verschieben und alle Pfade in Tests, CI und Projekten anzupassen (großer Umbau, Bruchgefahr).
Der Zweig enthält den Baum von `main` ohne die Ausschluss-Liste; jeder Stand ist ein normaler Commit
auf dem vorherigen (kein Zwangs-Push). Alternative, die kippen würde: Würde Claude Code eine
Ausschluss-Datei unterstützen, wäre sie einfacher als ein eigener Zweig.

## Scope
- neu `scripts/build_plugin_dist.py`: baut aus einem Commit den gefilterten Baum (`git read-tree` in
  einen eigenen Index, ausgeschlossene Pfade entfernen, `write-tree`, `commit-tree` mit dem bisherigen
  Kopf von `plugin-dist` als Eltern), gibt `DIST_SHA=` und `DIST_BYTES=` aus. Ausschluss-Liste als eine
  Konstante: `docs/artifacts`, `docs/specs`, `docs/context`, `docs/briefings`, `tests`.
- `.github/workflows/release.yml`: nach erfolgreicher Veröffentlichung (Tag gesetzt) Schritt
  „Auslieferungszweig aktualisieren“: Skript auf dem Release-Commit, normaler Push auf `plugin-dist`
  per Deploy Key; über `workflow_dispatch` nachholbar.
- `.claude-plugin/marketplace.json`: `"source": {"source": "github", "repo": "henemm/agent-os-openspec", "ref": "plugin-dist"}`.
- `docs/architektur.md`: Absatz zur Auslieferung; `changes/1628-plugin-fassung-schlank.md`.

## Acceptance Criteria
- **AC-1:** Given ein Commit von `main` / When `build_plugin_dist.py` ihn verarbeitet / Then enthält der
  Ergebnis-Baum keinen Pfad unter den fünf ausgeschlossenen Ordnern, aber jeden anderen Pfad des
  Quell-Baums byte-gleich (u. a. `.claude-plugin/plugin.json`, `hooks/hooks.json`, `core/`, `skills/`,
  `scripts/`, `docs/befehle/`), und der Gesamtumfang (`DIST_BYTES`) ist ≤ 20 MB.
- **AC-2:** Given ein vorhandener `plugin-dist`-Kopf / When das Skript erneut läuft / Then ist der neue
  Commit dessen Nachfahre (Push ohne Zwang möglich); ohne vorhandenen Kopf entsteht ein Wurzel-Commit.
  Ist der Baum unverändert, entsteht kein neuer Commit (`DIST_SHA` = alter Kopf).
- **AC-3:** Given der schlanke Baum entpackt in einen leeren Ordner / When jeder in `hooks/hooks.json`
  registrierte Hook mit `CLAUDE_PLUGIN_ROOT=<Ordner>` und leerem Ereignis gestartet wird / Then bricht keiner
  mit fehlender Datei oder fehlendem Modul ab; jede in `skills/*/SKILL.md` genannte Plugin-Datei
  (`docs/befehle/…`, `core/hooks/…`, `scripts/…`) existiert dort.
- **AC-4:** Given `marketplace.json` / When Claude Code den Marktplatz liest / Then zeigt der Eintrag
  `agent-os-openspec` auf `github`/`henemm/agent-os-openspec`/`ref: plugin-dist`; `claude plugin validate`
  meldet keinen Fehler.
- **AC-5:** Given `release.yml` / When eine Version veröffentlicht wurde / Then aktualisiert ein Schritt
  `plugin-dist` ohne `--force`; scheitert er, ist der Lauf rot (main und Tag bleiben, wie sie sind).
- **AC-6 (nachgelagert):** Nachweis nach Auslieferung: Die erste Fassung nach diesem PR liegt im Zwischenspeicher
  mit ≤ 20 MB, Sitzungsstart-Hooks laufen damit; `docs/artifacts` bleibt auf `main` und unter festen
  Commit-Adressen erreichbar.

## Migrationspfad
Vor dem Merge wird `plugin-dist` einmal aus dem aktuellen `main` angelegt (gleiche Version wie
installiert, daher kein Update), damit der Marktplatz-Eintrag nie ins Leere zeigt. Nach dem Merge holt
die automatische Aktualisierung (autoUpdate) den Marktplatz, sieht über `plugin-dist` die höhere Version
und installiert die schlanke Fassung; Name, Befehle, Hooks und Einstellungen bleiben gleich.
Rückweg: `source` wieder auf `"."` setzen.

## Was darf sich nicht ändern
Plugin-Name, Befehle, Hooks, Versionsfolge, Release-Ablauf auf `main`, Inhalt von `main` (Nachweise bleiben im Repo).

## Test Plan
`tests/test_plugin_dist_1628.py` (rot vor, grün nach der Änderung): AC-1 bis AC-5 an einem echten
Baum des Repos in einem Wegwerf-Klon bzw. Wegwerf-Index.

## Inline-Test
- [ ] `tests/test_plugin_dist_1628.py`
