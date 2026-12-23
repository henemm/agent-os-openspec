# Agent OS + OpenSpec — Workflow-Handbuch

Dieses Dokument erklärt, was das Framework tut, warum es existiert, und wie die einzelnen Teile zusammenspielen. Es richtet sich sowohl an Entwickler, die mit dem System arbeiten, als auch an Product Owner, die verstehen wollen, welche Absicherungen es gibt und wann sie eingreifen.

Wer das Plugin nur benutzen will, beginnt mit der [Bedienung](bedienung.md). Ganze Vorhaben: [Dirigent](dirigent.md).

---

## Wofür ist das Framework gut?

Ohne Struktur neigt Claude dazu, sofort Code zu schreiben — ohne vollständiges Verständnis der Anforderungen, ohne Tests, ohne Verifikation. Das führt zu:

- Implementierungen, die die eigentliche Anforderung verfehlen
- Code, der anfangs funktioniert aber keine Testabdeckung hat
- Commits, die mehr ändern als geplant
- Fehlern, die erst beim nächsten Deployment auffallen

Das Framework erzwingt technisch einen strukturierten Ablauf: **erst verstehen, dann spezifizieren, dann testen, dann implementieren, dann verifizieren.** Kein Schritt kann übersprungen werden — Gates blockieren Claude, bevor Dateien geschrieben werden.

---

## Die zwei Komponenten

### Agent OS
Hook-basiertes System, das Claude's Werkzeugaufrufe (Datei schreiben, Bash ausführen, git commit) abfängt und gegen Regeln prüft. Wenn eine Regel verletzt wird, wird der Werkzeugaufruf blockiert — nicht nur kommentiert, sondern technisch verhindert.

### OpenSpec
Workflow-Framework, das den Entwicklungsprozess in Phasen strukturiert und State persistent speichert. Jede Aufgabe (Feature, Bug) bekommt eine eigene JSON-Datei, die den aktuellen Stand festhält: welche Phase, welche Spec, welche Tests, welche Artefakte.

---

## Der 8-Phasen-Workflow

```
Phase 0: Idle (kein aktiver Workflow)
   ↓
Intake-Bewertung               /00-intake   [Track-Auswahl]
   ↓
Phase 1: Kontext sammeln        /10-context
   ↓
Phase 2: Analysieren            /20-analyse
   ↓
Phase 3: Spezifikation schreiben /30-write-spec
   ↓
Phase 4: User-Freigabe          → User sagt "approved"  [GATE]
   ↓
Phase 5: Failing Tests (RED)    /40-tdd-red             [GATE]
   ↓
Phase 6: Implementieren (GREEN) /50-implement
   ↓
Phase 6b: Adversary-Check       → User sagt "go"        [GATE]
   ↓
Phase 7: Validieren             /60-validate
   ↓
Phase 8: Abgeschlossen          → git commit möglich     [GATE]
   ↓
Deploy                         /70-deploy
```

Für Bugs und schnelle Features gibt es verkürzte Tracks (siehe unten).

---

## Was passiert in jeder Phase

### Vor dem Start — Intake (`/00-intake`)

`/00-intake` ist immer der erste Schritt. **Fast Track ist Standard** (seit 4.39.0, #742): Den Track entscheiden drei Risikofragen, nicht die Größe:

- **Datenverlust:** Werden dauerhafte Daten gelöscht, überschrieben oder migriert?
- **Sicherheit:** Berührt die Änderung Anmeldung, Rechte, Secrets, Schutz-Gates oder Netz-Freigaben?
- **Kundenwirkung:** Sehen Kunden das Verhalten direkt, oder bricht eine veröffentlichte Schnittstelle?

- **Alle Nein** → Fast Track (`feature-fast`): Phasen 3 → 4 → 6 → 8, auch bei großem Umfang
- **Ein Ja** (im Zweifel Ja) → voller Prozess (`feature`): alle Phasen
- **Winzig und ohne Risiko** (höchstens eine Code-Datei oder nur Doku, etwa 30 Zeilen) → Direkt-Weg (`direct`, #781): Phasen 6 → 8, ohne Spec und Freigabe

Die Punkte (Scope, Blast Radius, Unsicherheit, je 0–2) bleiben für Zeitschätzung, Modellwahl und die Tiefe im vollen Prozess (Summe ≤3: Kontext und Analyse in einem Durchgang; 4–6: getrennt). Die alte Regel („Fast Track nur bei Summe 0“) stellt `intake: {track_rule: score}` wieder her.

**Warum:** Den Aufwand des vollen Prozesses rechtfertigt das Risiko, nicht der Umfang — risikoarme Aufgaben sparen so viele Tokens (Epic #734).

### Phase 1 — Kontext sammeln (`/10-context`)

Claude erkundet das Projekt: betroffene Dateien, bestehende Tests, relevante Muster. Das Ergebnis wird in `docs/context/<workflow>.md` gespeichert. Erst danach kann Phase 2 beginnen.

**Warum:** Claude soll das Problem verstehen, nicht erraten. Kontext verhindert, dass Implementierungen vorhandene Patterns ignorieren oder Abhängigkeiten übersehen.

### Phase 2 — Analysieren (`/20-analyse`)

Drei parallele Explore-Agenten durchsuchen den Code nach: (a) betroffenen Komponenten, (b) existierenden Tests, (c) potenziellen Konflikten. Ergebnisse werden in der Context-Datei konsolidiert.

**Warum:** Parallelität spart Zeit. Drei unabhängige Searches decken mehr auf als eine sequenzielle.

### Phase 3 — Spezifikation schreiben (`/30-write-spec`)

Claude schreibt eine formale Spezifikation in `docs/specs/<bereich>/<feature>.md`. Diese enthält zwingend:
- `## Acceptance Criteria` mit nummerierten ACs (`AC-1`, `AC-2`, ...)

Optional (Legacy/zusätzlich möglich): `## Expected Behavior` mit Bullet-Punkten.
Beide Sections werden vom Adversary-Dialog-Parser (`adversary_dialog.py`) gelesen
und zur Checkliste zusammengeführt — `## Acceptance Criteria` allein reicht für
den späteren Adversary-Check bereits aus, eine separate `## Expected Behavior`-
Section ist nicht mehr erforderlich. Sind beide Sections vorhanden, werden ihre
Punkte additiv gemergt (Expected-Behavior-Punkte zuerst, siehe
`docs/specs/fix-965-ac-n-parse.md`).

Das edit_gate.py prüft später, ob diese Struktur vorhanden ist, bevor Code-Edits erlaubt werden.

**Warum:** Ohne schriftliche ACs gibt es kein gemeinsames Verständnis davon, wann die Implementierung "fertig" ist.

### Phase 4 — User-Freigabe [GATE]

Der User liest die Spec und sagt `approved` (oder ähnliche Varianten: "freigabe", "lgtm", "sieht gut aus"). Erst dann kann Phase 5 beginnen.

**Was technisch passiert:** `phase_listener.py` erkennt das Keyword im User-Prompt, setzt `spec_approved: true` im Workflow-JSON und wechselt die Phase automatisch. Ohne diese Freigabe blockiert das edit_gate.py alle Code-Edits.

**Warum:** Der Product Owner gibt explizit grünes Licht für die Spezifikation. Claude kann nicht heimlich weitermachen, wenn die Anforderungen unklar sind. Im Auto-Modus (`autonomy.mode: auto`) gibt ein unabhängig geschriebenes, unauffälliges PO-Briefing frei; sonst wartet Claude auf `approved`. Dieses `approved` kann auch der Leitstand des Projekts per `hc send` geben (#1368).

### Phase 5 — Failing Tests schreiben (`/40-tdd-red`)

Tests werden geschrieben, **bevor** der zugehörige Code existiert. Die Tests müssen fehlschlagen. Der Test-Output wird als Artefakt gespeichert:

```bash
pytest tests/test_feature.py > docs/artifacts/test-red.txt 2>&1
workflow.py add-artifact test_output "docs/artifacts/test-red.txt" "3 tests failed" phase5_tdd_red
workflow.py mark-red "3 tests failed"
```

**Warum:** TDD (Test-Driven Development) stellt sicher, dass Tests die Anforderung prüfen, nicht die Implementierung nachzeichnen. Ein Test, der sofort grün ist, ohne dass Code geschrieben wurde, testet nichts.

### Phase 6 — Implementieren (`/50-implement`)

Ein spezialisierter Developer Agent bekommt die Spec und die failing Tests und schreibt minimalen Code, um die Tests grün zu machen. Nicht mehr, nicht weniger.

**Was technisch passiert:** Das edit_gate.py prüft vor jedem Datei-Edit:
1. Gibt es RED-Artefakte aus Phase 5? (Blockiert sonst)
2. Hat die Spec Acceptance Criteria? (Blockiert sonst)
3. Überschreitet der kumulierte Code-Delta das LoC-Limit? Produktivcode (default 250) und Testcode (default 500) werden getrennt geprüft, gezählt werden nur hinzugefügte Zeilen (Blockiert sonst)

### Phase 6b — Adversary-Check [GATE]

Der User sagt `go`; im Auto-Modus (`autonomy.mode: auto`) entfällt das, wenn die Prüfung unauffällig ist. Dann startet der Adversary-Dialog:

1. Ein `implementation-validator`-Agent (Sonnet) versucht aktiv, die Implementierung zu brechen
2. Er liest die Spec, prüft die ACs, sucht nach Edge Cases
3. Dialog zwischen Fixer (Hauptkontext) und Adversary: mindestens 2 Runden bei hohem Risiko, eine bei niedrigem
4. Ergebnis: **VERIFIED** / **BROKEN** / **AMBIGUOUS**

- `VERIFIED` → Phase 7 freigegeben, git commit möglich (mit gültigem Dialog-Artefakt, #253)
- `BROKEN` → Zurück zu Phase 6, Defekte müssen behoben werden
- `AMBIGUOUS` → User-Review erforderlich, Commit blockiert bis Klärung

**Warum:** Der Implementierer validiert sich nicht selbst. Ein unabhängiger Agent findet Probleme, die der Implementierer übersehen hat.

### Phase 7 — Validieren (`/60-validate`)

Im Standard (schlank, seit 4.47.0, #795) startet kein Prüfagent: `workflow.py qa-stamp` entscheidet, ob die Testreihe erneut laufen muss (`QA_STAMP=ok|stale|none`), der Umfang wird per `git diff --stat` geprüft, die AC-Erfüllung gilt durch den validierten Adversary-Dialog als belegt. Nur mit `validate: {agents: full}` prüfen vier Prüfagenten. Der docs-updater gleicht die Doku ab. Claude dokumentiert den Validierungsstand. Am Ende: `workflow.py finish` archiviert den Workflow.

### Nach dem Abschluss — Deploy (`/70-deploy`) und Reset (`/99-reset`)

`/70-deploy` deployt den aktuellen Stand auf Produktion. Das Command ist projektspezifisch und muss angepasst werden — es enthält Pre-Flight-Checks (Branch, uncommitted changes, Rebase-Status) und das eigentliche Deploy-Kommando.

`/99-reset` schließt und archiviert den aktiven Workflow, oder löscht ihn, wenn er sich noch in einer frühen Phase befindet. Sinnvoll nach erfolgreichem Abschluss oder wenn ein Workflow abgebrochen werden soll.

### Phase 8 — Abgeschlossen

`git commit` wird nur erlaubt, wenn ein VERIFIED-Adversary-Verdict UND ein gültiges, gestempeltes Dialog-Artefakt vorliegen (#253), das jede Code-Datei der Änderungsmenge zitiert und hasht (Abdeckungsprüfung, #259). Das bash_gate.py blockiert den Commit sonst.

---

## Die vier Hooks — technischer Wächter

Hooks sind Python-Skripte, die Claude Code bei bestimmten Ereignissen automatisch ausführt. Sie können erlauben (Exit 0) oder blockieren (Exit 2).

### `phase_listener.py` — Keyword-Wächter (UserPromptSubmit)

Läuft bei **jeder User-Eingabe**. Erkennt Schlüsselwörter und aktualisiert den Workflow-State:

| Keyword | Aktion |
|---------|--------|
| `approved`, `freigabe`, `lgtm`, `sieht gut aus` | Phase 3 → 4, spec_approved = true |
| `go`, `green ok`, `tests ok` | Phase 6/6b → validated, green_approved = true |
| `stop`, `stopp`, `anhalten` | Stop-Lock aktivieren (Teilsatz muss selbst ein Halt sein, #754) |
| `weiter`, `continue`, `resume`, `weitermachen`, `fortfahren` | Stop-Lock deaktivieren (nur Zeile 1) |
| `override`, `ich genehmige` | Override-Token erstellen |

Dieser Hook blockiert nie — er reagiert nur und aktualisiert State.

### `edit_gate.py` — Code-Wächter (PreToolUse Edit/Write)

Läuft **bevor Claude eine Datei schreibt oder bearbeitet**. Prüft sequenziell:

```
1. State-Dateien? → immer BLOCK
2. Immer-erlaubte Verzeichnisse (tests/, docs/, .claude/)? → ALLOW
3. Immer-erlaubte Dateitypen (.md, .yaml, .json)? → ALLOW
4. Keine Code-Datei? → ALLOW
5. Infra-Dateien (.claude/hooks/)? → nur mit Override-Token
6. Stop-Lock aktiv? → BLOCK
7. Kein Workflow für diese Datei? → BLOCK
8. Phase < 6 (phase6_implement)? → BLOCK (ohne Override)
9. Override-Token vorhanden? → ALLOW (überspringt Rest)
10. Keine RED-Artefakte? → BLOCK (außer feature-fast)
11. Spec ohne Acceptance Criteria? → BLOCK
12. LoC-Delta (Produktiv oder Test, getrennt geprüft) > jeweiliges Limit? → BLOCK
→ ALLOW
```

### `bash_gate.py` — Shell-Wächter (PreToolUse Bash)

Läuft **bevor Claude einen Shell-Befehl ausführt**. Besonders relevant bei `git commit`:

```
1. Stop-Lock aktiv? → BLOCK
1b. Schreibzugriff auf die wirksame Gate-Config? → BLOCK (Ausweg: User tippt "override")
2. Reiner git-Befehl (kein commit)? → ALLOW (Fast Path)
3. Versucht Workflow-State direkt zu manipulieren? → BLOCK
4. Sensitive Datei + Output-Befehl? → BLOCK
5. Hardcoded Credentials im Befehl? → BLOCK
6. git commit:
   a. Required-Files nicht staged? → BLOCK
   b. Branch hinter origin/main? → BLOCK
   c. Kein VERIFIED-Verdict (bzw. AMBIGUOUS + Override)? → BLOCK
   d. Kein registriertes, gestempeltes, zum Ist-Stand passendes
      Dialog-Artefakt? → BLOCK (Notbremse: User-Override-Token)
   e. Code-Datei des Commits nicht zitiert und gehasht, teilweise
      gestagt oder Änderungsmenge nicht ermittelbar? → BLOCK
      (Abdeckungsprüfung #259, Notbremse: User-Override-Token)
→ ALLOW
```

Dieselbe Nachweis-Regel (`adversary_dialog.check_dialog_evidence`) gilt beim
Übergang nach `phase8_complete` (`phase`, `complete`, `finish`) — dort ohne Override.

Abdeckungsprüfung (#259): Beim Commit zählt die Änderungsmenge des entstehenden
Commits. Das ist immer mindestens der Index. Bei `-a`, Pfadangabe oder begleitendem
`git add` kommt der Arbeitsbaum gegen HEAD hinzu, bei `--amend` Index und Arbeitsbaum gegen
`HEAD~1`. In Phase 8 zählt jede Code-Datei, die seit der
Basis geändert ist — `base_commit` (bei `workflow.py start` gesetzt) oder
`merge-base(origin/main, HEAD)`, der jüngere gültige Vorfahre von HEAD gewinnt; ohne
beide nur HEAD (degradiert, die Meldung sagt es). `adversary_dialog.py required-files`
listet genau diese Phase-8-Menge. Kill-Switch: `config.yaml` →
`adversary_coverage_gate.enabled: false`.

Basiszweig je Workflow (#875): `origin/main` in Gate 6b und in der Basis oben ist nur die
Vorgabe. Der Workflow-State trägt das Feld `base_branch` (fehlt es, gilt `origin/main`;
Helfer `workflow_base_ref` / `normalize_base_ref` in `hook_utils.py`). Gate 6b,
Änderungsmenge und Prüfbasis (`adversary_dialog.py`) nutzen diesen Zweig. Das Feld ist über
`set-field` geschützt; nachsetzen nur mit `workflow.py set-base origin/<zweig>` (prüft den
Zweig, protokolliert im `phase_log`; nach einem Adversary-Stempel nur mit `--force <grund>`).
Fehlt die Remote-Ref eines explizit gesetzten Zweigs, blockt das Gate; ein fehlgeschlagener
`git fetch` allein blockt nicht.

### `post_bash.py` — Test-Detektor (PostToolUse Bash)

Läuft **nachdem Claude einen Bash-Befehl ausgeführt hat**. Erkennt Test-Framework-Output:

Frameworks: pytest, jest, xcodebuild, go test, cargo test, vitest, mocha

Das Ergebnis landet nur als Hinweis in `last_test_run` (`result` passed/failed, `runner`, `at`). Ein Verdict setzt `post_bash.py` nicht — ein grüner Testlauf ersetzt den Adversary-Dialog nicht (#253). Das Verdict entsteht aus dem gestempelten Dialog-Artefakt (`/50-implement` Step 8, `qa_gate.py --checklist`).

---

## Agenten — Rollen, Modelle und Kontext

Das Framework arbeitet mit spezialisierten Agenten, die vom Hauptkontext (Orchestrator) gespawnt werden. Jeder Agent bekommt bewusst nur den Kontext, den er für seine Aufgabe braucht — nicht mehr.

### Warum Kontext-Isolation?

Ein Agent, der beim Validieren denselben Gedankenfluss sieht wie der Implementierer, tendiert dazu, dessen Logik unbewusst zu bestätigen ("Conversation Drift"). Daher gilt:

- Der **implementation-validator** sieht nie die Reasoning-Chain des Implementierers — nur Spec und Test-Output
- Der **external-validator** liest nie den Source Code — nur Spec und die laufende App
- Der **fresh-eyes-inspector** kennt nicht einmal den Bug-Kontext — er beschreibt nur, was er sieht

### Alle Agenten im Überblick

| Agent | Modell | Tools | Kontext, den er bekommt | Wann eingesetzt |
|-------|--------|-------|-------------------------|-----------------|
| **bug-intake** | Haiku | Read, Grep, Glob, Bash, Task | User-Symptom + Projekt-Codebase | `/00-intake`, Erstaufnahme |
| **analysis-challenger** | Sonnet | Read, Grep, Glob | Fertige Bug-Analyse (kein Reasoning des Investigators) | Nach Bug-Analyse, Devil's Advocate |
| **bug-investigator** | Sonnet | Read, Grep, Glob, Bash, Task, Write, Edit | Vollständiger Code-Zugriff + Bug-Kontext | Tiefe Bug-Analyse |
| **feature-planner** | Sonnet | Read, Grep, Glob, Bash, Task, Write, Edit | Vollständiger Code-Zugriff + Feature-Beschreibung | Phase 1–3 bei Feature-Planung |
| **spec-writer** | Sonnet | Read, Glob, Grep, Write | feature_name + analysis_summary + affected_files | Phase 3: Spec schreiben |
| **spec-validator** | Haiku | Read, Glob, Grep | Nur die Spec-Datei | Nur noch direkt aufrufbar; `/30-write-spec` prüft die Struktur seit #803 mit `workflow.py spec-check` (ohne Agent) |
| **developer-agent** | Opus | Read, Grep, Glob, Bash, Edit, Write | Spec + affected_files + test_command (kein breiterer Kontext) | Phase 6: Implementieren |
| **implementation-validator** | Sonnet | Read, Grep, Glob, Bash | Spec + Test-Outputs — **kein Implementierer-Reasoning** | Phase 6b: Adversary-Check |
| **external-validator** | Sonnet | Bash, WebFetch | Nur Spec (ACs) + App-URL — **kein Source Code** | Phase 7: Externe Validierung |
| **fresh-eyes-inspector** | Sonnet | Read | Nur Screenshots — **kein Bug-Kontext, kein Code** | Phase 6b: UI-Bewertung |
| **test-runner** | Haiku | Bash, Read, Grep | Projekt-Typ (erkennt selbst), kein Feature-Kontext | `/82-test`, Phase 5+6 |
| **docs-updater** | Sonnet | Read, Glob, Grep, Edit, Write | changed_files + feature_summary | Nach Implementierung |
| **user-story-planner** | Opus | Read, Grep, Glob, Write, Edit | Vollständiger Kontext + interaktives JTBD-Interview | `/83-user-story` |

### Modell-Logik

| Modell | Wofür | Agenten |
|--------|-------|---------|
| **Haiku** | Schnelle, mechanische Aufgaben | bug-intake, spec-validator, test-runner |
| **Sonnet** | Analytische und kreative Arbeit | analysis-challenger, bug-investigator, feature-planner, spec-writer, implementation-validator, external-validator, fresh-eyes-inspector, docs-updater |
| **Opus** | Kern-Implementierung + User-Interaktion | developer-agent, user-story-planner, Orchestrator (Hauptkontext) |

### Kontext-Details der kritischen Agenten

**`developer-agent` (Opus):**
Der Agent bekommt genau vier Inputs: Spec-Datei, affected_files, test_files, test_command. Er sieht keine vorherigen Gesprächsrunden, keine Analyse-Phasen, keine Entscheidungspfade — nur das, was er zum Implementieren braucht. Das verhindert Scope Creep durch Kontext-Rauschen.

**`implementation-validator` (Sonnet):**
Bekommt ausdrücklich *nicht* die Reasoning-Chain des Implementierers. Er liest die Spec, führt die Tests aus und sucht aktiv nach Gegenbeweisen. Das ist der Kern des Adversary-Prinzips: er soll die Implementierung angreifen, nicht bestätigen.

**`external-validator` (Sonnet):**
Liest keinen Source Code. Er interagiert mit der laufenden App über HTTP/WebFetch wie ein echter User und prüft jeden AC direkt gegen die App — nicht gegen die Implementierung.

**`fresh-eyes-inspector` (Sonnet):**
Bekommt nur einen Screenshot, keinen Bug-Bericht, keine Erwartung. Er beschreibt, was er sieht. Der Wert liegt in der Unvoreingenommenheit: Er findet andere Probleme als jemand, der den Bug-Kontext kennt.

---

## Workflow-State: das Herzstück

Jede Aufgabe speichert ihren State in einer eigenen JSON-Datei:

```
.claude/workflows/
├── feature-login.json       ← aktiver Workflow
├── bug-checkout-error.json  ← paralleler Workflow
└── _archive/
    └── feature-old.json     ← abgeschlossen
```

Welcher Workflow aktiv ist, ermitteln alle Hooks je Sitzung; `OPENSPEC_ACTIVE_WORKFLOW` ist nur eine der Quellen. Im Haupt-Ordner gehört jeder Workflow der Sitzung, die ihn mit `start`, `switch` oder `resume` übernommen hat; fremde Sitzungen erben ihn nicht. Reihenfolge und Ausnahmen: [architektur.md](architektur.md#parallele-workflows-v3--isolierter-state).

**Wichtige Felder im Workflow-JSON:**

| Feld | Bedeutung |
|------|-----------|
| `current_phase` | Aktuelle Phase (z.B. `phase6_implement`) |
| `spec_approved` | Hat der User die Spec freigegeben? |
| `spec_file` | Pfad zur Spezifikationsdatei |
| `affected_files` | Welche Dateien gehören zu diesem Workflow |
| `test_artifacts` | Registrierte Artefakte (RED-Tests, Screenshots) |
| `red_test_done` | Wurden RED-Tests durchgeführt? |
| `adversary_verdict` | VERIFIED / BROKEN / AMBIGUOUS |
| `last_test_run` | Letzter erkannter Testlauf (`post_bash.py`) — nur Hinweis, nicht gate-relevant |
| `loc_delta_current` | Aktueller Code-Delta in Lines (Produktivcode, nur `added`) |
| `loc_delta_test_current` | Aktueller Code-Delta in Lines (Testcode, nur `added`, eigenes Limit) |
| `phase_log` | Timeline aller Phasen mit Zeiten |

---

## Fast-Track-Varianten

### Feature Fast Track (`--type feature-fast`)
Startet bei Phase 3 (Spec). Überspringt: Kontext, Analyse.
- TDD als Teil der Implementierung (inline, kein separater RED-Phase-Schritt)
- Spec + User-Freigabe weiterhin Pflicht
- Adversary-Check übersprungen

---

## Stop-Lock und Override-Token

### Stop-Lock
Sofortbremse: User sagt `stop` → alle Edit/Write/Bash-Operationen werden blockiert, bis der User `weiter` oder `continue` sagt. Nützlich, wenn Claude in eine falsche Richtung läuft und sofort gestoppt werden muss. Die Sperre gilt je Worktree, im Hauptordner für alle Sitzungen dort; `weiter` ist deshalb in jeder betroffenen Sitzung nötig.

Satzbau-Regel (#754): Gesperrt wird nur, wenn ein Teilsatz der ersten oder letzten Zeile mit dem Stop-Wort beginnt, keine Verneinung enthält und keine Zusatzwörter hat (nur der erste Teilsatz von Zeile 1 darf höchstens 2 haben; Füllwörter wie `bitte` oder `jetzt` zählen nicht). Beispiele, die sperren: `stop`, `Stopp!`, `bitte stopp`, `stopp den Lauf`, `…, dann stopp.` Eine bloße Erwähnung (`Bitte prüfe, ob der Dienst nach dem stop wieder läuft`) sperrt nicht; eingefügter Text, Codeblöcke, `>`-Zeilen, Zitate und Klammern zählen nie. Ein verworfenes Stop-Wort in Zeile 1 meldet ein Hinweis, eine gesetzte Sperre nennt Auslöser und Freigabewort. Für `weiter` gilt dieselbe Regel, nur in Zeile 1; ein Halt in derselben Nachricht gewinnt.

### Override-Token
Ausnahme auf Zeit: User sagt `override` oder `ich genehmige` (als ganze Nachricht) → ein Token wird erstellt, das Phase- und TDD-Check eine Stunde lang überspringt. Es gehört zum aktiven Workflow und öffnet nie den freigegebenen Teil einer Spec (#439).

**Wann sinnvoll:** Wenn ein Gate irrtümlich blockiert (z.B. Phase-State inkonsistent) oder wenn bewusst eine Ausnahme gemacht werden soll.

---

## Gate-Blockierungen: Was der User sieht

Wenn ein Gate blockiert, sieht Claude (und damit der User) eine strukturierte Meldung:

```
BLOCKED: No RED test artifacts found for workflow.
Run /40-tdd-red and register artifacts first.
[wf=feature-login (env) | token=keins | phase=phase6_implement]
```

Die Klammer am Ende zeigt immer:
- Welcher Workflow aktiv ist und wie er aufgelöst wurde (`env` = Umgebungsvariable)
- Ob ein Override-Token vorhanden ist
- Die aktuelle Phase
- Bei LoC-Blocks: aktuelles Delta und Limit, getrennt für Produktiv- und Testcode

---

## Slash-Commands und Hooks: das Zusammenspiel

```
User tippt /10-context
    ↓
phase_listener.py erkennt Command-Kontext
    ↓
Claude sammelt Kontext (Read/Grep — keine Gates)
    ↓
Claude schreibt docs/context/<wf>.md
    ↓ edit_gate.py: .md-Datei? → ALLOW
Claude führt workflow.py phase phase2_analyse aus
    ↓ bash_gate.py: kein git commit, kein Secret → ALLOW
Phase wechselt zu phase2_analyse

User tippt "approved"
    ↓
phase_listener.py erkennt Approval-Keyword
    ↓
spec_approved = true, Phase → phase4_approved (automatisch)

Claude ruft den Skill 50-implement selbst auf
    ↓
Developer Agent startet
    ↓
Agent versucht src/auth.py zu bearbeiten
    ↓ edit_gate.py:
      - Phase 6? ✓
      - RED-Artefakte vorhanden? ✓
      - Spec hat ACs? ✓
      - LoC-Delta < 250 (Produktiv) / < 500 (Test)? ✓
      → ALLOW
Agent schreibt Code
    ↓
Agent führt pytest aus
    ↓ bash_gate.py: kein commit → ALLOW
Tests laufen durch
    ↓
post_bash.py: pytest + "passed" erkannt
    ↓
last_test_run = passed (nur Hinweis — kein Verdict, öffnet keinen Commit)

User tippt "go"
    ↓
phase_listener.py: green_approved = true
    ↓
Adversary-Dialog startet (implementation-validator Agent)
    ↓
Dialog-Artefakt: stamp + add-artifact adversary_dialog → qa_gate.py --checklist
    ↓
VERIFIED → Phase 7 freigegeben

User tippt git commit
    ↓ bash_gate.py:
      - Branch hinter main? nein ✓
      - VERIFIED-Verdict? ✓
      - Dialog-Artefakt gültig, gestempelt, Code unverändert? ✓
      → ALLOW
Commit wird erstellt
```

---

## Parallele Workflows

Mehrere Features/Bugs können gleichzeitig laufen, jeder in einem eigenen State-File. Umgeschaltet wird mit `workflow.py switch` (ein bloßes `export` wird von vorhandenen Zeigern überstimmt):

```bash
python3 .claude/hooks/workflow.py switch feature-login
# Die Hooks dieser Sitzung arbeiten jetzt mit feature-login.json

python3 .claude/hooks/workflow.py switch bug-checkout-error
# Die Hooks dieser Sitzung arbeiten jetzt mit bug-checkout-error.json
```

Das verhindert, dass parallele Arbeiten sich gegenseitig den State überschreiben.

---

## Retrospektive (`/90-retro`)

Nach dem Abschluss eines Workflows analysiert `/90-retro` den archivierten Workflow:

```
/90-retro              → zuletzt abgeschlossenen Workflow analysieren
/90-retro <name>       → bestimmten archivierten Workflow analysieren
/90-retro list         → alle archivierten Workflows auflisten
```

Zeigt: Phasen-Timeline, Dauer pro Phase, Qualitätssignale (Adversary-Findings, Fix-Loop-Iterationen), LoC-Delta, E2E-Scope.

Nützlich für: Prozess-Verbesserungen, Team-Reflektionen, Schätzungs-Kalibrierung.

---

## Alle Slash-Commands auf einen Blick

| Command | Phase | Beschreibung |
|---------|-------|--------------|
| `/00-intake` | vor 1 | Aufgabe bewerten, Track wählen (direct / feature-fast / feature), auch für Bugs |
| `/01-feature` | — | Feature planen (startet feature-planner Agent) |
| `/10-context` | 1 | Relevanten Kontext sammeln |
| `/20-analyse` | 2 | Anforderungen analysieren |
| `/30-write-spec` | 3 | Spezifikation erstellen |
| `/40-tdd-red` | 5 | Failing Tests schreiben (RED) |
| `/50-implement` | 6 | Implementieren (Tests grün machen) |
| `/60-validate` | 7 | Validierung (Teststempel, Umfang, Doku) |
| `/70-deploy` | nach 8 | Deploy auf Produktion (projektspezifisch anpassen) |
| `/80-workflow` | — | Workflows verwalten (start, switch, status) |
| `/81-add-artifact` | — | Test-Artefakte registrieren |
| `/82-test` | — | Tests ausführen (startet test-runner Agent) |
| `/83-user-story` | — | JTBD-basierte User Story Discovery |
| `/90-retro` | nach 8 | Abgeschlossenen Workflow analysieren |
| `/99-reset` | — | Workflow abschließen oder abbrechen |
| `/dirigent` | — | Ganzes Epic vom Dienst abarbeiten lassen ([Dirigent](dirigent.md)) |

---

## Konfiguration

Das Framework wird über `openspec.yaml` im Projektverzeichnis konfiguriert. Wichtige Parameter:

| Parameter | Default | Bedeutung |
|-----------|---------|-----------|
| `scope_guard.max_loc_delta` | 250 | Maximale hinzugefuegte Lines of Code (Produktivcode) |
| `scope_guard.max_test_loc_delta` | 500 | Maximale hinzugefuegte Lines of Code (Testcode, eigenes Limit) |
| `scope_guard.test_path_patterns` | eingebaute Testpfad-Konventionen | Regex-Liste, die Dateien dem Test-Bucket zuordnet |
| `fast_track.require_tdd` | false | TDD-Pflicht auch für Fast Track (`feature-fast`) |
| `workflow.approval_phrases` | [approved, lgtm, ...] | Freigabe-Keywords (wirken nur in `phase3_spec`) |
| `workflow.green_phrases` | [go, green ok, tests ok, gruen ok] | GREEN-Keywords (wirken nur in `phase6_implement`/`phase6b_adversary`) |
| `stop_lock.stop_keywords` | [stop, stopp, anhalten] | Stopp-Keywords |
| `autonomy.mode` | manual | `auto`: Freigaben nach unauffälliger Prüfung ohne User |
| `bash_gate.whitelist` | [] | Scripts, die den State-Integritäts-Check überspringen |
| `worktree.required` | true | `false` schaltet die Worktree-Pflicht für den Hauptordner ab (#1048) |
| `main_folder.auto_sync` | true | `false`: Hauptordner nach Push/Übernahme aus einem Worktree nicht selbst nachziehen; `sync-main` von Hand geht weiter (#1069) |

### Worktree-Pflicht abschalten (`worktree.required`)

Standardmäßig darf eine Sitzung im Hauptordner eines Git-Projekts nur lesen und wechselt für Änderungen per `EnterWorktree` in eine eigene Arbeitskopie. Ausgenommen ist die Leitstand-Sitzung (`claude --agent leitstand`, Hook-Eingabe `agent_type` exakt `leitstand` ohne `agent_id`): sie arbeitet bewusst im Hauptordner und braucht kein Override (#1236). Teilagenten und andere Agenten-Namen bleiben gesperrt. Ohne Git (#445) und in Repos ohne ersten Commit (#1499) greift die Pflicht nicht, weil dort keine Arbeitskopie angelegt werden kann; ab dem ersten Commit gilt sie wie gewohnt.

Ein Projekt, dessen Ablauf im Hauptordner stattfindet, kann das abschalten:

```yaml
worktree:
  required: false
```

- Wirkt nur aus der wirksamen Projekt-Konfigurationsdatei im Hauptordner (`openspec.yaml`, eine Root-`config.yaml` mit Plugin-Block oder `.claude/…`). `settings.local.json` und die Konfiguration einer Worktree-Kopie wirken nicht. Es gibt keine Umgebungsvariable.
- Nur ein ausdrückliches `false` zählt (YAML wertet auch `no`/`off` ohne Anführungszeichen so). `"false"` in Anführungszeichen, `0`, ein leerer Block oder kaputtes YAML lassen die Pflicht an, ebenso fehlendes PyYAML und jeder Lesefehler.
- Gilt nur für das Git-Repository des Projekts selbst; fremde Repositories, Untermodule, eingebettete Repositories und Projektordner unterhalb der Git-Wurzel bleiben gesperrt.
- Diese Einstellung setzt nur der Projektinhaber. Die Konfigurationsdatei ist gegen Änderungen ohne Override-Token geschützt; über einen gemergten Commit wird sie aber wirksam und steht dann sichtbar in der Git-Historie.
- Beim Sitzungsstart zeigt das Banner einen Hinweis, auch nach `clear`/`compact` und auch bei abgeschaltetem Framework (dann ausschließlich diesen Hinweis).
- Eine App-eigene Root-`config.yaml` mit einem Schlüssel `worktree` auf oberster Ebene gilt dadurch als Plugin-Konfiguration und wird schreibgeschützt.

**Risiken ohne Worktree:** Alle Sitzungen im Hauptordner teilen sich Arbeitsdateien und Git-Stand. `scripts/ship.py` schaltet den gemeinsamen Ordner auf den Feature-Zweig, parallele Sitzungen committen dann dorthin. Der Stop-Lock gilt für alle Sitzungen im Hauptordner, das LoC-Gate zählt auch fremde offene Änderungen. Getrennt bleibt nur der aktive Workflow je Sitzung (#1031). Alle übrigen Gates bleiben unverändert; aus einer Worktree-Sitzung in den Hauptordner schreiben bleibt gesperrt.

---

## Übersicht: Wer blockiert wann was

| Situation | Hook | Blockiert weil |
|-----------|------|----------------|
| Code-Edit vor Phase 6 | edit_gate | Phase zu früh |
| Code-Edit ohne Spec-Freigabe | edit_gate | Phase zu früh |
| Code-Edit ohne RED-Tests | edit_gate | TDD-Pflicht |
| Code-Edit ohne Acceptance Criteria | edit_gate | Spec unvollständig |
| Code-Edit > 250 LoC Delta (Produktiv) / > 500 (Test) | edit_gate | Scope zu groß |
| Bash nach "stop" | bash_gate | Stop-Lock aktiv |
| git commit ohne VERIFIED bzw. ohne gültiges Dialog-Artefakt | bash_gate | Adversary-Check fehlt |
| git commit, Branch hinter main | bash_gate | Rebase-Pflicht |
| Hardcoded API-Key im Befehl | bash_gate | Credentials-Schutz |
| Direktes Schreiben in Workflow-JSON | bash_gate | State-Integrität |

---

## Kurz zusammengefasst

**Für den Product Owner:** Das Framework stellt sicher, dass keine Zeile Produktionscode entsteht, bevor du die Spezifikation freigegeben hast. Außerdem verhindert es, dass Änderungen unkontrolliert wachsen oder ohne Verifikation committet werden.

**Für den Entwickler:** Jede Einschränkung ist ein Gate mit einer klaren Fehlermeldung. Gates blockieren nicht willkürlich — sie sagen dir genau, was fehlt und wie du weitermachst. Fast Tracks für Bugs und schnelle Features sind explizit vorgesehen.
