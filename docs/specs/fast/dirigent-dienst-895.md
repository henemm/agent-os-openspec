# Mini-Spec: dirigent-dienst (Issue #895, Teil von Epic #894)

Heute führt nur eine Claude-Sitzung (`/dirigent`) den Plan von `dirigent.py plan` aus; „einer Sitzung etwas sagen“ trägt nicht (#886, #891).
Dieser Schritt macht aus `dirigent.py` einen Dienst ohne Modell: `dirigent.py run` führt Starten und Schließen selbst aus.
Der Takt (Cron, Heartbeat) ist #896, unklare Fälle an Claude sind #897; beides nicht Teil hier.

## Entscheidung

Regeln vor Modell: `plan()` bleibt unverändert die einzige Entscheidungsstelle; neu ist nur die Ausführung und eine Auftragsliste, die nicht an eine Sitzung gebunden ist.
Alternative „Dirigent-Sitzung bleibt, Skript nur als Aufpasser“ verworfen (Epic #894: zwei Mechanismen um dieselben Plätze).

## Scope

- In: neues `core/hooks/dirigent_dienst.py` (Auftragsliste, Lauf, Ausführung, Sperre, Protokoll);
  `core/hooks/dirigent.py` (Befehle `run`, `auftrag`, Auftrag statt Sitzungs-Auftrag als Quelle von `_runde`);
  `core/hooks/herdr_bridge.py` (Fernstart ohne `--machine` für den eigenen Rechner, ohne eigene Pane);
  `core/commands/dirigent.md` (+ generiertes `skills/`), Test, CHANGELOG, Version.
- Out: Cron und Heartbeat (#896), Claude-Start bei Fehlern (#897), Umstellung der Sitzung henemm-infra #690, Telegram/Claude MQ.

## Regel

- **Auftragsliste:** JSON-Datei `auftraege.json` im Ordner `$OPENSPEC_DIRIGENT_DIR` (Standard `~/.openspec/dirigent/`), atomar geschrieben.
  `dirigent.py auftrag add <repo> #<Epic>` oder `auftrag add <repo> #<N> #<M> …` (geordnete Kette; Glieder auch `<repo>#<N>` für ein anderes Repo, z. B. #888 → #891),
  `auftrag list`, `auftrag remove <Schlüssel>`. Gleicher Auftrag zweimal = ein Eintrag. Nummern in einer Kette müssen über Repos eindeutig sein, sonst Ablehnung.
- **Soll einer Kette:** jedes Glied hat als Vorgänger das davor; Status und offener PR je Glied per `gh` im jeweiligen Repo. Epic-Aufträge nutzen `_soll` wie bisher.
- **Lauf `dirigent.py run`:** nimmt eine Dateisperre (`flock`, nicht blockierend; belegt = Ausgabe „läuft schon“, Exit 0), geht die Aufträge der Reihe nach durch, ruft je Auftrag `plan()` und führt jede Aktion aus. Ein Lauf = eine Runde je Auftrag, kein Warten.
  Gestartete Issues werden im Dienst-Zustand (`zustand.json` im selben Ordner) vermerkt und zählen 5 Minuten als belegt, auch für spätere Aufträge desselben Laufs (Plätze werden nicht doppelt vergeben).
- **Aktionen:** `starten` = Sitzung mit `/00-intake #<N>` im Ordner des Repos (Ortsregel #888 und Pfad #887 unverändert), eigener Arbeitsbereich, ohne Übergabe-Vermerk (`handoff=False`), Etikett `#<N>`;
  `schliessen` = Arbeitsbereich der Pane auf dem jeweiligen Rechner schließen, schon weg = Erfolg;
  `melden_*` und `fehler` = nur Protokollzeile (Weiterleitung folgt in #896/#897); `melden_rechner` ebenso, ohne Telegram.
- **Ohne eigene Pane:** der Dienst läuft ohne herdr-Sitzung. Start auf allen Rechnern geht deshalb über den Fernstart-Weg (`herdr [--machine <m>] workspace create`, Ordnerprüfung der neuen Pane); für den eigenen Rechner entfällt `--machine` und die Pfadübersetzung. Nötig ist nur `HERDR_BIN_PATH`.
- **Seitenleiste:** nach einem Lauf mit Start oder Schließen ruft der Dienst `unteraufgaben-seitenleiste.sh` aus `henemm-infra` (Server `~/henemm-infra`, Mac `~/Developer/henemm-infra`) für den Auftrag auf; fehlt das Skript oder scheitert es, nur Protokoll.
- **Idempotenz und Fehler:** zweiter Lauf direkt danach startet nichts doppelt (Zustand, Claims, sichtbare Sitzungen). Scheitert eine Aktion, laufen die übrigen weiter; der Lauf endet dann mit Exit 1 (Heartbeat erst bei Exit 0, Readiness). Kein Auftrag = Exit 0, Meldung „kein Auftrag“.
- **Protokoll:** je Aktion eine JSON-Zeile (Zeit, Auftrag, Aktion, Ergebnis) in `dirigent.log` im selben Ordner, auf 1000 Zeilen begrenzt.
- Bestehende Befehle `plan`, `warten`, `ausfall`, `gestartet` und die Sitzungs-Registrierung bleiben unverändert nutzbar.

## Acceptance Criteria

- **AC-1:** `auftrag add agent-os-openspec #894` und `auftrag add henemm-infra #888 #891` legen je einen Eintrag an; ein zweites Hinzufügen desselben Auftrags erzeugt keinen zweiten; `auftrag list` zeigt beide, `auftrag remove` löscht gezielt.
- **AC-2:** Bei einer Kette `#888 → #891` startet `run` nur #888, solange #888 offen ist, und erst #891, wenn #888 geschlossen ist; die Reihenfolge gilt auch, wenn die Glieder in verschiedenen Repos liegen.
- **AC-3:** `run` führt `starten` mit `/00-intake #<N>`, dem Repo-Ordner und dem Etikett `#<N>` über den Fernstart-Weg aus, auf dem eigenen Rechner ohne `--machine` und ohne Pfadübersetzung, auf einem Mac mit `--machine <Rechner>`; ohne `HERDR_BIN_PATH` oder eigene Pane funktioniert der Start (geprüft mit einem Test-herdr).
- **AC-4:** `run` führt `schliessen` für Panes geschlossener Issues aus (Arbeitsbereich der Pane geschlossen); ist die Pane schon weg, gilt das als Erfolg und nicht als Fehler.
- **AC-5:** Zwei `run` nacheinander starten dasselbe Issue nicht zweimal (Zustand hält den Start 5 Minuten als belegt); zwei gleichzeitige `run` führen nur einen Lauf aus, der zweite meldet „läuft schon“ mit Exit 0.
- **AC-6:** Ein Start, der in Auftrag A Plätze belegt, verringert die freien Plätze für Auftrag B im selben Lauf; kein Rechner wird über seine Plätze hinaus belegt.
- **AC-7:** Scheitert ein Start oder Schließen, wird es protokolliert, die übrigen Aktionen laufen weiter und `run` endet mit Exit 1; bei lauter Erfolgen oder ohne Aktionen endet es mit Exit 0; `melden_*` allein ergibt Exit 0.
- **AC-8:** Jede Aktion steht als JSON-Zeile in `dirigent.log`, die Datei bleibt bei 1000 Zeilen; die Seitenleiste wird nach Start/Schließen einmal aktualisiert, ein fehlendes oder scheiterndes Skript bricht den Lauf nicht ab.
- **AC-9:** `core/commands/dirigent.md` beschreibt `run` und `auftrag` samt Hinweis, dass Takt und Heartbeat in #896 folgen; Befehlstext und Generat `skills/` sind gleich; die bisherigen Tests der Dirigent-Befehle bleiben grün.

## Test Plan

Neue Datei `tests/test_dirigent_dienst_895.py`, zuerst rot: Auftragsliste (AC-1), Ketten-Soll mit gefälschtem `gh` (AC-2), Start/Schließen gegen ein Test-herdr-Skript in `HERDR_BIN_PATH` ohne eigene Pane (AC-3, AC-4), Zustand und Sperre mit zwei Läufen (AC-5), Platzverteilung über zwei Aufträge (AC-6), Exit-Codes bei Teilfehlern (AC-7), Protokollgrenze und Seitenleiste (AC-8), Doku-Gleichheit (AC-9). Bestehende `tests/test_dirigent*.py` laufen unverändert mit.

## Definition of Done

Neue und bestehende Dirigent-Tests grün, Syntaxprüfung der Hooks, `sync_skills.py` ausgeführt, CHANGELOG und Version erhöht, Gegenprüfung (Adversary) einmal, Durchlauf von `run` mit Test-herdr als Artefakt abgelegt.
