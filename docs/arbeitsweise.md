# Arbeitsweise in diesem Repo

Für jede Sitzung an `agent-os-openspec`, auch in der Cloud. Ergänzt den Abschnitt „Rollen und
Zusammenarbeit“ in `CLAUDE.md` um die festen Projektregeln, die bisher nur im lokalen Gedächtnis
einzelner Rechner standen. Stand: PO-Vorgaben Hennings bis 2026-11-08.

## Grundsätze

- **Flow vor Abwehr** (Henning, 2026-12-05, Epic #734). Das Framework soll einen optimalen
  Entwicklungs-Flow unterstützen, nicht jeden denkbaren Umgehungsversuch ausschließen: richtiger
  Kontext für jeden Schritt, `/clear` an Phasengrenzen mit kompakter Übergabe, sparsamer
  Token-Verbrauch. Neue Härtung gegen absichtliches Umgehen wird nicht mehr gebaut; Schutz gegen
  echte Versehen (Secrets, Hauptstand, Datenverlust) bleibt. Bei neuen Issues und Prioritäten zählt:
  Macht es den Flow besser oder den Kontext kleiner? Reine Abwehr-Härtung wird zurückgestellt.
- **Gründlichkeit vor Geschwindigkeit.** Fertig heißt: es funktioniert beweisbar, nicht „Code
  geschrieben“. Jeder Schritt eines Slash-Commands wird so ausgeführt, wie er dort steht (Agenten,
  Reihenfolge), keine selbstgebauten Umwege. Gibt ein Gate einen Befehl vor, genau diesen ausführen;
  behindert ein Gate den Flow ohne Nutzen, wird das als Issue unter #734 festgehalten, nicht umgangen.
- **Recherche zuerst.** Bei jedem Fehler und jeder unbekannten Schnittstelle (Claude-Code-Hooks,
  Settings, Plugins, GitHub Actions) zuerst die wörtliche Fehlermeldung und die aktuelle Doku suchen,
  dann erst Theorien bilden. Quellen im Ergebnis nennen.
- **Reproduktion zuerst.** Kein Fix ohne selbst ausgelösten Fehler; der Fix ist erst belegt, wenn
  derselbe Ablauf den Fehler nicht mehr zeigt. Ist der Ausgangszustand weg, ihn in einer
  Wegwerf-Kopie wiederherstellen.
- **Zwei feste Abschlusszeilen in PR-Text und Issue (#1740; seit #1767 ohne sie kein Zusammenführen von Code).** `Rot vorher:` Testname
  und Fehlerzeile vom alten Stand oder Verweis auf den `test:`-Schritt vor dem Code; `Benutzt:` helles
  Bild über die feste Commit-Adresse bzw. bei Hintergrunddiensten der echte Lauf mit Zeit.
- **„Hat es bisher funktioniert?“** vor jeder Ursachensuche klären. Eine Verschlechterung grenzt die
  Suche auf die Änderungen seit dem letzten guten Stand ein (`git log`, `CHANGELOG.md`).
- **In Alternativen denken.** Jede Analyse und Empfehlung nennt mindestens eine echte Alternative
  und welche frühere Entscheidung (Spec, ADR) dafür kippen würde. Getroffene Entscheidungen sind
  Arbeitsstand, kein Gesetz; Sunk Cost ist kein Argument.
- **Regeln vor Modell.** Was deterministisch lösbar ist, wird mit Regeln gebaut; ein Sprachmodell
  bekommt nur, was Sprachverstehen erfordert.
- **Nur-Lese-Recherche als Explore** (#834, Epic #734). Wer nur sucht und liest, startet als
  `Explore`-Teilagent (mit `model`, meist Haiku oder Sonnet), nicht als `general-purpose`: dieser lädt
  Skill-, Agenten- und Werkzeuglisten samt aller CLAUDE.md und kostet für dieselbe Frage rund das
  2,5-Fache (Messung 2026-12-08: 60,9 gegen 23,6 Tsd. Tokens). Ergebnisdateien schreibt der
  Hauptkontext; parallel nur so viele Agenten, wie es getrennte Fragen gibt. `general-purpose` bleibt
  für Teilagenten, die schreiben, und als Rückfall für fehlende benannte Agenten.
- **Keine manuellen Tests für Henning.** Alles wird automatisiert geprüft; nie „bitte manuell
  testen/prüfen“.

## Umgang mit Henning (PO)

- **Einzige Eingabe von ihm im Workflow:** die Freigabe-Wörter (`approved`, `go`, `override`, …)
  als getippte Textzeile, weil `phase_listener.py` nur getippte Prompts sieht. Ist die Entscheidung
  dahinter eine echte Wahl, wird sie zusätzlich per `AskUserQuestion` gestellt.
- **Keine Frage ohne Kontext:** vorher in derselben Nachricht ein zusammenhängender Block in
  Alltagssprache (worum es geht, welches Problem es löst, was sich für ihn ändert, was er
  entscheiden soll), erst dann die Frage. Sagt er „mir fehlt der Kontext“, erst erklären, nicht
  erneut fragen.
- **Gate- und Sicherheits-Designfragen entscheidet Claude** (was ein Gate sperrt, Known
  Limitations, Prüfung an der Quelle) nach Best Practice und berichtet Entscheidung und Quelle.
  Gefragt wird nur, wenn sich sein Arbeitsablauf spürbar ändert (etwa ein neues Wort, das er tippen
  muss), und dann mit fertiger Empfehlung.
- **Kleine Infra-/Hook-Korrekturen:** Henning hat dafür den Weg über `override` statt des vollen
  Freigabe-Durchlaufs gewählt (2026-09-21). Analyse, Reproduktion und Regressionstests bleiben
  Pflicht.
- **Start-Hinweis des Banners** (veraltete Kurzbefehle, Haupt-Ordner hinter `origin/main`): Claude
  erledigt die genannten Wartungsschritte sofort selbst; Henning versteht diese Meldung nicht.
- **Präferenzen sofort im Repo festhalten.** Äußert Henning eine Vorgabe, gehört sie in derselben
  Antwort in `CLAUDE.md` oder diese Datei. Lokales Gedächtnis allein reicht nicht, Cloud-Sitzungen
  sehen es nicht.
- **Nichts geht an den PO, bevor der echte Weg belegt ist (#1683).** Was er selbst benutzen soll (Link, Knopf, Karte, Befehl), setzt oder zeigt keine Sitzung ein, bevor der echte Weg so belegt ist, wie er ihn benutzt. „Beleg beim ersten Einsatz im Betrieb“ ist kein Abschlussgrund: lässt sich der Weg nicht automatisiert belegen, bleibt die Funktion abgeschaltet und das Ticket offen, und der PO erfährt das; ein Ticket mit offenem Nachweis wird nicht geschlossen, solange seine Funktion schon an den PO ausgespielt wird.
- Nach einem abgeschlossenen Auftrag (gemergt, Issues aktuell) auf `/clear` hinweisen, mit einem
  Satz, was die nächste Sitzung als Erstes aufgreift.

## Aufgaben und Issues

- **Jede Aufgabe beginnt mit `/00-intake #<N>`.** Andere Einstiege werden nicht empfohlen.
- **Vor jedem neuen Issue die offenen durchsuchen**, nach dem Mechanismus („briefing“, „worktree“),
  nicht nach dem eigenen Titel. Gibt es eins, kommt der Mehrwert als Kommentar dorthin.
- **Mehrere Befunde:** jeder wird vor Sitzungsende entweder behoben und committet oder als eigenes
  Issue angelegt; sonst geht er mit `/clear` verloren.
- **Folgearbeit nach Ziel bündeln**, nicht ein Mini-Issue je Befund. Gehen Einzel-Issues vollständig
  in einem Sammel-Issue auf, werden sie mit „Aufgegangen in #X“ geschlossen.
- **„Nicht mehr umsetzen“ heißt schließen** (`not planned`, mit Grund und Datum), nicht nach hinten
  schieben.
- **Parallele Sitzungen:** Vor der Implementierung und vor jedem Commit Issue-Status, offene PRs und
  `origin/main` prüfen; hat eine andere Sitzung dasselbe schon gebaut oder offen, nicht doppelt bauen.

## Ausliefern

- **Weg:** eigener Branch → PR mit `Closes #<N>` → CI (`tests` immer; `release-readiness`
  bei PRs; Spec-Gate und Adversary-Gate entfielen mit #1712) → Squash-Merge (Repo-Konvention: Commit-Titel endet mit `(#<PR>)`).
  `scripts/ship.py` erledigt Push, PR, CI-Warten und Merge in einem Aufruf. Der Zweig wird vor
  dem Merge auf den Stand der Basis gebracht, die CI läuft erneut (#1426).
- **CI wirklich abwarten:** `gh pr checks <N> --watch` bis alle Checks fertig sind. `gh pr merge
  --auto` hat hier früher sofort gemergt, ohne auf `tests` zu warten.
- **Notizdatei statt CHANGELOG und Versions-Bump** (#1326, ersetzt den Bump im PR aus #640): Jede
  Änderung, auch bei Einzel-Auslieferung, bringt nur `changes/<Issue>-<kurzname>.md` mit (erste Zeile
  `bump: patch|minor|major`, danach ein CHANGELOG-Block ab `### ` mit `#<Issue>`; Format in
  `changes/README.md`). Kein PR fasst `plugin.json`, README-/`CLAUDE.md`-Version, CHANGELOG-Kopf oder
  Versions-Marker in `skills/` und `.claude/commands/` an; so geraten gleichzeitig fertige PRs dort nie in
  Konflikt. `release-readiness` prüft das Notizformat und meldet Notiz plus eigenen Bump als rot.
- **Veröffentlichung:** `release.yml` führt nach dem Merge alle Notizen per
  `scripts/release_notes.py build` zu einer Version zusammen (höchste Stufe gewinnt), schiebt den
  Versions-Commit per Deploy Key (`RELEASE_DEPLOY_KEY`) auf `release/v<x.y.z>`, wartet auf die
  Pflicht-Checks (kurzer Testumfang nur bei Tested-Nachweis #633 und identischem Nachbau), schiebt ihn
  ohne Zwang auf `main`, setzt Tag und Release und löscht den Hilfszweig. Ist `main` inzwischen weiter,
  nimmt der nächste Lauf alle Notizen zusammen. Ein PR nach altem Muster mit eigenem Bump wird weiter
  wie bisher veröffentlicht (Rückweg).
- **`RELEASE=yes` heißt ausgeliefert (#1806):** `ship.py` meldet es erst, wenn Versionsstand, Release und
  `plugin-dist` stehen, und verteilt erst danach. Jeder Lauf von `release.yml` legt ein fehlendes Release an
  (bis zu vier Versuche) und zieht `plugin-dist` nach. Bei `RELEASE=pending` den letzten Lauf ansehen und,
  wenn er rot ist, erneut starten (`gh run rerun <id>`); das ist gefahrlos. Danach
  `python3 core/hooks/plugin_refresh.py run` starten, sonst holt erst eine neue Sitzung die Version ab.
- **Release gehört zum Ausliefern** (Henning, 2026-11-21: „Warum muss ich dich daran erinnern?“): Ein
  Auftrag gilt erst als erledigt, wenn die neue Version veröffentlicht ist, ohne Rückfrage. Bei
  Einzel-Auslieferung geschieht das mit dem Merge des Fix- oder Feature-PRs selbst; nur wenn mehrere
  Issues eines Auftrags gebündelt werden, folgt nach ihren Merges sofort ein gemeinsamer Release-PR.
- **Nachgelagerte ACs** (#444): Ein AC, das erst nach dem Merge belegbar ist, trägt in der Spec das
  Label `- **AC-3 (nachgelagert):** …`. Das Dialog-Gerüst schreibt es als `- [ ] … — NACHGELAGERT`;
  Phase 8 blockt, bis nach dem Merge `workflow.py nachweis AC-3 '<beleg, mindestens 10 Zeichen>'` den
  Beleg einträgt (Meldung „AC-3 nachgelagert, noch ohne Nachweis“); gilt auch für Staging-ACs
  (Nachweis erst nach Deploy), #1610. Die frühere Regel „Refs statt Closes“ in `ship.py` entfiel mit #1712.
- Konsumenten-Projekte erhalten die neue Version per Plugin-Update
  (`claude plugin update agent-os-openspec@henemm-private`); das führt Claude aus, nie Henning.
- Hook-Dateien (`core/hooks/`) nie per Bash oder Skript schreiben, nur per Edit über die Gates.

## Tests lokal

- Im System-Python fehlt `pytest`. Eigenes venv im Sitzungs-Scratchpad anlegen und **immer**
  `pip install pytest pyyaml pytest-xdist` (ohne `pyyaml` brechen mehrere Module schon beim Einsammeln ab), dann
  `python -m pytest tests/ -n 4 -q --no-header -rfE --tb=short` mit diesem venv (lange Läufe in eine
  Datei, in den Kontext nur `tail -n 30`). `-n 4` statt `-n auto`: auf geteilten Rechnern belegt `auto`
  alle Kerne, und Tests mit knappen Zeitgrenzen werden unter dieser Last rot (#605).
- Volläufe laufen je Rechner nacheinander (#1033): ein `pytest`-Lauf über Testordner nimmt die
  Sperre aus `core/hooks/volllauf_sperre.py` (Ablage `~/.openspec/volllauf/`); ein zweiter Volllauf
  wartet sichtbar (Meldung sofort und alle 5 Minuten) und startet von selbst. Einzelne Dateien, `-k`
  und `--collect-only` warten nie. Wer wartet: `python3 core/hooks/volllauf_sperre.py status`.
  Einen wartenden Lauf nicht in eine eigene kurze Zeitgrenze (`timeout 570`) packen. Andere Projekte
  melden sich mit `volllauf_sperre.pytest_anmelden(config, "<projekt>")` in `pytest_configure` an
  oder mit `qa_gate.serial_run: true` für `qa_gate.py --run` (Wartezeit zählt nicht gegen `run_timeout`).
  Wartet der Projekt-Testbefehl selbst auf Rechnersperren: `qa_gate.start_signal: true` (#879); der Befehl legt
  `$QA_GATE_START_FILE` an, sobald die Tests beginnen. Bis dahin gilt nur `qa_gate.wait_timeout` (Standard 21600 s);
  ein Lauf, der davor endet oder die Wartegrenze reißt, ist „NICHT GELAUFEN“ (Exit 3, kein BROKEN, kein Stempel).
- Neue Tests ohne Wanduhr-Grenzen (#816): Nebenläufigkeit über einen Freigabe-Schalter (Stub wartet
  auf eine Datei/ein Event) statt „fertig in unter X s“, Laufzeitbudgets über CPU-Zeit
  (`resource.getrusage(RUSAGE_CHILDREN)`) statt `time.time()`; Zeitlimits von Fakes großzügig.
- `scripts/release_check.py` mit demselben venv-Python starten, sonst
  meldet `release_check` eine rote Suite, die nur am fehlenden `pytest` liegt.

## Cloud-Sitzungen und Plugin

- Die Cloud lädt keine Plugins, auch nicht über `enabledPlugins` in der Projekt-`settings.json`
  (#520). Darum steht dort bewusst kein `enabledPlugins`: Die Gates laufen in der Cloud aus dem
  `hooks`-Block der `.claude/settings.json` (nur bei `CLAUDE_CODE_REMOTE=true`), lokal aus dem
  installierten Plugin, nie doppelt. Nach jeder Änderung an `hooks/hooks.json`
  `python3 scripts/sync_cloud_hooks.py` ausführen.
- Die Kurzbefehle unter `.claude/commands/` liefern ohne geladenes Plugin den Befehlstext aus
  `skills/<name>/SKILL.md` nach.
- Die Agenten liegen als markierte Kopien von `core/agents/` unter `.claude/agents/` (#577), damit
  sie in der Cloud als eigene Typen mit ihrem Frontmatter-Modell starten. Nach jeder Änderung an
  `core/agents/` `python3 scripts/sync_cloud_agents.py` ausführen; der Release-Check (Zeile
  „Cloud-Agenten") blockt Drift.
