# Deploy

Bringt `main` live — **genau mit dem Ablauf des Projekts** (`deploy:`).

Hintergrund (Begründungen, Sonderfälle): `docs/befehle/70-deploy.md` im Plugin-Ordner — nur bei Bedarf lesen.

## Wiedereinstieg (`/70-deploy #<N>`, nach `/clear`)

`python3 .claude/hooks/workflow.py resume 42`, Stand in 2 Sätzen; vor `phase8_complete` den offenen Pflicht-Schritt nennen.

## Step 0: Selbstaufruf nur bei deploy.autonomous (#707)

Selbst aufgerufen (nicht vom PO getippt)? `python3 .claude/hooks/workflow.py deploy-config`: nur bei
`autonomous: true` weiter, sonst STOP mit ❗ Du: `/70-deploy #N` (sperrt auch `skill_gate`).

## Step 1: Vorabprüfungen

`git status --porcelain`, `git fetch origin main`, `git log HEAD..origin/main --oneline`. **STOPP** bei offenen Änderungen, Stand hinter `origin/main` oder roten Tests.

## Step 2: Deploy-Ablauf lesen

`python3 .claude/hooks/workflow.py deploy-config`. **`DEPLOY_CONFIGURED=no`:** nichts deployen, nichts raten; PO fragen (`command`, `verify`, `rollback`; Vorgehen im Hintergrund), Bestätigtes in `openspec.yaml` unter `deploy:`, neu bei Step 1.

## Step 3: Deploy ausführen

Ohne Issue-Nummer `deploy-status` überspringen. `workflow.py deploy-status running <N>`, dann `command`-Zeilen **wörtlich, in Reihenfolge**. Abbruch: `workflow.py deploy-status failed <N> --note "<Grund>"`, STOPP, Meldung an den PO.

## Step 4: Nachprüfung

`verify`-Zeilen ausführen; erst bei Erfolg `workflow.py deploy-status done <N>`. Scheitert sie (#561):

**a) Technischer Fehlschlag:** `deploy-status failed <N> --note "<Grund>"`, `rollback`-Zeilen dem PO **vorschlagen**. Im Auto-Modus mit `deploy.autonomous: true` behebt Claude den Fehlschlag selbst und startet das Deploy erneut (#1072); ein `rollback` bleibt Vorschlag an den PO.

**b) Fachlicher Befund** (AC live nicht erfüllt) = **BROKEN-Pfad**: `workflow.py deploy-status failed <N> --note "<AC-N verletzt: Befund>"`, `workflow.py phase phase6_implement`, dann `/50-implement`, eine Adversary-Runde aus demselben Kontingent, `/60-validate`, ausliefern, `/70-deploy`. **Kein Korrektur-PR, kein Developer-Agent am Workflow vorbei.** Schon archiviert: neuer Workflow mit derselben Issue-Nummer (`/00-intake #<N>`).

## Haupt-Ordner nachziehen

Neue Session im Haupt-Ordner: `python3 .claude/hooks/session_singleton_guard.py sync-main`

## Abschluss: Endzustand melden (Pflicht, #550)

`python3 .claude/hooks/workflow.py endstate <N>` (ohne Nummer `workflow.py endstate <name>`), Wert hinter `FOOTER=` **wörtlich** als letzte Zeile.

Kette bei offenem Auftrag (#551): nur wenn `FOOTER=` „aus deinem Auftrag“ enthält; `M` = Nummer darin (`NEXT=M` aus `workflow.py queue`).
Bei `ENDSTATE=waiting`: `python3 .claude/hooks/workflow.py handoff`; steht `HANDOFF_DONE=` da (#668): ⏳-Zeile, Turn beenden, keine weitere Sitzung starten. Sonst je nach `HANDOFF=`:
- `cloud`: `create_session` (`prompt` = Text zwischen `PROMPT_BEGIN`/`PROMPT_END`, `source_url` = `REPO_URL` außer `none`), dann `workflow.py handoff --mark cloud`, Turn beenden; misslingt es, wie `inline`.
- `herdr`: `workflow.py handoff --start` (Seitenleiste: Arbeitsbereich, sonst Tab); `STARTED=yes`/`already` → Turn beenden, `no` → wie `inline`.
- `inline`/`none`: `/00-intake #M` selbst aufrufen.

Bei `ENDSTATE=you` Zeile ausgeben, auf den PO warten.
