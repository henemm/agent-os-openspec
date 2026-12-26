# Hintergrund zu /50-implement

Begründungen und Sonderfälle zu core/commands/50-implement.md; der Befehlstext enthält Ablauf und Pflichtschritte.

## Step 0: Workflow-State auflösen

Der komplette State (Phase, Spec, RED-Tests, Verdict) überlebt jeden `/clear` und jeden Worktree.

Ein reines `export OPENSPEC_ACTIVE_WORKFLOW=...` reicht NICHT: Shell-State überlebt keinen Bash-Tool-Aufruf, und in Worktree-Sessions ignoriert `resolve_active_workflow()` die Env-Var ohnehin (Issue #58).

Das `status`-Kommando ist der eigentliche Wiedereinstiegs-Check: Es zeigt die Quelle (`[file]`) und bestätigt Phase/Spec/Verdict. Die Zusammenfassung in 2 Sätzen macht sichtbar, dass der `/clear` nichts verloren hat.

**Ohne Issue-Argument** (laufende Session, kein `/clear` dazwischen):
```bash
python3 .claude/hooks/workflow.py status
```

## Step 1: Verify RED Phase Complete

```bash
python3 .claude/hooks/workflow.py status
```

## Hängende Subagenten

Primärer Schutz gegen einen hängenden Subagenten: Die Sitzung wird automatisch erneut aufgerufen,
sobald der Hintergrund-Agent fertig ist. Liegt beim nächsten eigenen Zug noch kein Bericht vor,
`TaskList` prüfen — ist der Agent dort noch als aktiv gelistet, ihn mit `TaskStop` beenden und
mit präziserem Briefing neu starten. Kein endloses Warten.

Nur falls dieser Befehl innerhalb eines `/loop`-Laufs (Selbsttaktung, dynamischer Modus) läuft,
gilt dieselbe Regel: nicht endlos warten, sondern per `TaskList` prüfen und den Agenten bei Bedarf mit `TaskStop` beenden und neu starten.

## Agent-Typen und Fallback (#577)

`developer-agent` und `implementation-validator` sind eigene Agent-Typen (Projekt-Agenten in `.claude/agents/`, lokal auch als Plugin-Agent). Starte sie mit `subagent_type="<name>"` **ohne `model`**: das Modell steht im Frontmatter des Agenten, ein `model`-Parameter würde es überstimmen. Anonyme Starts (`Explore`, `general-purpose`) tragen dagegen immer ein `model`, sonst erben sie das Modell der Hauptsitzung.

**Fallback, wenn ein Typ in der Agent-Liste fehlt:** zuerst der Plugin-Name, sonst `general-purpose` mit dem Modell aus dem Frontmatter, und der Agent liest seine Definition (`.claude/agents/<name>.md`, im Framework-Repo `core/agents/<name>.md`) als Erstes.

## Step 2: Kontext laden (Explore/Haiku)

**Im Vordergrund starten (`run_in_background: false`, #83):** Das Ergebnis wird sofort gebraucht, der Orchestrator hat währenddessen nichts zu tun. Hintergrund-Starts kurzlebiger Prüfagenten ohne Worktree-Isolation kamen wiederholt ohne Bericht zurück — Nachfordern oder Doppelstart kostete jedes Mal eine volle Runde.

**Kontext-Haushalt:** Nachschlagefragen („Wo wird X benutzt?“, „Welche Dateien importieren Y?“, „Wie heißt die Funktion für Z?“) gehen an einen Explore-Teilagenten (Haiku), der mit eigenem, kleinem Kontext liest und nur die Antwort zurückgibt — Recherche ist der größte Token-Posten, und im Hauptkontext zahlt jeder Schritt das Wiederlesen aller vorher gelesenen Dateien erneut.

## Step 3: Developer Agent spawnen (ORCHESTRATOR-PRINZIP)

Der Hauptkontext ist ein **Orchestrator** — er koordiniert, plant, und entscheidet.
Code-Edits gehoeren ausschliesslich dem **Developer Agent**.

**Nach Rueckmeldung des Developer Agent:**
- Tests GRUEN → weiter zu Step 4
- Tests noch ROT → Fehlermeldung per `SendMessage` an denselben developer-agent (Fortsetzung, max. 3 Versuche total); Neustart nach Schritt 3 nur als Rückfall, wenn kein developer-agent dieses Workflows erreichbar ist (#808)
- Nach 3 Versuchen immer noch ROT → Eskalation an User: Root Cause unklar

| Rolle | Darf | Darf NICHT |
|-------|------|------------|
| **Orchestrator** (Hauptkontext) | Read, Grep, Bash (Tests starten, Output lesen), koordinieren | Edit/Write auf Code-Dateien |
| **Developer Agent** (Sub-Task) | Edit, Write, Tests ausfuehren, Code schreiben | Planen, User-Interaktion |

## Step 4: GREEN Artifacts registrieren

Der Developer Agent hat nur die gezielten Tests laufen lassen und deren Output unter
`docs/artifacts/<workflow-name>/green-targeted.txt` gespeichert; die volle Suite (`qa_gate.py --run`)
startet er nie, sie laeuft genau einmal durch den Orchestrator in Step 8d (#804).
Orchestrator registriert `green-targeted.txt` als GREEN-Artifact im Workflow-State.

## Step 6: User-Freigabe der GREEN-Ergebnisse

Freigaben nie über den Auswahldialog (`AskUserQuestion`) einholen, nur als Textzeile: der `phase_listener` sieht ausschließlich getippte Nachrichten, eine im Dialog geklickte Freigabe wirkt nicht und der PO muss sie erneut tippen (#183)

## 8a. Spec parsen — Checkliste erstellen

`adversary_dialog.py parse` zeigt dir die zu beweisenden Punkte — geparst aus `## Expected Behavior` und/oder `## Acceptance Criteria` (`- **AC-N:** ...`) der Spec, je nachdem welche Section(s) vorhanden sind.

Das Protokoll legt der Prüfer selbst an und schreibt es nur über die Schreibbefehle von `adversary_dialog.py` (`anlegen`, `runde`, `herkunft`, `verdict`; #278, #1650). Sie legen nur an oder hängen an und setzen Checkliste, `### Runde N`-Köpfe und `## Verdict` selbst. Hintergrund: Schrieb der Prüfer das Protokoll per `python -c "open(p,'w')…"` neu und stempelte im selben Aufruf, wertete der Auto-Modus-Prüfer von Claude Code das als Fälschung eines Prüfnachweises und sperrte. Der alte Befehl `scaffold` bleibt für Bestandsaufrufe erhalten, ist aber nicht mehr der vorgesehene Weg.

Herkunft der Vorbedingungen (#286): Ist `default_lang` nicht gesetzt, entfaellt der Aufruf; der Agent traegt dann den Hinweistext „kein Sprachprofil konfiguriert (`precondition_origins.default_lang`)" in die Sektion `## Herkunft der Vorbedingungen` ein. Das Gate (`precondition_section_gate`, `mode: warn|block`) prueft, dass die Sektion existiert und jede Verdachtszeile (hoechstens eine Produktions-Schreibstelle) „Bedingung davor" und „Test für diesen Weg" ausgefuellt hat.

## 8b. Adversary-Dialog fuehren

Der Dialog laeuft als Hin-und-Her. **Du als Orchestrator koordinierst:**
1. Adversary Agent nennt naechsten offenen Punkt + was er sehen will
2. Du (Orchestrator) beauftragst Developer Agent, Beweis zu sammeln (Test ausfuehren, Screenshot, Code-Pfad)
3. Developer Agent liefert Beweis-Output → du relayierst an Adversary Agent
4. Adversary Agent bewertet: AKZEPTIERT oder NACHFRAGE
5. Wiederholen bis alle AC-N-Punkte bewiesen ODER Defekt gefunden

## 8c. Dialog-Protokoll speichern

`adversary_dialog.py required-files` listet jede Code-Datei, die seit der Basis des Workflows geaendert ist — dieselbe Menge, die Phase 8
prueft (Basis und ggf. Degradations-Hinweis auf stderr). Das Protokoll muss **jede gelistete Datei**
per `Code reference: <pfad>:<zeile>` zitieren; nur so landet sie beim `stamp` im Hash-Block.

`stamp` hasht jede per `Code reference:` zitierte Datei aus Findings/Confirmations
und haengt einen `## Geprüfte Dateien`-Block an. Das Gate prueft in 8d
gegen diese Hashes statt gegen das Datei-Alter — ohne diesen Schritt wird
das Artifact unabhaengig davon abgelehnt, wie frisch es ist (Issue #131).

**Gate-Wirkung (#253):** Commit-Gate und Phase 8 akzeptieren `VERIFIED` (bzw. `AMBIGUOUS` mit
Override) nur mit diesem registrierten, gestempelten Artifact, dessen gehashte Dateien zum aktuellen
Code passen. Es zaehlt das zuletzt registrierte `adversary_dialog`; ohne Registrierung der
Standardpfad oben. Ein gruener Testlauf aktualisiert nur `last_test_run` — er setzt kein Verdict und
oeffnet keinen Commit. Aendert ein spaeterer Fix (auch ein Auto-Fix in `/60-validate`) eine zitierte
Datei, braucht es einen neuen Dialog.

**Schon beim Wechsel nach Phase 7:** `workflow.py phase phase7_validate` prueft dasselbe — Verdict,
registriertes und gestempeltes Artifact, Abdeckung (#259) — nicht erst Phase 8 oder der Commit. Fehlt
etwas, blockt der Wechsel mit `BLOCKED`. Der BROKEN-Ruecksprung `phase phase6_implement` bleibt frei.

**Aufsetzen auf main nach dem VERIFIED (#289):** `stamp` haelt zusaetzlich einen `## Prüfbasis`-Block
fest (merge-base mit `origin/main`, der gepruefte Stand je Datei als Git-Blob). Aendert main eine
gebundene Datei, gilt der Nachweis nach Rebase/Merge weiter, solange der 3-Wege-Merge (gepruefte
Aenderung auf die neue Basis) konfliktfrei ist und exakt den aktuellen Stand ergibt. Bei Konflikt oder
eigener Nacharbeit ist ein neuer Dialog noetig — deshalb moeglichst **vor** dem Adversary-Dialog auf
main aufsetzen.

**Gate-Wirkung (#259):** Der Hash-Block muss zudem die Aenderungsmenge abdecken — am Commit-Gate jede
Code-Datei des entstehenden Commits, in Phase 8 jede seit der Basis (`base_commit` bzw.
`merge-base(origin/main, HEAD)`) geaenderte Code-Datei, also genau die `required-files`-Liste. Eine
nicht zitierte Datei blockt, am Commit-Gate auch eine teilweise gestagte. Commit-Ausweg: Override-Token;
Kill-Switch: `config.yaml` → `adversary_coverage_gate.enabled: false`.

## 8d. QA-Gate mit Checklist-Validierung

`qa_gate.py --run` (#404) fuehrt `qa_gate.test_command` aus `config.yaml` selbst aus, schreibt
`docs/artifacts/<workflow-name>/test-run-output.txt` und den Lauf-Stempel `qa_run_stamp`. Bei
`qa_gate.require_run: true` verlangen Commit und Phase 8 einen gruenen, zum aktuellen Code und
Testbefehl passenden Stempel; der Datei-Modus `qa_gate.py <datei>` ist veraltet und dann abgeschaltet.
Ohne `--checklist` prueft `qa_gate.py` nur den Testlauf — das oeffnet weder Commit noch Phase 8.

Die Belegdatei schreibt das Gate selbst (#1392): Wird stdout oder stderr auf `test-run-output.txt`
umgeleitet, veraendert die Umleitung die Datei und entwertet den eigenen Stempel. `--run` bricht dann
ab, ohne den Testbefehl auszufuehren oder einen Stempel zu schreiben.

Ausgaben immer unter `docs/artifacts/<workflow-name>/` ablegen, nie unter `/tmp`: Schreibziele
ausserhalb des Projekts blockt `secret_egress_guard` (Ausnahme: das eigene Sitzungs-Scratchpad).

**Tri-State Verdict:**
- **VERIFIED** — Alle Punkte bewiesen, weiter zu Phase 7
- **BROKEN** — Defekte gefunden, zurueck zu Step 3 (neuer Fix + neuer Dialog!)
- **AMBIGUOUS** — nur bei Produktumfang oder sichtbarem Verhalten; Auslegung der Spec ist ein Befund „Spec-Klarstellung nötig“ (LOW), kein AMBIGUOUS (#1458)

**Circuit Breaker (max 3 Iterationen):**
Wenn nach 3 QA-Fixer-Loops noch BROKEN: Eskalation an User mit allen Findings.

## Nachprüfung nach neuem Hauptstand (#1006)

Nach VERIFIED auf einen neuen Hauptstand aufgesetzt, und main hat eine geprüfte Datei geändert,
deren Nachweis #289 nicht überlebt: `next_step`/`endstate` nennen „Auto-Nachprüfung“,
`agent_spawn_gate` lässt genau diesen Prüferstart ohne „override“ durch
(`adversary_dialog.recheck_due`). Seit #1081 gilt das auch nach eigener Änderung nach VERIFIED
(geprüfte Datei geändert oder ungeprüfte Code-Datei hinzugekommen), aber nur bei genau einem
VERIFIED; laufender Rebase, ungelöste Dateien oder fehlende Prüfbasis öffnen nichts.

1. Konflikte lösen, Merge bzw. Rebase ohne ungelöste Dateien abschließen (vorher ist nichts fällig).
2. Neuer Pfad `docs/artifacts/<workflow-name>/adversary-dialog-nachpruefung.md`; der Prüfer legt ihn
   selbst per `anlegen … --pfad <pfad>` an. Der alte Dialog bleibt unangetastet, sonst hebt das
   Überschreiben die Ausnahme vor dem Prüferstart auf.
3. `implementation-validator` wie 8b starten und ihm diesen Pfad im Prompt nennen.
4. Bei VERIFIED: `mv` der neuen Datei über `adversary-dialog.md`, danach 8c (`add-artifact`, `stamp`)
   und 8d (`qa_gate.py --run --checklist`). So bleibt genau ein Dialog; ein zweiter, veralteter
   würde die CI-Prüfung (`ci_adversary_gate.py`) rot machen.
5. Bei BROKEN: `workflow.py set-verdict BROKEN:<Kurzgrund> --source adversary`, Befunde an den
   developer-agent (wie 8b), danach `adversary-dialog-nachpruefung.md` löschen; zurück zu
   `phase6_implement`, normales Kontingent (#259, #794). Auslegungsfragen: Tech Lead klärt sie in „## Klarstellungen“ der Spec, Neulauf zählt zum bestehenden Kontingent (#1458); bei AMBIGUOUS wegen Produktumfang oder sichtbarem Verhalten den PO fragen.
6. Danach Phase beibehalten (phase7, phase8) bzw. aus phase6/6b `workflow.py phase phase7_validate`.

## Zeitüberschreitung und Umgebungsfehler zählen nicht (#1569)

Ein Ergebnis `ABORTED:<Grund>` (Zeitüberschreitung; `qa_gate.py --run` schreibt es selbst) oder `ENV:<Grund>` (Umgebungsfehler, z. B. fehlendes `flock`; `workflow.py set-verdict ENV:<Grund>`) ist kein Befund am Code: Es zählt weder als BROKEN noch als letztes Urteil und hebt keine Sperre auf. Echte BROKEN-Zählung und VERIFIED-Sperre bleiben unverändert.

## Nachprüfung nach dem zweiten BROKEN (#1081)

Nach dem zweiten BROKEN (das letzte Urteil BROKEN) nennen `next_step`/`endstate` die
„Auto-Nachprüfung der behobenen Befunde“: Claude behebt die Befunde und lässt nur diese Punkte
eng nachprüfen; `agent_spawn_gate` erlaubt genau diesen dritten Start ohne `override`. An den PO
geht nur ein Befund, der Produktumfang oder sichtbares Verhalten betrifft (ob ein Befund technisch
ist, beurteilt die Sitzung). Ab dem dritten BROKEN, oder wenn auf zwei BROKEN ein anderes Urteil
als BROKEN/VERIFIED folgt, sperrt das Gate; dann entscheidet der Leitstand, ohne Leitstand der PO
(Meldung in Alltagssprache). Keine Sitzung tippt `override`, das Wort gehört allein dem PO.

## Implementation Constraints

Follow scoping limits:
- **Max 4-5 files** per change
- **Max +/-250 LoC** total
- **Functions <= 50 LoC**
- **No side effects** outside spec scope

## Next Step

Kontext-Haushalt: Ein Schritt mit 200k Token Kontext kostet etwa das Fünffache eines Schritts mit 40k.

## Common Mistakes

- **Adding unrequested features** -> Scope creep
- **Skipping tests** -> Not TDD
- **Large functions** -> Hard to test/maintain
- **Not running tests** -> Might still be RED
- **Skipping adversary** -> Commit will be BLOCKED
- **Skipping User-Freigabe** -> Validation BLOCKED without user approval
- **Orchestrator schreibt Code selbst** -> Verletzt Orchestrator-Prinzip, kein Isolation-Schutz

## Step 6 bis 8d (Wortlaut vor #740)

Ausgelagert mit #740; der Befehl nennt den Ablauf als knappen Schritt mit allen Aufrufen.

### Step 6: User-Freigabe der GREEN-Ergebnisse (PFLICHT)

Zuerst den Autonomie-Modus pruefen (`workflow.py autonomy`):

```bash
python3 .claude/hooks/workflow.py autonomy
```

**Bei `AUTONOMY=auto`** (#471) die GREEN-Freigabe automatisch pruefen lassen (`workflow.py auto-green`):

```bash
python3 .claude/hooks/workflow.py auto-green
```

- `AUTO_GREEN=done` → GREEN ist automatisch freigegeben (`green_approved`, protokolliert in `approvals`). Gib die Zusammenfassung unten als reine Information aus — ohne die Zeile mit `go` und ohne Rueckfrage — und gehe direkt zu Step 7. Auffaelligkeiten nicht zurueckhalten: sie stehen in der Zusammenfassung und gehen an den Adversary.
- `AUTO_GREEN=human` → nenne die `REASON=`-Zeile und verfahre wie im Modus `manual` unten.

**Bei `AUTONOMY=manual` oder `AUTO_GREEN=human`:**

**STOP! Du darfst NICHT weitermachen ohne User-Freigabe!**

Praesentiere dem User folgende Zusammenfassung:

---
**Implementierung fertig — deine Freigabe bitte.**

**Was wurde umgesetzt?**
[Feature/Bugfix in 1–2 Sätzen aus Nutzerperspektive — kein Code, keine Dateinamen]

**Was funktioniert jetzt?**
- [Konkretes Verhalten 1 aus Nutzersicht]
- [Konkretes Verhalten 2 aus Nutzersicht]

**Qualitätsprüfungen:** [N] Tests ✅ bestanden[, N fehlgeschlagen ❌ — falls vorhanden mit Erklärung in einfacher Sprache]

**Auffälligkeiten:**
[Alles was aufgefallen ist — oder: Keine]

Wenn das Ergebnis so stimmt, schreibe `go`.

---

**WICHTIG:**
- Du darfst NICHT selbst entscheiden ob Auffaelligkeiten relevant sind
- Du darfst NICHT "go" simulieren oder die Freigabe umgehen
- Der User gibt frei mit: "go", "weiter", "tests ok", "green ok"
- Freigaben nie über den Auswahldialog (`AskUserQuestion`) einholen, nur als Textzeile

### Step 7: Update Workflow State to Adversary Phase

```bash
python3 .claude/hooks/workflow.py phase phase6b_adversary
```

### Step 8: Run Adversary Dialog (MANDATORY)

**Du kannst NICHT direkt zu `/60-validate` springen. Der Adversary-Dialog muss zuerst stattfinden.**

#### 8a. Spec parsen — Checkliste erstellen

```bash
python3 .claude/hooks/adversary_dialog.py parse <spec-pfad>
```

Das Protokoll legt die Hauptsitzung nicht an; der Prüfer erzeugt es in 8b selbst mit `anlegen` (#1650).

Ist in der Projekt-`config.yaml` `precondition_origins.default_lang` gesetzt, zusaetzlich die Tabelle erzeugen und dem `implementation-validator`-Auftrag beilegen:

```bash
python3 .claude/hooks/precondition_origins.py --lang <default_lang> --root .
```

Ist `default_lang` nicht gesetzt, entfaellt der Aufruf.

#### 8b. Adversary-Dialog fuehren

Starte den `implementation-validator` Agent mit der Checkliste:

```
Agent(subagent_type="implementation-validator", description="Adversary-Dialog", run_in_background=true, prompt="
  Pruefe den aktuellen Workflow gegen die Spec.
  Hier ist die Checkliste der zu beweisenden Punkte:
  [Punkte aus 8a einfuegen]

  REGELN:
  - Lies NUR die Spec (nicht den Code!)
  - Fordere fuer JEDEN Punkt einen Beweis (Screenshot, Test-Output, konkreter Code-Pfad)
  - Akzeptiere NICHT die erste Antwort — bohre nach, frage nach Edge Cases
  - Mindestens 2 Runden Dialog bei hohem Risiko, 1 Runde bei niedrigem Risiko (Stufe: `python3 .claude/hooks/adversary_dialog.py risk`); auch eine einzige Runde belegt jeden Punkt
  - Fuehre Tests aus und speichere Output
  - Nutze das Structured Findings Schema (python3 .claude/hooks/adversary_dialog.py schema)
  - Protokoll nur ueber adversary_dialog.py: anlegen <workflow> <spec>, runde <protokoll> (stdin, je Runde),
    herkunft <protokoll> (stdin), verdict <protokoll> <VERIFIED|BROKEN|AMBIGUOUS> (stdin),
    dann tick je Punkt und stamp; jeder Schritt ein eigener Aufruf, nie per Python/open()/Umleitung")
```

Fordert der Adversary einen Beweis, beauftragst du den Developer Agent und relayierst dessen Output — bis alle AC-N-Punkte bewiesen ODER ein Defekt gefunden ist.

Abgehakt wird ein bewiesener Punkt nur über `python3 .claude/hooks/adversary_dialog.py tick <Protokoll> <Punkt> --beleg "<Zitat>"`, das der Prüfer selbst aufruft: es setzt `- [x]` samt Beleg nur, wenn das Zitat wörtlich unter `## Dialog` steht, und lehnt nachgelagerte Punkte ab (die belegt `workflow.py nachweis`); freies Editieren der Häkchen sperrt der Auto-Modus-Prüfer von Claude Code (#1631).

**Bei BROKEN:** Befundliste per `SendMessage` an denselben developer-agent (Fortsetzung); Neustart nach Schritt 3 nur als Rückfall, wenn kein developer-agent dieses Workflows erreichbar ist (#808) — nicht selbst fixen!

Vorher `workflow.py set-verdict BROKEN:<Kurzgrund> --source adversary` (#794): Bis dahin schrieb erst `qa_gate.py --checklist` ein Ergebnis in den Zustand; ein BROKEN aus dem Dialog fehlte dort, `agent_spawn_gate` ließ deshalb einen dritten Lauf zu, und die Eskalation hing nach Übergaben nur am Gesprächsverlauf. Mit dem Eintrag nennt der Workflow selbst den nächsten Schritt (seit #1081: nach dem zweiten BROKEN die enge Nachprüfung, ab dem dritten die Entscheidung des Leitstands bzw. PO).

#### 8c. Dialog-Protokoll speichern

**Pflicht-Liste zuerst (#259):**
```bash
python3 .claude/hooks/adversary_dialog.py required-files
```
Das Protokoll (`docs/artifacts/<workflow-name>/adversary-dialog.md`) muss **jede gelistete Datei**
per `Code reference: <pfad>:<zeile>` zitieren. Registriere es im Workflow:
```bash
python3 .claude/hooks/workflow.py add-artifact adversary_dialog \
    "docs/artifacts/<workflow-name>/adversary-dialog.md" \
    "Adversary Dialog Protokoll" phase6b_adversary
```

**Stemple das Artifact (PFLICHT):**
```bash
python3 .claude/hooks/adversary_dialog.py stamp \
    "docs/artifacts/<workflow-name>/adversary-dialog.md"
```
Ohne Stempel lehnt das Gate das Artifact ab. Aendert ein spaeterer Fix eine zitierte Datei, braucht es einen neuen Dialog.

#### 8d. QA-Gate mit Checklist-Validierung

```bash
python3 .claude/hooks/qa_gate.py --run \
    --checklist docs/artifacts/<workflow-name>/adversary-dialog.md \
    --screenshot docs/artifacts/<workflow-name>/adversary-screenshot.png

# Fuer Infra-Tickets (ohne UI):
python3 .claude/hooks/qa_gate.py --run \
    --checklist docs/artifacts/<workflow-name>/adversary-dialog.md \
    --infra --no-visual "Infra-Ticket ohne UI"
```

`--run` fuehrt `qa_gate.test_command` aus `config.yaml` selbst aus (Ausgabe `docs/artifacts/<workflow-name>/test-run-output.txt`, Stempel `qa_run_stamp`); der Datei-Modus `qa_gate.py <datei>` ist veraltet und bei `qa_gate.require_run: true` abgeschaltet (#404). Ohne `--checklist` oeffnet `qa_gate.py` weder Commit noch Phase 8. Ausgaben immer unter `docs/artifacts/<workflow-name>/` ablegen, nie unter `/tmp`.

**Verdict:** VERIFIED → Phase 7; BROKEN → wie oben (Fix durch Fortsetzung desselben developer-agent, Rückfall Schritt 3) + neuer Dialog, nach dem zweiten BROKEN genau eine enge Nachprüfung der behobenen Befunde, drittes BROKEN → Leitstand (ohne Leitstand PO); AMBIGUOUS nur bei Produktumfang oder sichtbarem Verhalten → PO. Auslegungsfragen zur Spec (kein Bruch, Tests grün) klärt der Tech Lead selbst im Spec-Abschnitt „## Klarstellungen“, danach läuft die Gegenprüfung gegen die geklärte Spec neu (VERIFIED oder BROKEN); dieser Neulauf zählt zum bestehenden Kontingent (höchstens eine weitere Runde wie bei BROKEN, kein Endlos-Kreis). AMBIGUOUS geht nur bei Produktumfang oder sichtbarem Verhalten an den PO. Fix-Befunde einer Runde in einem `developer-agent` bündeln (fortsetzen per `SendMessage`, #808), Rückfragen ebenso. `agent_spawn_gate` sperrt weitere Adversary-Starts nach VERIFIED (ohne fällige Nachprüfung) oder 3× BROKEN (#578, #1081).

**Wenn VERIFIED (oder vom PO bestätigtes AMBIGUOUS):**
```bash
python3 .claude/hooks/workflow.py phase phase7_validate
```
