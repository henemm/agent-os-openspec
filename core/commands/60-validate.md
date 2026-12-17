# Phase 7: Validation

Hintergrund (Begründungen, Sonderfälle): `docs/befehle/60-validate.md` im Plugin-Ordner — nur bei Bedarf lesen.

## Wiedereinstieg (`/60-validate #<N>`, nach `/clear`)

`python3 .claude/hooks/workflow.py resume 42` (`export` reicht NICHT), Stand in 2 Sätzen. Die Sitzung wird
automatisch erneut aufgerufen, wenn ein Agent fertig ist; sonst `TaskList`, `TaskStop`, neu starten.
Kontext: `Agent(subagent_type="Explore", model="haiku", prompt="Spec, adversary-dialog.md, config.yaml: Pfade, AC-N, Verdict.")`.

## Prerequisites

`adversary_verdict` gesetzt (`workflow.py status`). **Pflicht vor allem Weiteren:**
`python3 .claude/hooks/adversary_dialog.py validate docs/artifacts/<workflow-name>/adversary-dialog.md`; scheitert sie:
zurück zu `/50-implement` Step 8. Akzeptiert: **VERIFIED** oder **AMBIGUOUS** (mit User-OK).

## Your Tasks

### Step 1: Testlauf und Umfang

Zuerst `python3 .claude/hooks/workflow.py process-mode`: bei `VALIDATE_AGENTS=full` nur die vier Agenten aus
`docs/befehle/60-validate.md`, „Step 1: Voller Umfang“; sonst im Hauptkontext:

1. **Tests:** `python3 .claude/hooks/workflow.py qa-stamp`; nur bei Wert ungleich `QA_STAMP=ok` `python3 .claude/hooks/qa_gate.py --run`.
   Bei `ok` Testzahl aus der Stempel-Ausgabedatei (`docs/artifacts/<wf>/test-run-output.txt`).
2. **Umfang:** `git diff --stat origin/main...HEAD` gegen die Spec; Dateien außerhalb, > 5 Dateien, > 250 LoC App-Code
   namentlich im Validation Report, keine Sperre.
3. **AC-Erfüllung** belegt `adversary_dialog.py validate` (Voraussetzung: AC abgehakt, an Dateistand gebunden).

Bei `qa_gate.require_run: true` nach jedem Auto-Fix `--run` wiederholen (#404).

### Step 2: Ergebnis-Auswertung (alles bestanden → Step 3)

**Step 2b: Fehler → Auto-Fix nur für Nicht-Code** (Doku, Tests, Config) per `Agent(subagent_type="general-purpose", model="sonnet", run_in_background=true, prompt="Behebe nur: [Fehler]. Kein Code.")`, Checks erneut.
**Code-Fund = BROKEN-Pfad:** `workflow.py set-verdict BROKEN --source validate` (#578), zurück zu `phase6_implement`,
Fix per `/50-implement`, eine Adversary-Runde aus demselben Kontingent. Fachlicher Befund der Nachprüfung nach Phase 8:
ebenso (`deploy-status failed --note`), danach erneut `/60-validate` und `/70-deploy`.

### Step 3: Dokumentation aktualisieren (docs-updater/Sonnet)

`Agent(subagent_type="docs-updater", run_in_background=true, prompt="changed_files, feature_summary, spec_file_path (NUR LESEN; die Spec NICHT bearbeiten, eingefroren #230, #439).")` — **ohne `model`**.
Fallback: docs-updater → `agent-os-openspec:docs-updater`, sonst `Agent(subagent_type="general-purpose", model="sonnet", prompt="Lies zuerst .claude/agents/docs-updater.md und folge ihr. …")`.
Spec-Änderung nur über `workflow.py phase phase3_spec`.

### Step 4: Workflow State aktualisieren

`python3 .claude/hooks/workflow.py phase phase8_complete` heißt nur **„Code fertig“** (`ship_status: open`); erst
`ship-status done` (`ship-status skipped` nur ohne Auslieferung) schließt ab (archiviert, im Auftrag abgehakt; kein `finish`).
Von Hand (`scripts/ship.py` meldet selbst): `python3 .claude/hooks/workflow.py ship-status running|done|failed <N> --note "<Stand>"`.

## Validation Report

PASS / FAIL je Check; je Testlauf:
- Full Suite: [N] total, [N] passed, [N] übersprungen — 0 bestanden und ≥ 1 übersprungen ist nicht grün.

## Next Step

### Autonomen Weiterlauf prüfen (PFLICHT)

`/70-deploy` UND `deploy.autonomous: true` (`python3 .claude/hooks/workflow.py deploy-config`) oder Deploy
ohne Halt dokumentiert? Dann committen, Skill `70-deploy` mit `#<N>` **im selben Turn selbst aufrufen**;
bei Hook-Sperre: ❗ Du: `/70-deploy #<N>`. Sonst fragen.

### Beobachtbare Oberfläche prüfen (PFLICHT) — keine eigene Einschätzung ersetzt den Aufruf

```bash
python3 .claude/hooks/workflow.py observable-surface
```

Fehlt die Zeile `OBSERVABLE_SURFACE=no` (auch bei Absturz, ohne Aufruf), wird „Soll ich den Stand sichern?" gefragt:

| Oberfläche | Autonomie dokumentiert | Schlusszeile |
|---|---|---|
| `yes` | nein | Frage „Soll ich den Stand sichern?" |
| `yes` | ja | fest + deploye im selben Turn |
| `no` | nein | Ankündigung: schreibe jetzt fest |
| `no` | ja | fest + deploye im selben Turn |

### Auto-Modus (PFLICHT, #472)

`python3 .claude/hooks/workflow.py autonomy` — nur die gelesene Zeile `AUTONOMY=auto` schaltet um, sonst `manual`. Dann (nach Step 4):

1. `python3 .claude/hooks/workflow.py auto-ship` (#525): nur `AUTO_SHIP=on` schaltet um (aus per `autonomy.ship: false`).
2. **Committen ohne Rückfrage**. Bei `AUTO_SHIP=on` auf `main`, `master`, Default-Branch oder detached `HEAD` VOR dem Commit `git switch -c <workflow-name>`.
3. **Ausliefern:** `python3 .claude/scripts/ship.py [--branch <workflow-name>] [--merge squash]` (Push, PR, CI, Merge;
   `CI=green|red|none MERGED=yes|no|skipped`, bei `CI=red` `FAILED_CHECKS=`); bei `AUTO_SHIP=off` ohne `--merge`.
   Nie `main`/`master`/Default-Branch pushen, nie `--force`, Schutzregeln nie umgehen, rote CI nie überbrücken
   (Code-Fix zählt wie BROKEN); Schutzregel verhindert Merge: „wartet auf Prüfung durch einen Techniker“. Probleme in
   Alltagssprache, nie ein Git-Auftrag an den PO; PR und Merge macht Claude (Git-Policy der Projekt-`CLAUDE.md` sticht).
   **Gescheiterte Auslieferung (#1072):** Im Auto-Modus behebt Claude sie selbst und liefert erneut aus; wartet er dabei
   (CI, Wiederholung), vorher `workflow.py waiting "<worauf>"`. Die ❗-Zeile bleibt Entscheidung, Freigabe und `override` vorbehalten.
4. **Deploy:** ohne `deploy.autonomous: true` bleibt es beim PO (kein `/70-deploy` aus dem Auto-Modus); mit ihm gilt der Satz oben.
5. Einzel-Auslieferung (#640): Versions-Bump im Fix-/Feature-PR; Release-PR nur beim Bündeln mehrerer Issues.
6. `python3 .claude/hooks/workflow.py approvals --auto` → je Eintrag Gate, Zeit, Grund in die Abschlussmeldung (`APPROVALS=0`: „keine automatischen Freigaben").

Immer menschlich bleiben — auch bei `AUTONOMY=auto`: AMBIGUOUS-Verdict, zweites BROKEN bzw. Circuit Breaker, Override, Deploy, Stop-Lock.

### Zusammenfassung an den User

---
✅ **Alles fertig und geprüft.**

**Was wurde umgesetzt:** [Feature/Bugfix in 1–2 Sätzen aus Nutzerperspektive]

**Ergebnis:** alle Prüfungen bestanden, Anforderungen erfüllt.

Soll ich den Stand sichern?

---

Laut Tabelle Ankündigung statt Frage; `AUTONOMY=auto`: `**Ergebnis:**` (`AUTO_SHIP=on`: PR-Link,
gemergt ja/nein) und `**Automatisch freigegeben:**`. Die ❗Du-Zeile nennt nie einen Git-Schritt (PR, Merge, Push, Branch, Commit).

### Abschluss: Endzustand melden (Pflicht, #550)

Auch nach `complete`: `python3 .claude/hooks/workflow.py endstate <N>`; Wert hinter `FOOTER=` **wörtlich** ausgeben
(`✅ Erledigt: …`, `⏳ Läuft noch: …` oder `❗ Du: … — …`), keine zweite Abschlusszeile. `SHIP_STATUS=open`/`running`
trotz Auslieferung: erst `ship-status done`. Warten: `workflow.py waiting "<worauf>" <N>`, dann erneut.

Kette bei offenem Auftrag (#551): nur wenn `FOOTER=` „aus deinem Auftrag“ enthält; `M` = Nummer darin (`NEXT=M` aus `python3 .claude/hooks/workflow.py queue`).
Bei `ENDSTATE=waiting`: `python3 .claude/hooks/workflow.py handoff`; steht `HANDOFF_DONE=` da (#668): ⏳-Zeile, Turn beenden, keine weitere Sitzung starten. Sonst je nach `HANDOFF=`:
- `cloud`: `create_session` (`prompt` = Text zwischen `PROMPT_BEGIN`/`PROMPT_END`, `source_url` = `REPO_URL` außer `none`), dann `workflow.py handoff --mark cloud`, Turn beenden; misslingt es, wie `inline`.
- `herdr`: `workflow.py handoff --start` (Seitenleiste: Arbeitsbereich, sonst Tab, Split); `STARTED=yes`/`already` → Turn beenden, `no` → wie `inline`.
- `inline`/`none`: `/00-intake #M` selbst aufrufen.

Bei `ENDSTATE=you` Zeile wörtlich ausgeben, auf den PO warten. Vorschlag (#589, `SUGGEST_ISSUE=`, `SUGGEST_SOURCE=`,
`SUGGEST_REASON=`): Zeile wörtlich, nichts selbst starten; bei `SUGGEST_SOURCE=epic-leer` Abschlusskriterium des Epics prüfen.

## On Failure

Scheitert sie nach dem Auto-Fix: nicht auf complete setzen, Restfehler melden, der User entscheidet.
