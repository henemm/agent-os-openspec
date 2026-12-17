# Hintergrund zu /70-deploy

Begründungen, Sonderfälle und Erläuterungen zu core/commands/70-deploy.md; der Befehlstext enthält Ablauf und Pflichtschritte.

## Grundsatz

Bringt den aktuellen Stand von `main` live — mit **genau dem Ablauf, den dieses Projekt
festgelegt hat**. Das Framework kennt deine Plattform nicht und rät sie nicht.

> Der Ablauf steht in der Projekt-Config unter `deploy:` (`command`, `verify`, `rollback`).
> Fehlt er, führt dieser Befehl **nichts** aus, sondern fragt ihn einmal ab (Step 2).

## Selbstaufruf bei `deploy.autonomous` (#707)

Der Skill trägt `disable-model-invocation: false`: Mit `deploy.autonomous: true` ruft Claude
`/70-deploy #N` nach `/60-validate` selbst über das Skill-Tool auf. Ohne diesen Schalter blockt
`core/hooks/skill_gate.py` (PreToolUse, Matcher `Skill`) den Aufruf, fail-closed; Step 0 ist der
Text-Rückfall, falls der Hook nicht registriert ist. Der vom PO getippte `/70-deploy` läuft nicht
über das Skill-Tool (Alias bleibt Vollkopie, `alias_sync.FULL_COPY_SKILLS`). In einer
Worktree-Sitzung gilt für den Schalter der gemergte Stand (`origin/HEAD`, fehlt dieser Verweis,
`origin/main`, ersatzweise `origin/master`), sofern die Config im Haupt-Ordner lokal unverändert
ist; sonst der Haupt-Ordner (#153).

## Wiedereinstieg via Issue-Nummer (nach `/clear`)

Der komplette State überlebt jeden `/clear` und jeden Worktree.

**PFLICHT direkt danach** — Workflow wirklich aktivieren (nicht nur die Zeile oben lesen). Ein reines `export OPENSPEC_ACTIVE_WORKFLOW=...` reicht NICHT: Shell-State überlebt keinen Bash-Tool-Aufruf, und in Worktree-Sessions ignoriert `resolve_active_workflow()` die Env-Var ohnehin (Issue #58).

Das `status`-Kommando ist der eigentliche Wiedereinstiegs-Check: Es zeigt die Quelle (`[file]`) und bestätigt Phase/Verdict. **Fasse dem User in 2 Sätzen zusammen, wo der Workflow steht** — steht er vor `phase8_complete`, nenne den offenen Pflicht-Schritt, bevor du deployst.

## Step 1: Vorabprüfungen (plattformunabhängig)

**STOPP, wenn:**
- es nicht committete Änderungen gibt → erst committen
- der Stand hinter `origin/main` liegt → erst nachziehen
- Tests rot sind → erst reparieren (Testbefehl des Projekts ausführen)

## Step 2: Kein Deploy-Ablauf (`DEPLOY_CONFIGURED=no`)

**`DEPLOY_CONFIGURED=no`:** Diesen Fall erreicht nur noch, wer `/70-deploy` von Hand aufruft
(#550): Ein Projekt ohne `deploy:`-Block gilt als ohne Deploy, sein Workflow endet schon mit
`✅ Erledigt`, und kein Plan und keine Fußzeile schlägt `/70-deploy` vor.
Nichts deployen und nichts raten — auch nicht aus Beispielen
oder aus dem, was „üblich“ ist. Stattdessen:

1. Prüfe, ob das Projekt seinen Ablauf schon beschreibt (`CLAUDE.md`, `docs/`, Skripte wie
   `deploy*.sh`). Gefundenes ist ein **Vorschlag**, keine Freigabe.
2. Stelle dem PO genau diese drei Fragen (Vorschlag aus 1 mitgeben, falls vorhanden):
   - Wie kommt der Stand live? → `command`
   - Woran sieht man, dass er live ist? → `verify`
   - Wie geht es zurück, falls nicht? → `rollback`
3. Trage die bestätigten Antworten in `openspec.yaml` unter `deploy:` ein, committe sie und
   beginne `/70-deploy` erneut bei Step 1. Eine Root-`config.yaml` zählt nur, wenn sie einen
   Plugin-Block enthält (#372) — `deploy:` allein reicht dort nicht; eine `HINWEIS:`-Zeile
   der Ausgabe nennt eine so übergangene Datei.
   Ohne Antwort endet der Befehl hier.

## Step 3: Plan-Marker

**Plan-Marker (#510)** — vorher den Deploy als laufend vermerken (`<N>` = Issue-Nummer des
Workflows; ohne Workflow/Issue-Nummer alle `deploy-status`-Aufrufe überspringen, bei
`DEPLOY_CONFIGURED=no` gibt es keinen Marker).

## Step 4: Nachprüfung

Führe die `verify`-Zeilen aus. Erst wenn sie erfolgreich sind, ist der Deploy erledigt —
erst dann den Marker setzen, der den Plan auf „✔ Deploy“ springen lässt.

**a) Technischer Fehlschlag** (Infrastruktur: Server nicht erreichbar, Deploy bricht ab,
`verify` scheitert an der Umgebung):
`python3 .claude/hooks/workflow.py deploy-status failed <N> --note "<Grund>"`, Ergebnis an den
PO und die `rollback`-Zeilen **vorschlagen** (nicht ungefragt ausführen — außer der PO hat das
für dieses Projekt ausdrücklich festgelegt). Im Auto-Modus mit `deploy.autonomous` behebt
Claude den Fehlschlag selbst und deployt erneut (#1072); `rollback` bleibt ein Vorschlag.

**b) Fachlicher Befund** (eine AC ist auf Staging/live nicht erfüllt, die Infrastruktur läuft):
Das ist der **BROKEN-Pfad**, kein neuer Auftrag.

Danach gezielter Fix per `/50-implement`, eine Adversary-Runde aus demselben Kontingent
(Adversary-Limit in `CLAUDE.md`), `/60-validate`, dann erneut ausliefern und `/70-deploy`.
**Kein Korrektur-PR und kein Developer-Agent am Workflow vorbei** — sonst bleiben Plan und
Seitenleiste auf dem alten Stand stehen. Der Rücksprung verwirft den alten Deploy-Stand: Der
Plan zeigt danach „○ Deploy“, nach erneutem Phase 8 „▶ Deploy (offen)“.
Ist der Workflow schon archiviert (`workflow.py find <N>` meldet KEIN laufender Workflow), geht
kein Rücksprung mehr: neuer Workflow mit derselben Issue-Nummer (`/00-intake #<N>`) bzw. ein
Folge-Issue.

## Haupt-Ordner nachziehen (nach gemergtem PR)

Ein Workflow endet im Worktree; der Haupt-Ordner des Projekts auf der Platte bleibt auf altem
Stand — relevant z. B. für Xcode, das den Haupt-Ordner öffnet.

Seit #1069 zieht das Plugin ihn selbst nach: nach `git push` auf den Standardzweig oder
`gh pr merge` aus einem Worktree und nach `scripts/ship.py --merge` (Schalter
`main_folder.auto_sync`, Vorgabe an). Nicht erfasst sind `gh pr merge --auto` und Übernahmen im
Browser.

**Von Hand:** `python3 .claude/hooks/session_singleton_guard.py sync-main`, aus dem Worktree oder
in einer Session im Haupt-Ordner (dort lässt der Guard genau diesen Befehl durch). Er zieht per
`git fetch` + `git merge --ff-only` nach und bricht mit klarer Meldung ab (nichts geändert), wenn
der Ordner Änderungen an versionierten Dateien hat, ein Merge/Rebase läuft, die Historie abweicht,
kein Upstream existiert oder der Abgleich mit dem Server scheitert; aus einem Worktree außerdem,
wenn der Haupt-Ordner nicht auf dem Standardzweig steht.

## Abschluss und Kette

Beende jeden Lauf dieses Befehls — erfolgreich, fehlgeschlagen oder abgebrochen — mit `workflow.py endstate <N>`.

Gib den Wert hinter `FOOTER=` **wörtlich** als Endzustand-Zeile der Nachricht aus (genau eine
der drei Formen `✅ Erledigt: …`, `⏳ Läuft noch: …`, `❗ Du: … — …`). Keine eigene Formulierung,
kein „Nächster: /70-deploy“ daneben. Ohne Issue-Nummer rufe denselben Befehl mit dem
Workflow-Namen auf (`workflow.py endstate <name>`); nur ganz ohne Workflow entfällt der Aufruf.

Kette bei offenem Auftrag (#551, #555): Sie greift nur, wenn der Wert hinter `FOOTER=`
„aus deinem Auftrag“ enthält; `M` ist die Nummer darin (dieselbe wie `NEXT=M` aus
`python3 .claude/hooks/workflow.py queue`). Bei `ENDSTATE=waiting` (`⏳ Läuft noch: Claude
startet #M aus deinem Auftrag. …`, autarker Auftrag) gib die Zeile aus und übergib #M an eine
frische Sitzung (Befehl `workflow.py handoff`, #667), kein Halt für `/clear`. Erst `python3 .claude/hooks/workflow.py handoff`,
dann je nach `HANDOFF=`:
Steht `HANDOFF_DONE=` in der Ausgabe, ist #M schon übergeben (#668): ⏳-Zeile ausgeben und
Turn beenden, keine weitere Sitzung starten (weder `create_session` noch `--start` noch
Selbstaufruf).
- `cloud`: Werkzeug `create_session` (claude-code-remote) mit `prompt` = Text zwischen
  `PROMPT_BEGIN` und `PROMPT_END`, `source_url` = `REPO_URL` (nur wenn ≠ `none`), Titel „#M …“.
  Bei Erfolg `python3 .claude/hooks/workflow.py handoff --mark cloud`, ⏳-Zeile ausgeben, Turn
  beenden, kein Selbstaufruf; misslingt `create_session`, weiter wie `inline`.
- `herdr`: `python3 .claude/hooks/workflow.py handoff --start`; bei `STARTED=yes` (auch mit
  `WARN=`) oder `STARTED=already` Turn beenden, bei `STARTED=no` weiter wie `inline`.
- `inline` (auch `none`): wie bisher `/00-intake #M` selbst aufrufen.

Bei `ENDSTATE=you` (`❗ Du: /00-intake #M — …`, im Auto-Modus seit #1072
`❗ Du: Soll ich mit #M weitermachen? — …`; Auftrag nicht autark) gib die Zeile wörtlich aus und warte auf den PO. Ein `ENDSTATE=waiting`
ohne „aus deinem Auftrag“ (Deploy, CI, Agent) startet keine Kette.
