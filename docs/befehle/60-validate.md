# Hintergrund zu /60-validate

Begründungen und Sonderfälle zu core/commands/60-validate.md; der Befehlstext enthält Ablauf und Pflichtschritte.

## Wiedereinstieg via Issue-Nummer (nach `/clear`)

Der komplette State überlebt jeden `/clear` und jeden Worktree.

Ein reines `export OPENSPEC_ACTIVE_WORKFLOW=...` reicht NICHT: Shell-State überlebt keinen Bash-Tool-Aufruf, und in Worktree-Sessions ignoriert `resolve_active_workflow()` die Env-Var ohnehin (Issue #58).

Das `status`-Kommando ist der eigentliche Wiedereinstiegs-Check: Es zeigt die Quelle (`[file]`) und bestätigt Phase/Verdict.

## Hängende Subagenten

Primärer Schutz gegen einen hängenden Subagenten: Die Sitzung wird automatisch erneut aufgerufen,
sobald der Hintergrund-Agent fertig ist. Liegt beim nächsten eigenen Zug noch kein Bericht vor,
`TaskList` prüfen — ist der Agent dort noch als aktiv gelistet, ihn mit `TaskStop` beenden und
mit präziserem Briefing neu starten. Kein endloses Warten.

Nur falls dieser Befehl innerhalb eines `/loop`-Laufs (Selbsttaktung, dynamischer Modus) läuft,
zusätzlich der Rückfall aus dem Befehlstext; er gilt für jeden noch aktiven
Kontext-/Validierungs-/Auto-Fix-/Docs-Updater-Agent.

## Kontext laden (nur bei Wiedereinstieg nach `/clear`)

Bevor du mit den Prerequisites fortfährst, lade den vollständigen Validierungs-Kontext — damit die nachfolgenden Agenten konkrete Werte statt Platzhalter erhalten.

Ursprünglicher Auftrag an den Explore-Agenten:

```
  Lies folgende Ressourcen und extrahiere die konkreten Werte:
  1. [spec_file aus dem Wiedereinstieg-Block oben] → Acceptance Criteria (AC-1 bis AC-N)
  2. docs/artifacts/<workflow-name>/adversary-dialog.md → Adversary-Verdict und Findings
  3. config.yaml (Feld qa_gate.test_command) → konkreter Test-Befehl

  Gib zurück:
  - spec_file_path: [konkreter Pfad, bereits aus Wiedereinstieg bekannt]
  - affected_files: [bereits aus Wiedereinstieg bekannt]
  - test_command: [konkreter Befehl]
  - Acceptance Criteria: [Liste aller AC-N]
  - adversary_verdict: [VERIFIED / BROKEN / AMBIGUOUS]
```

Ersetze alle `[...]`-Platzhalter in Step 1 und Step 3 mit den geladenen Werten — kein Agent darf mit Platzhaltern gestartet werden.

## Prerequisites

- Implementation complete (`phase6_implement`)
- All tests passing (GREEN artifacts registered)
- **Adversary Dialog verified** (`phase6b_adversary` passed, `adversary_verdict` set)

## Adversary Dialog Prerequisite

**Du MUSST pruefen, dass der Adversary Dialog valid ist, bevor du fortfaehrst.**

**Gate-Wirkung (#253):** Commit-Gate und Phase 8 (`phase phase8_complete`, `complete`, `finish`)
akzeptieren das Verdict nur mit diesem registrierten (bzw. am Standardpfad liegenden), gestempelten
Artefakt, dessen gehashte Dateien zum aktuellen Code passen. Ein gruener Testlauf aktualisiert nur
`last_test_run` — er setzt kein Verdict. Aendert der Auto-Fix aus Step 2b eine im Dialog zitierte
Datei (`Code reference:`), blockt Phase 8, bis ein neuer Dialog gefuehrt, gestempelt und registriert
ist (`/50-implement` Step 8).

**Gate-Wirkung (#259):** Zusaetzlich muss der Hash-Block jede seit der Basis geaenderte Code-Datei
binden — `adversary_dialog.py required-files` listet genau diese Aenderungsmenge. Eine nicht zitierte
Code-Datei (etwa aus einem Fix nach dem Dialog) blockt Phase 8 ebenso wie eine geaenderte zitierte.

**Schon beim Wechsel nach Phase 7:** `workflow.py phase phase7_validate` prueft Verdict, registriertes
und gestempeltes Artefakt und Abdeckung bereits beim Eintritt in diese Phase, nicht erst bei Phase 8
oder beim Commit. Ergibt die Validierung BROKEN, bleibt der Ruecksprung `phase phase6_implement` frei.

## Step 1: Testlauf und Umfang (ohne Teilagent)

Seit 4.47.0 (#795, Epic #734) startet der schlanke Step 1 keinen Teilagenten mehr; der Hauptkontext erledigt
drei Dinge selbst:

1. **Testlauf nur, wenn nötig.** `python3 .claude/hooks/workflow.py qa-stamp` sagt, ob der Lauf-Stempel
   (`qa_run_stamp`, meist vom Adversary geschrieben) grün ist und zum aktuellen Code-Stand und Testbefehl passt:
   `QA_STAMP=ok`, `QA_STAMP=stale` plus `REASON=<Grund>` oder `QA_STAMP=none` (kein aktiver Workflow, kein Stempel,
   kein `qa_gate.test_command`). Es ist dieselbe Prüfung wie am Commit-Gate, aber unabhängig vom Schalter
   `qa_gate.require_run`; der Befehl ist nur eine Auskunft (Exit immer 0, ändert keinen Zustand, öffnet kein Gate).
   Nur bei einem Wert ungleich `QA_STAMP=ok` läuft `python3 .claude/hooks/qa_gate.py --run`. Bei `ok` stammt die
   Testzahl im Bericht aus der Ausgabedatei des Stempels (`output_path`, in der Regel
   `docs/artifacts/<workflow>/test-run-output.txt`).
2. **Umfang per Regel.** `git diff --stat origin/main...HEAD` gegen die Dateien der Spec; Dateien außerhalb der Spec
   und Überschreitungen (mehr als 5 Dateien / 250 LoC App-Code) stehen namentlich im Validation Report. Das ist keine
   Sperre: den Umfang begrenzt schon der Scope-Guard im Edit-Gate.
3. **AC-Erfüllung** gilt als belegt durch die Voraussetzung `adversary_dialog.py validate`: der Adversary-Dialog hakt
   jedes AC der Spec ab und ist an den Dateistand gebunden.

Begründung (Messung 08.12.2026): Bis 4.46 las ein Haiku-Prüfer `SPEC UND SCOPE CHECK` Spec und Diff neu und urteilte
je AC (65–90k Tokens je Issue), und der Hauptkontext wiederholte `qa_gate.py --run`, obwohl der Adversary denselben
Lauf schon gestempelt hatte. Davor (bis 4.38) liefen vier Agenten (TEST CHECK, REGRESSION CHECK, SPEC COMPLIANCE,
SCOPE CHECK). Den alten Vierer-Umfang stellt `validate: {agents: full}` wieder her (Abschnitt „Step 1: Voller
Umfang“ weiter unten). Im Direkt-Weg gibt es keinen Adversary-Stempel; der Direkt-Schritt ruft `qa_gate.py --run`
weiter selbst.

**Im Vordergrund starten (`run_in_background: false`, #83), gilt für die Prüfagenten im vollen Umfang:** Das Ergebnis wird sofort gebraucht, der Orchestrator hat währenddessen nichts zu tun. Hintergrund-Starts kurzlebiger Prüfagenten ohne Worktree-Isolation kamen wiederholt ohne Bericht zurück — Nachfordern oder Doppelstart kostete jedes Mal eine volle Runde.

## Step 2: Ergebnis-Auswertung

Auto-Fix darf nur Nicht-Code aendern (Doku, Tests, Config — Code im Sinne des TDD-Gates,
`is_gated_code_path`, ist tabu). **Braucht ein Fund eine Code-Aenderung, ist das kein Auto-Fix,
sondern der BROKEN-Pfad (#259):** zurueck zu `phase6_implement`, gezielter Fix per Developer Agent
(`/50-implement`), danach eine Adversary-Runde aus demselben Kontingent wie jedes BROKEN-Verdict
(Adversary-Limit in `CLAUDE.md`). Phase 8 erzwingt das ohnehin: ein Code-Fix aendert eine zitierte
Datei (Hash) oder eine nicht zitierte (Abdeckung).

**Nachprüfung nach Phase 8 (Staging/live, #561):** Ein fachlicher Befund (eine AC ist ausgeliefert
nicht erfuellt, nicht die Infrastruktur) zaehlt genauso wie BROKEN: `deploy-status failed --note`,
zurueck zu `phase6_implement`, Fix per `/50-implement`, eine Adversary-Runde aus demselben
Kontingent, danach erneut `/60-validate` und `/70-deploy` (Ablauf in `/70-deploy` Step 4, Teil b). Kein
Korrektur-PR am Workflow vorbei.

Ursprünglicher Auftrag an den Auto-Fix-Agenten:

```
  Folgende Validierungsfehler wurden gefunden:
  [Fehler-Liste aus den 4 Haiku-Reports]

  Behebe die Fehler. Beachte:
  - Nur die gemeldeten Fehler fixen, keine anderen Aenderungen
  - Keine Code-Dateien aendern (nur Doku, Tests, Config) — Code-Fix = BROKEN-Pfad
  - Scoping Limits einhalten
  - Tests nach dem Fix erneut ausfuehren
```

## Step 3: Dokumentation aktualisieren (docs-updater/Sonnet)

Der **docs-updater** ist ein eigener Agent-Typ (Projekt-Agent in `.claude/agents/`, lokal auch als Plugin-Agent), Start **ohne `model`**, das Modell steht im Frontmatter (#577).

**Warum `spec_file_path` nur Lesekontext ist (#230, #439):** Das PO-Briefing ist per
Teil-Hash (`spec_frozen_sha256`) an den freigegebenen Teil der Spec gebunden. Ändert der
docs-updater ihn, bricht Step 4 (`phase phase8_complete`) mit „PO-Briefing ist veraltet"
ab. Deshalb gilt: Der freigegebene Teil ist eingefroren — `edit_gate.py` (Schritt 1d)
blockiert solche Schreibzugriffe technisch, auch mit „override". Bewegliche Teile
(Frontmatter, Approval, Implementation Details, Known Limitations, Test Plan, Changelog,
`- Test:`-Zeilen) bleiben änderbar. Eine gewollte Änderung am Freigegebenen geht nur über
`workflow.py phase phase3_spec`, neues Briefing und neue Freigabe.

## Step 4: Workflow State aktualisieren

Phase 8 heißt nur **„Code fertig“**: Der Wechsel vermerkt `ship_status: open`, und Plan,
Fußzeile und Seitenleiste zeigen ab jetzt den Schritt **Ausliefern** (Commit, Push, PR, CI,
Merge) als offen — nicht ✅. Erst `ship-status done` (oder `skipped`) macht den Workflow
fertig. `scripts/ship.py` meldet die Stände selbst (`running` beim Push, `done` nach dem
Merge, `failed` bei roter CI oder Konflikt); wer die Schritte einzeln ausführt, meldet sie
von Hand (`<N>` = Issue-Nummer). Nach `complete` findet der Befehl ohne Nummer und ohne aktiven
Workflow nur einen eigenen offenen Ablauf (#1133): passend zum Git-Zweig (Name oder vermerkte
Issue-Nummer), sonst mit dem Besitzer-Vermerk der Sitzung; andernfalls Exit 1, dann Nummer oder
Name angeben.

`skipped` nur, wenn es wirklich nichts auszuliefern gibt (kein Remote, direkt auf dem
Default-Branch committet bei `AUTO_SHIP=off`). Ein Turn, der mit `open` oder `running`
endet, zeigt dem PO ⏳ (Auto-Modus) bzw. ❗ „Sichern freigeben“ — nie ein falsches ✅.

**Analyse- und Betriebsaufträge ohne PR (#947):** Endet ein Auftrag ohne PR (Analyse,
Abgleich, reine Betriebsarbeit), ist der Ausgang `skipped`. Den setzt der Abgleich in
`workflow.py endstate` selbst (Notiz „Abgleich: Issue geschlossen, kein PR“), wenn das
Issue geschlossen ist, es zur Nummer keinen PR gibt (`gh pr list --state all`) und kein
Commit mit `#<N>` auf einem Zweig außerhalb von `origin/main` liegt. Ungesicherte Arbeit
verhindert `skipped`: eine geänderte Datei im Projektordner, Commits des ausgecheckten Zweigs
außerhalb von `origin/main` oder ein lokaler Zweig mit der Issue-Nummer im Namen und Commits
außerhalb von `origin/main` lassen den Stand `open`. Antwortet eine Prüfung nicht eindeutig
(kein Netz, git-Fehler), bleibt der Stand unverändert. Gemergter PR: wie bisher `done` (#927).
Altfälle mit `ship_status` `open`, `running` oder `failed` räumt `workflow.py ship-sweep`
beim Sitzungsstart auf (gleicher Abgleich, #984). `running` erst, wenn `ship_at` älter als
eine Stunde ist oder fehlt. Je Lauf höchstens 20, die neuesten `ship_at` zuerst.

**Eigener PR entscheidet (#984):** Beginnt `ship_note` mit `PR <N>` (so schreibt
`scripts/ship.py`), fragt der Abgleich zuerst diesen PR ab (`gh pr view <N> --json state`).
Offen oder nicht eindeutig: unverändert, auch bei geschlossenem Issue und älterem gemergtem PR.
Gemergt bei `failed`: `done`, auch wenn das Issue wieder offen ist (die Nacharbeit bekommt einen
eigenen Workflow). Sonst gelten die Regeln oben. `failed` ohne PR-Nummer bei wieder offenem
Issue bleibt stehen.

## Validation Report

Ursprüngliche Gliederung der Abschnitte Spec Compliance, Regression Check und Scope Check:

```markdown
### Spec Compliance
- Acceptance Criteria: [N]/[N] erfuellt
- [Details zu nicht-erfuellten Kriterien]

### Regression Check
- Status: [Keine Regressionen / N Regressionen]

### Scope Check
- Files changed: [N] (Limit: 5)
- LoC changed: +[N]/-[N] (Limit: 250)
- Out-of-scope changes: [Keine / Liste]
```

## Autonomen Weiterlauf prüfen

Existiert im Projekt ein `/70-deploy` (eigene `.claude/commands/70-deploy.md` oder Skill) UND
steht in der Projekt-Config `deploy.autonomous: true` (Ausgabe von
`python3 .claude/hooks/workflow.py deploy-config`) — oder dokumentiert das Projekt selbst, in
dessen `CLAUDE.md` oder direkt in `70-deploy.md`, explizit, dass Deploy **ohne Freigabe-Halt
autonom** läuft (Formulierungen wie "läuft
autonom", "kein Freigabe-Halt", "ohne manuelle Ausführung")? Dann ist das bindende
Projekt-Policy — nicht erneut zur Diskussion stellen und nicht darauf warten, dass der
User `/70-deploy` selbst eintippt. Das gilt auch dann, wenn "eigentlich" an dieser Stelle
generell auf eine Bestätigung gewartet wird: eine explizite Projekt-Policy sticht die
Default-Ceremony dieses Commands. Committe wie unten beschrieben und rufe danach
`/70-deploy` **im selben Turn selbst auf** — melde dem User das Ergebnis der ganzen Kette,
nicht einen Zwischenstand, der auf seine Eingabe wartet.

Fehlt eine solche explizite Projekt-Policy: Standardverhalten unten (fragen, nicht
autonom weiterlaufen) — Autonomie ist ein Opt-in des Projekts, kein Default des Frameworks.

## Beobachtbare Oberfläche prüfen

Diese Prüfung ersetzt die Autonomie-Prüfung oben nicht, sie tritt daneben. Führe sie aus —
**keine eigene Einschätzung von dir ersetzt den Aufruf**, auch dann nicht, wenn du sicher zu
wissen glaubst, dass nur Hooks oder Tests geändert wurden.

Die Auskunft endet immer mit Rückgabecode 0 und nennt in fünf Zeilen Urteil (`OBSERVABLE_SURFACE=`),
Begründung, Anzahl geprüfter Dateien, Messwurzel und Config-Quelle.

Fehlt in dieser Ausgabe die Zeile `OBSERVABLE_SURFACE=no` — aus welchem Grund auch immer, also
auch bei `OBSERVABLE_SURFACE=yes`, bei einem Absturz, bei abweichendem Format oder wenn der
Aufruf ganz ausgeblieben ist —, dann gilt das als „Oberfläche vorhanden" und die Schlussfrage
„Soll ich den Stand sichern?" wird gestellt. Nur die ausdrücklich gelesene Zeile
`OBSERVABLE_SURFACE=no` lässt sie entfallen.

Daraus ergeben sich vier Kombinationen — die Autonomie-Regel sticht, die neue Prüfung wirkt in
genau einer Zeile.

## Zusammenfassung an den User

**Ausnahme bei dokumentierter Autonomie (siehe Prüfung oben):** Ersetze die letzte Zeile
durch die kurze Ankündigung, dass jetzt committet und automatisch weiterdeployt wird —
keine Frage, keine Wartezeile wie "Warte auf /70-deploy". Führe die Kette im selben Turn
aus und melde danach das Endergebnis.

**Ausnahme ohne beobachtbare Oberfläche (siehe Prüfung oben):** Liegt die Zeile
`OBSERVABLE_SURFACE=no` vor und ist keine Autonomie dokumentiert, ersetze die letzte Zeile
durch die kurze Ankündigung, dass du den Code jetzt festschreibst. Es gibt in diesem Fall
nichts, was der User beurteilen könnte — eine Rückfrage wäre inhaltsleer.

**Ausnahme im Auto-Modus (`AUTONOMY=auto`, siehe Prüfung oben):** Committe und pushe den
Feature-Branch im selben Turn und ersetze die letzte Zeile durch das Ergebnis plus den Block —
keine Commit-Frage.

## Abschluss: Endzustand melden

Nach `complete` ist der Workflow archiviert; die Endzustand-Zeile kommt trotzdem aus derselben
Quelle wie Plan und Seitenleiste.

`ENDSTATE=done|waiting|you` nennt die Art, `FOOTER=` die fertige Zeile, `SHIP_STATUS=` den
Stand der Auslieferung. Gib den Wert hinter `FOOTER=` **wörtlich** als Endzustand-Zeile aus —
genau eine der drei Formen `✅ Erledigt: …`, `⏳ Läuft noch: …` oder `❗ Du: … — …`. Erfinde
keine Aufgabe für den PO (keine „Abnahme“, kein „Deploy“, wenn `endstate` es nicht nennt) und
keine zweite Abschlusszeile. Steht `SHIP_STATUS=open` oder `running`, obwohl Push, PR und
Merge erledigt sind, fehlt dein `ship-status done` (Step 4) — erst melden, dann `endstate`
erneut. Wartest du danach noch auf CI, einen Agenten oder einen Server: `ship-status running
--note "<worauf>"` bzw. `workflow.py waiting "<worauf>" <N>`, dann `endstate` erneut aufrufen.

Im herdr-Workspace mit `#E` im Namen (#610) kommt der Vorschlag nur aus den offenen Kindern
von Epic E (in Plan-Reihenfolge, ohne Issues anderer Sitzungen); ist keines frei, nennt die
✅-Zeile keine Nummer und es folgen `SUGGEST_SOURCE=epic-leer`, `SUGGEST_EPIC=E` und
`SUGGEST_REASON=`: dann prüfst du das Abschlusskriterium des Epics, schlägst aber nie ein
Issue außerhalb vor.

Der Kurztitel im Vorschlag ist gehärtet (#593): Marker-Emojis und Slash-Befehle fallen weg,
Git-Wörter werden durch Alltagswörter ersetzt, ein leerer Titel wird „Aufgabe #N“, höchstens 60
Zeichen. Ein offener PR zählt ein Issue nur noch über Schließwörter (closes/fixes/resolves), Titel
„(#N)“ oder Branch-Nummer, nicht mehr über bloße Querverweise.

Die Kette greift weiterhin nur bei „aus deinem Auftrag“ (bei einem
autarken Auftrag hängt `endstate` Epic-/Meilenstein-Nachfolger selbst an und meldet dann ⏳).

## Wiedereinstieg und Hängende Subagenten (Wortlaut vor #678)

## Wiedereinstieg via Issue-Nummer (nach `/clear`)

**Wurde dieser Befehl als `/60-validate #<N>` aufgerufen** (typisch nach einem `/clear`)? Dann löse zuerst den Workflow von der Platte auf:

```bash
python3 .claude/hooks/workflow.py find 42   # die übergebene Nummer
```

**PFLICHT direkt danach** — Workflow wirklich aktivieren (ein reines `export` reicht NICHT):

```bash
python3 .claude/hooks/workflow.py switch <NAME-aus-obigem-Output>
python3 .claude/hooks/workflow.py status
```

Fasse dem User in 2 Sätzen den Stand zusammen (Phase, Verdict) und fahre dann mit den Prerequisites fort.

### Hängende Subagenten

Die Sitzung wird automatisch erneut aufgerufen, sobald der Hintergrund-Agent fertig ist. Fehlt beim
nächsten eigenen Zug der Bericht: `TaskList` prüfen, noch aktiv → `TaskStop`, mit präziserem Briefing
neu starten. Nur innerhalb eines `/loop`-Laufs zusätzlich:

```
ScheduleWakeup(1200, "Validierung Rückfall [60-validate], nur im /loop-Kontext: TaskList → noch aktiver Agent? JA → TaskStop, dann User: 'Agent hängt — bitte /60-validate neu starten.' NEIN → fertig.")
```

## Kontext laden (Wortlaut vor #678)

Dispatche einen **Explore/Haiku Subagenten**:

```
Agent(subagent_type="Explore", model="haiku", description="Validierungs-Kontext laden", run_in_background=true, prompt="
  Lies [spec_file] (AC-1 bis AC-N), docs/artifacts/<workflow-name>/adversary-dialog.md
  (Verdict, Findings) und config.yaml (qa_gate.test_command).
  Gib zurück: spec_file_path, affected_files, test_command, Liste aller AC-N,
  adversary_verdict (VERIFIED / BROKEN / AMBIGUOUS).")
```

Kein Agent darf mit `[...]`-Platzhaltern gestartet werden.

## Prerequisites und Adversary Dialog Prerequisite (Wortlaut vor #678)

Implementation complete, GREEN artifacts registered, **Adversary Dialog verified** (`adversary_verdict` set) — `python3 .claude/hooks/workflow.py status`.

### Adversary Dialog Prerequisite

**Pflicht vor allem Weiteren:**

```bash
python3 .claude/hooks/adversary_dialog.py validate docs/artifacts/<workflow-name>/adversary-dialog.md
```

Wenn die Validierung fehlschlaegt: Zurueck zu `/50-implement` Step 8 (Adversary Dialog wiederholen).
Akzeptierte Verdicts: **VERIFIED** oder **AMBIGUOUS** (mit User-OK).

## Step 1: Voller Umfang (`VALIDATE_AGENTS=full`)

Gilt nur mit der Einstellung `validate: {agents: full}` in der Projekt-Config (`workflow.py process-mode`
meldet dann `VALIDATE_AGENTS=full`; Verhalten vor 4.39.0, #742). Die Einstellung wirkt nur in der wirksamen
Plugin-Config des Projekts (`openspec.yaml` bzw. eine als Plugin-Config erkannte `config.yaml`); eine nicht
lesbare Config oder ein anderer Wert ergibt stillschweigend den neuen Standard (`slim`), Kontrolle per
`workflow.py process-mode`. Dispatche **4 parallele Haiku-Agenten**
im Vordergrund — alle vier in EINER Nachricht, dann laufen sie parallel:

```
Agent(subagent_type="general-purpose", model="haiku", description="TEST CHECK", run_in_background=false, prompt="
  Fuehre ALLE Tests aus: python3 .claude/hooks/qa_gate.py --run (ohne test_command: [test_command])
  Report: Anzahl passed/failed, Laufzeit, Fehlerdetails.")

Agent(subagent_type="general-purpose", model="haiku", description="SPEC COMPLIANCE", run_in_background=false, prompt="
  Lies die Spec: [spec_file_path]
  Pruefe jeden Acceptance Criterion gegen die Implementation.
  Report: Welche Kriterien sind erfuellt, welche nicht?")

Agent(subagent_type="general-purpose", model="haiku", description="REGRESSION CHECK", run_in_background=false, prompt="
  Fuehre die vollstaendige Test-Suite aus (nicht nur Feature-Tests).
  Report: Gibt es Regressionen? Welche Tests die vorher gruen waren
  sind jetzt rot?")

Agent(subagent_type="general-purpose", model="haiku", description="SCOPE CHECK", run_in_background=false, prompt="
  Vergleiche die geaenderten Dateien mit der Spec.
  Wurden Dateien ausserhalb des Specs geaendert?
  Wurden mehr als 5 Dateien / 250 LoC geaendert?")
```

## Step 2: Ergebnis-Auswertung (Wortlaut vor #678)

**Step 2a: Alle Checks bestanden** -> Weiter zu Step 3

**Step 2b: Fehler gefunden -> Auto-Fix nur fuer Nicht-Code (general-purpose/Sonnet)**

Auto-Fix darf nur Nicht-Code aendern (Doku, Tests, Config). **Braucht ein Fund eine Code-Aenderung,
ist das der BROKEN-Pfad:** zurueck zu `phase6_implement`, gezielter Fix per `/50-implement`, danach
eine Adversary-Runde aus demselben Kontingent wie jedes BROKEN-Verdict.

**Nachprüfung nach Phase 8 (Staging/live):** Ein fachlicher Befund zaehlt wie BROKEN:
`deploy-status failed --note`, zurueck zu `phase6_implement`, Fix per `/50-implement`, eine
Adversary-Runde aus demselben Kontingent, danach erneut `/60-validate` und `/70-deploy`.

Bei Nicht-Code-Fehlern dispatche einen **general-purpose/Sonnet Subagenten**:

```
Agent(subagent_type="general-purpose", model="sonnet", description="Auto-Fix Nicht-Code", run_in_background=true, prompt="
  Behebe nur diese Validierungsfehler: [Fehler-Liste aus den 4 Haiku-Reports]
  Keine Code-Dateien aendern (nur Doku, Tests, Config) — Code-Fix = BROKEN-Pfad.
  Scoping Limits einhalten, Tests danach erneut ausfuehren.")
```

Nach dem Fix: Dispatche die relevanten Haiku-Checks erneut zur Verifikation.

## Step 3: docs-updater-Auftrag (Wortlaut vor #678)

  spec_file_path: [Pfad zur Spec — NUR LESEN, kein Bearbeitungsziel]
  Aktualisiere alle betroffene Dokumentation.

  Die Spec-Datei selbst NICHT bearbeiten — der freigegebene Teil ist nach der
  Freigabe eingefroren (#230, #439).")

## Validation Report (Vorlage)

```markdown
## Validation Report: [Workflow Name]

### Test Results
- Unit Tests: [N] passed, [N] failed, [N] übersprungen
- Integration Tests: [N] passed, [N] failed, [N] übersprungen
- Full Suite: [N] total, [N] passed, [N] übersprungen
- Ein Lauf mit 0 bestanden und ≥ 1 übersprungen ist nicht grün.

### Spec Compliance / Regression / Scope
- Acceptance Criteria: [N]/[N] erfuellt [Details zu nicht erfuellten]
- Regressionen: [Keine / N]
- Files/LoC: [N] (Limit 5) / +[N]/-[N] (Limit 250), out-of-scope: [Keine / Liste]

### Result: PASS / FAIL
```

## Autonomen Weiterlauf prüfen (Wortlaut vor #678)

Existiert im Projekt ein `/70-deploy` UND steht `deploy.autonomous: true` in der Projekt-Config
(`python3 .claude/hooks/workflow.py deploy-config`) — oder dokumentiert das Projekt (`CLAUDE.md`,
`70-deploy.md`) explizit, dass Deploy **ohne Freigabe-Halt autonom** läuft? Dann ist das bindende
Projekt-Policy: committe wie unten beschrieben und rufe `/70-deploy` **im selben Turn selbst auf**;
melde das Ergebnis der ganzen Kette. Sonst Standardverhalten unten (fragen, nicht autonom weiterlaufen).

## Beobachtbare Oberfläche prüfen (Wortlaut vor #678)

Fehlt die Zeile `OBSERVABLE_SURFACE=no` (auch bei `yes`, Absturz, abweichendem Format oder
ausgebliebenem Aufruf), wird die Schlussfrage „Soll ich den Stand sichern?" gestellt. Nur die
ausdrücklich gelesene Zeile `OBSERVABLE_SURFACE=no` lässt sie entfallen. Die Autonomie-Regel sticht:

## On Failure (Wortlaut vor #678)

If validation fails after auto-fix attempt:
1. Do NOT update state to complete
2. Report the remaining issues to the user
3. User decides: fix manually or re-implement

## Auto-Modus Punkt 3: ship.py (Wortlaut vor #678)

   **Ein Aufruf statt vieler (Kontext-Haushalt):** `python3 .claude/scripts/ship.py` erledigt Punkt 3
   und Punkt 5 in einem Schritt: Branch prüfen (nie Default-Branch, nie detached `HEAD`; mit
   `--branch <workflow-name>` legt es den Feature-Branch aus Punkt 2 an, bei Namenskonflikt mit
   Suffix `-2`, `-3` …), `git push -u origin <feature-branch>`, PR anlegen oder den offenen PR
   wiederverwenden, CI abwarten und bei `AUTO_SHIP=on` mit `--merge squash` (bzw. der im Repo
   üblichen Methode) mergen. Zurück kommen nur wenige Zeilen `BRANCH=… PR=… CI=green|red|none
   MERGED=yes|no|skipped`; bei `CI=red` nennt `FAILED_CHECKS=` die roten Checks — dann gilt Punkt 5
   (Ursache beheben oder in Alltagssprache melden). Die Regeln dieses Abschnitts (nie `--force`,
   nie Schutzregeln umgehen, rote CI nie überbrücken) gelten im Skript genauso; bei `AUTO_SHIP=off`
   ohne `--merge` aufrufen.

## Zusammenfassung: Ausnahmen (Wortlaut vor #678)

**Ausnahmen (siehe Prüfungen oben):** Bei dokumentierter Autonomie oder ohne beobachtbare
Oberfläche ersetzt die Ankündigung aus der Tabelle die letzte Zeile, ohne Frage. Im Auto-Modus
(`AUTONOMY=auto`): ersetze die letzte Zeile durch das Ergebnis plus den Block — keine Commit-Frage.

## Vorschlag (#589) (Wortlaut vor #678)

Vorschlag (#589): Ohne nächstes Issue aus dem Auftrag nennt die ✅-Zeile hinter `FOOTER=` oft
schon die nächste Aufgabe („… Als Nächstes startet die Sitzung #M selbst (<Grund>).“); dann folgen
`SUGGEST_ISSUE=M`, `SUGGEST_SOURCE=epic|milestone|spur|related|priority` und `SUGGEST_REASON=`.
Bei `SUGGEST_SOURCE=epic-leer` prüfst du das Abschlusskriterium des Epics, schlägst aber nie ein
Issue außerhalb vor.
Das ist nur Auskunft für dich: gib die Zeile wörtlich aus und starte wegen eines bloßen
Vorschlags nichts selbst — die Kette greift weiterhin nur bei „aus deinem Auftrag“.

## Auto-Modus prüfen: Einleitung (Wortlaut vor #678)

Nur die ausdrücklich gelesene Zeile `AUTONOMY=auto` schaltet um; jede andere Ausgabe (auch ein
Fehler) gilt als `manual` — dann gilt die Tabelle oben unverändert.

## Auto-Modus Punkt 1: auto-ship (Wortlaut vor #678)

   Nur die ausdrücklich gelesene Zeile `AUTO_SHIP=on` schaltet um; jede andere Ausgabe (auch ein
   Fehler) gilt als `AUTO_SHIP=off`. Default im Auto-Modus ist an; abschalten per
   `autonomy.ship: false` in der Projekt-`config.yaml` (`settings.local.json` zählt nicht).

## Auto-Modus Punkt 6: approvals (Wortlaut vor #678)

   Erste Zeile `APPROVALS=<n>`, danach je Eintrag `- <gate> | <by> | <at> | <reason>`. Übernimm
   jede Zeile als Gate, Zeit und Grund in die Abschlussmeldung; bei `APPROVALS=0` schreibe
   „keine automatischen Freigaben".

## Endzustand melden (Wortlaut vor #678)

Gib den Wert hinter `FOOTER=` **wörtlich** als Endzustand-Zeile aus — genau eine der drei Formen
`✅ Erledigt: …`, `⏳ Läuft noch: …` oder `❗ Du: … — …`; keine erfundene PO-Aufgabe, keine zweite
Abschlusszeile. `SHIP_STATUS=open`/`running` trotz Auslieferung: erst `ship-status done` (Step 4).
Wartest du noch auf CI, Agent oder Server: `ship-status running --note "<worauf>"` bzw.
`workflow.py waiting "<worauf>" <N>`, dann `endstate` erneut aufrufen.

## Auto-Modus Punkt 4 (Wortlaut vor #678)

4. **Deploy bleibt beim PO.** Der Auto-Modus löst nie ein Deploy aus —
   `deploy.autonomous` (siehe „Autonomen Weiterlauf prüfen" oben) ist eine eigene, getrennte
   Entscheidung des Projekts und wird von `AUTONOMY=auto` weder gesetzt noch ersetzt. Kein
   `/70-deploy` aus dem Auto-Modus heraus.

## Auto-Modus Punkt 5: Versions-Bump (Wortlaut vor #678)

   **Versions-Bump bei Einzel-Auslieferung (#640):** Regelt das Projekt die Einzel-Auslieferung
   (im Framework-Repo `docs/arbeitsweise.md`), gilt beim Ausliefern dessen Regel: Wird ein Issue
   allein und sofort veröffentlicht, steckt der Versions-Bump schon im Fix- oder Feature-PR (ein
   einziger Testlauf bis zur veröffentlichten Version); ein getrennter Release-PR folgt nur beim
   Bündeln mehrerer Issues.

## Step 4: ship-status von Hand (Wortlaut vor #678)

Workflow fertig. `scripts/ship.py` meldet die Stände selbst; von Hand:

```bash
python3 .claude/hooks/workflow.py ship-status running <N> --note "PR <nr>: CI läuft"
python3 .claude/hooks/workflow.py ship-status done <N> --note "PR <nr> gemergt"
python3 .claude/hooks/workflow.py ship-status failed <N> --note "<Grund in Alltagssprache>"
python3 .claude/hooks/workflow.py ship-status skipped <N> --note "<warum nichts auszuliefern ist>"
```

`skipped` nur, wenn es wirklich nichts auszuliefern gibt.

## Kette bei offenem Auftrag: Übergabe (Wortlaut vor #678)

übergib #M an eine
frische Sitzung (Befehl `workflow.py handoff`, #667), kein Halt für `/clear`. Erst `python3 .claude/hooks/workflow.py handoff`,
dann je nach `HANDOFF=`:

## Auto-Modus Punkt 3: Beispiel Default-Branch (Wortlaut vor #678)

Default-Branch des Remotes ermitteln: zuerst `git symbolic-ref --short refs/remotes/origin/HEAD`
   (z. B. `origin/main` → `main`); schlägt das fehl, `git ls-remote --symref origin HEAD` und die
   Zeile `ref: refs/heads/<name>` auswerten.

## Next Step, Auslieferung und Endzustand (Wortlaut vor #740)

Ausgelagert mit #740 (Default-Branch, `AUTO_SHIP=off`, Bump-Regel, Endzustand-Details); der Befehl nennt nur noch die Kurzform.

### Next Step

### Autonomen Weiterlauf prüfen (PFLICHT, vor der Ausgabe)

Gibt es `/70-deploy` UND `deploy.autonomous: true` (`python3 .claude/hooks/workflow.py deploy-config`) oder
dokumentiert das Projekt Deploy **ohne Freigabe-Halt autonom**? Dann bindend: committen, Skill `70-deploy` mit `#<N>`
**im selben Turn selbst aufrufen**, Kette melden; bei Hook-Sperre: ❗ Du: `/70-deploy #<N>`. Sonst fragen.

### Beobachtbare Oberfläche prüfen (PFLICHT, vor der Ausgabe)

**Keine eigene Einschätzung ersetzt den Aufruf:**

```bash
python3 .claude/hooks/workflow.py observable-surface
```

Fehlt die Zeile `OBSERVABLE_SURFACE=no` (auch bei `yes`, Absturz, abweichendem Format, ohne Aufruf), wird
„Soll ich den Stand sichern?" gefragt; nur die gelesene Zeile `OBSERVABLE_SURFACE=no` erspart das. Autonomie sticht:

| Oberfläche | Autonomie dokumentiert | Schlusszeile |
|---|---|---|
| `yes` | nein | Frage „Soll ich den Stand sichern?" |
| `yes` | ja | Ankündigung: schreibe fest und deploye, Kette im selben Turn |
| `no` | nein | Ankündigung: schreibe jetzt fest, keine Rückfrage |
| `no` | ja | Ankündigung: schreibe fest und deploye, Kette im selben Turn |

### Auto-Modus prüfen (PFLICHT, vor der Ausgabe, #472)

```bash
python3 .claude/hooks/workflow.py autonomy
```

Nur die gelesene Zeile `AUTONOMY=auto` schaltet um; alles andere (auch Fehler) gilt als `manual` (Tabelle oben).

Bei `AUTONOMY=auto` (nach Step 4, also mit `phase8_complete`):

1. **`auto-ship` prüfen (#525)** — vor dem Commit, denn davon hängt Punkt 2 ab:

   ```bash
   python3 .claude/hooks/workflow.py auto-ship
   ```

   Nur die gelesene Zeile `AUTO_SHIP=on` schaltet um; alles andere gilt als `AUTO_SHIP=off`. Default an;
   aus per `autonomy.ship: false` in der Projekt-`config.yaml` (`settings.local.json` zählt nicht).
2. **Committen ohne Rückfrage** — unabhängig von `OBSERVABLE_SURFACE`; die Frage „Soll ich den
   Stand sichern?" entfällt. Die Commit-Gates (`bash_gate.py`) gelten wie immer.
   Bei `AUTO_SHIP=on`: Steht der Checkout auf `main`, `master`, dem Default-Branch des Remotes
   (ermittelt wie in Punkt 3) oder einem detached `HEAD`, legst du VOR dem Commit einen
   Feature-Branch mit dem Workflow-Namen an (`git switch -c <workflow-name>`). Existiert der Name
   schon lokal oder auf dem Remote, wird `-2`, `-3` und so weiter angehängt. Der lokale Default-Branch
   wird nie zurückgesetzt (kein `reset`, kein `--force`). Bei `AUTO_SHIP=off` gilt der Text oben
   unverändert.
3. **Den Feature-Branch pushen** — Branch prüfen mit `git rev-parse --abbrev-ref HEAD` und den
   Default-Branch des Remotes ermitteln: zuerst `git symbolic-ref --short refs/remotes/origin/HEAD`;
   schlägt das fehl, `git ls-remote --symref origin HEAD` und die
   Zeile `ref: refs/heads/<name>` auswerten. Gepusht wird nur, wenn der aktuelle Branch weder
   `main` noch `master` noch der Default-Branch des Remotes ist: dann
   `git push -u origin <feature-branch>`. Schlagen beide Wege fehl, gilt: bei `AUTO_SHIP=off` wird
   wie bisher nicht gepusht und das in der Abschlussmeldung gemeldet; bei `AUTO_SHIP=on` wird
   ebenfalls nicht gepusht und das Problem in Alltagssprache gemeldet (etwa „Der Server war nicht
   erreichbar, ausgeliefert wird später“), nie als Git-Auftrag an den PO.
   Nie `main`, `master` oder den Default-Branch pushen (auch kein detached `HEAD`), nie
   `--force`. Nur bei `AUTO_SHIP=off` gilt: steht der Checkout darauf, wird nur committet und der
   PO in der Abschlussmeldung darauf hingewiesen. Schlägt der Push fehl, melden statt umgehen.
   **Ein Aufruf statt vieler (Kontext-Haushalt):** `python3 .claude/scripts/ship.py [--branch <workflow-name>]
   [--merge squash]` erledigt Punkt 3 und 5 (Branch, Push, PR, CI, bei `AUTO_SHIP=on` Merge) mit denselben Regeln;
   Ausgabe `BRANCH=… PR=… CI=green|red|none MERGED=yes|no|skipped`, bei `CI=red` `FAILED_CHECKS=` (dann Punkt 5).
   Bei `AUTO_SHIP=off` ohne `--merge`.
4. **Deploy bleibt beim PO.** Der Auto-Modus löst nie ein Deploy aus; `deploy.autonomous` (oben) ist eine
   getrennte Projekt-Entscheidung, von `AUTONOMY=auto` weder gesetzt noch ersetzt. Kein `/70-deploy` aus dem Auto-Modus.
5. **Ausliefern (Merge und PR, #525)** —
   **Bei `AUTO_SHIP=on` liefert Claude selbst aus:** Nach Punkt 2 und 3 im selben Turn den PR vom
   Feature-Branch auf den Default-Branch anlegen (PR-Vorlage des Repos beachten), die CI abwarten
   (PR-Aktivität abonnieren statt Polling, wo verfügbar) und bei grüner CI und konfliktfreiem PR
   mergen, mit der im Repo üblichen Methode (an der Historie des Default-Branchs ablesbar, im
   Zweifel Squash); danach den Feature-Branch auf den neuen Stand bringen. Merge-Konflikt:
   Default-Branch in den Feature-Branch mergen, Konflikt lösen, Tests erneut laufen lassen, wieder
   warten. Bei roter CI die Ursache suchen und beheben (ein Code-Fix zählt wie BROKEN: zurück zu
   `phase6_implement`) oder, wenn nicht aus diesem Änderungssatz behebbar, das Problem in
   Alltagssprache melden. Hat das Repo keine CI-Checks, wird auf Basis der grünen lokalen
   Testsuite aus Phase 7 gemergt. Schutzregeln (Pflicht-Reviews, Branch-Protection) werden nie
   umgangen, nie `--force`, rote CI nie überbrücken; verhindert eine Schutzregel den Merge, lautet
   die Meldung „wartet auf Prüfung durch einen Techniker“. Auch ohne Zugang zu Remote oder GitHub:
   in Alltagssprache melden, nie ein Git-Auftrag an den PO. Die Abschlussmeldung nennt dem PO
   keinen Git-Schritt, auch nicht für den neu angelegten Branch.
   **Bei `AUTO_SHIP=off`** gilt unverändert:
   **Merge und PR — Git-Policy des Projekts sticht:** Steht in der `CLAUDE.md` des Projekts
   (oder in der Memory), dass Claude Git und Auslieferung selbst erledigt (Formulierungen wie
   „Git entscheidet Claude selbst“, „bis `main` ausliefern“, „PO will mit Git nichts zu tun haben“),
   dann ist das bindend: Du legst den PR an, wartest die CI ab und lieferst nach den dort
   beschriebenen Regeln (z. B. Vorspulen) selbst auf den Default-Branch aus, im selben Turn, und
   meldest nur das Ergebnis. Das Verbot aus Punkt 3 (nie `main` pushen) gilt dann nur so weit,
   wie die Projektregel den Weg nicht ausdrücklich vorgibt; nie `--force`, nie Schutzregeln
   umgehen, rote CI nie überbrücken. Auch ohne ausdrückliche Policy liegen PR und Merge beim Tech Lead
   (Claude), nie beim PO (PO-Vorgabe 2026-11-08): PR anlegen, CI abwarten, bei grün mergen und
   dem PO nur das Ergebnis melden.
   **Versions-Bump bei Einzel-Auslieferung (#640):** gilt die Projektregel (Framework-Repo: `docs/arbeitsweise.md`):
   ein Issue allein und sofort veröffentlicht → Bump im Fix-/Feature-PR; Release-PR nur beim Bündeln mehrerer Issues.
6. **Automatische Freigaben auflisten** — für die Abschlussmeldung:

   ```bash
   python3 .claude/hooks/workflow.py approvals --auto
   ```

   Ausgabe `APPROVALS=<n>`, dann je Eintrag `- <gate> | <by> | <at> | <reason>` → als Gate, Zeit und Grund
   in die Abschlussmeldung; bei `APPROVALS=0` „keine automatischen Freigaben".

Immer menschlich bleiben — auch bei `AUTONOMY=auto`: AMBIGUOUS-Verdict, drittes BROKEN bzw. Circuit Breaker, Override, Deploy, Stop-Lock.

### Zusammenfassung an den User

---
✅ **Alles fertig und geprüft.**

**Was wurde umgesetzt:** [Feature/Bugfix in 1–2 Sätzen aus Nutzerperspektive]

**Ergebnis:**
- Alle Qualitätsprüfungen bestanden
- Alle Anforderungen aus dem Plan erfüllt
- Keine bestehenden Funktionen beeinträchtigt

**Bereit für:** Sichern[, dann Deploy — falls im Projekt vorgesehen]

Soll ich den Stand sichern?

---

**Ausnahmen:** Autonomie dokumentiert oder keine beobachtbare Oberfläche → Ankündigung aus der Tabelle statt
der Frage. `AUTONOMY=auto`: letzte Zeile durch Ergebnis plus Block ersetzen, keine Commit-Frage.

Bei `AUTO_SHIP=on` (Claude hat ausgeliefert, siehe Punkt 5):

```
**Ergebnis:** <PR-Link> · gemergt ja/nein · <Merge-Commit>   (sonst in Alltagssprache, warum nicht)
**Automatisch freigegeben:**
- <Gate> · <Zeit> · <Grund>     (je Zeile aus `workflow.py approvals --auto`)
```

Die ❗Du-Zeile nennt nie einen Git-Schritt (PR, Merge, Push, Branch, Commit); die Endzustand-Zeile kommt nur
aus `workflow.py endstate`.

Bei `AUTO_SHIP=off` (Ergebnis: Commit-Hash, gepushter Branch):

```
**Automatisch freigegeben:**
- <Gate> · <Zeit> · <Grund>     (je Zeile aus `workflow.py approvals --auto`)
```

Auch hier nennt die Endzustand-Zeile nie einen Git-Schritt, siehe Punkt 5.

### Abschluss: Endzustand melden (Pflicht, #550)

Auch nach `complete`:

```bash
python3 .claude/hooks/workflow.py endstate <N>
```

Den Wert hinter `FOOTER=` **wörtlich** als Endzustand-Zeile ausgeben — genau eine Form: `✅ Erledigt: …`,
`⏳ Läuft noch: …` oder `❗ Du: … — …`; nichts erfinden, keine zweite Abschlusszeile. `SHIP_STATUS=open`/`running`
trotz Auslieferung: erst `ship-status done` (Step 4). Warten auf CI, Agent, Server: `ship-status running --note
"<worauf>"` bzw. `workflow.py waiting "<worauf>" <N>`, dann `endstate` erneut.

Kette bei offenem Auftrag (#551, #555): Sie greift nur, wenn der Wert hinter `FOOTER=`
„aus deinem Auftrag“ enthält; `M` ist die Nummer darin (dieselbe wie `NEXT=M` aus
`python3 .claude/hooks/workflow.py queue`). Bei `ENDSTATE=waiting` (`⏳ Läuft noch: Claude
startet #M aus deinem Auftrag. …`, autarker Auftrag) gib die Zeile aus und übergib #M an eine
frische Sitzung (`workflow.py handoff`, #667), kein Halt für `/clear`: `python3 .claude/hooks/workflow.py handoff`, dann je nach `HANDOFF=`:
Bei `HANDOFF_DONE=` ist #M schon übergeben (#668): ⏳-Zeile ausgeben und
Turn beenden, keine weitere Sitzung starten (weder `create_session` noch `--start` noch
Selbstaufruf).
- `cloud`: Werkzeug `create_session` (claude-code-remote) mit `prompt` = Text zwischen
  `PROMPT_BEGIN` und `PROMPT_END`, `source_url` = `REPO_URL` (nur wenn ≠ `none`), Titel „#M …“.
  Bei Erfolg `python3 .claude/hooks/workflow.py handoff --mark cloud`, ⏳-Zeile ausgeben, Turn
  beenden, kein Selbstaufruf; misslingt `create_session`, weiter wie `inline`.
- `herdr`: `python3 .claude/hooks/workflow.py handoff --start` (Seitenleiste: Arbeitsbereich, sonst Tab, Split); bei `STARTED=yes` (auch mit
  `WARN=`) oder `STARTED=already` Turn beenden, bei `STARTED=no` weiter wie `inline`.
- `inline` (auch `none`): `/00-intake #M` selbst aufrufen.

Bei `ENDSTATE=you` (`❗ Du: /00-intake #M — …`, im Auto-Modus seit #1072
`❗ Du: Soll ich mit #M weitermachen? — …`; Auftrag nicht autark) gib die Zeile wörtlich aus und warte auf den PO. Ein `ENDSTATE=waiting`
ohne „aus deinem Auftrag“ (CI, Deploy, Agent) startet keine Kette.

Vorschlag (#589): Ohne nächstes Issue aus dem Auftrag nennt die ✅-Zeile hinter `FOOTER=` oft schon die nächste
Aufgabe („… Als Nächstes startet die Sitzung #M selbst (<Grund>).“), dazu `SUGGEST_ISSUE=M`,
`SUGGEST_SOURCE=epic|milestone|spur|related|priority`, `SUGGEST_REASON=`; bei `SUGGEST_SOURCE=epic-leer` das
Abschlusskriterium des Epics prüfen, nie ein Issue außerhalb vorschlagen. Zeile wörtlich ausgeben und den Folgeauftrag selbst
starten (#1202; Ort per `sitzung-starten.sh --ort`, bei `ZIEL=keins` den Grund in Alltagssprache melden).

### On Failure

Scheitert die Validierung nach dem Auto-Fix: Status nicht auf complete setzen, Restfehler melden, der User entscheidet
(selbst beheben oder neu implementieren).
