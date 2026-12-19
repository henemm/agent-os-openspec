---
description: "Deploy to production"
disable-model-invocation: false
---
<!-- openspec-alias: do-not-treat-as-legacy-duplicate -->

# Deploy

Bringt `main` live — **genau mit dem Ablauf des Projekts** (`deploy:`).

Hintergrund (Begründungen, Sonderfälle): `docs/befehle/70-deploy.md` im Plugin-Ordner — nur bei Bedarf lesen.

## Setup

```bash
# Hook-Pfad: (1) CLAUDE_PLUGIN_ROOT (2) installed_plugins.json (3) .claude/hooks
_H="${CLAUDE_PLUGIN_ROOT:+${CLAUDE_PLUGIN_ROOT}/core/hooks}"
if [ -z "$_H" ]; then _p="$(python3 -c 'import json,os;d=json.load(open(os.path.expanduser("~/.claude/plugins/installed_plugins.json")));print(next((e["installPath"] for k,v in d.get("plugins",{}).items() if k.startswith("agent-os-openspec@") for e in [next((x for x in v if x.get("scope")=="user"),v[0])]),""))' 2>/dev/null)"; [ -n "$_p" ] && [ -d "$_p/core/hooks" ] && _H="$_p/core/hooks"; fi
_H="${_H:-.claude/hooks}"
WF="python3 ${_H}/workflow.py"
_S="${_H%/core/hooks}/scripts"; [ "$_H" = ".claude/hooks" ] && _S=".claude/scripts"
```

## Wiedereinstieg (`/70-deploy #<N>`, nach `/clear`)

`$WF resume 42`, Stand in 2 Sätzen; vor `phase8_complete` den offenen Pflicht-Schritt nennen.

## Step 0: Selbstaufruf nur bei deploy.autonomous (#707)

Selbst aufgerufen (nicht vom PO)? `$WF deploy-config`: nur bei
`autonomous: true` weiter, sonst STOP mit ❗ Du: `/70-deploy #N` (sperrt auch `skill_gate`).

## Step 1: Vorabprüfungen

`git status --porcelain`, `git fetch origin main`, `git log HEAD..origin/main --oneline`. **STOPP** bei offenen Änderungen, Stand hinter `origin/main` oder roten Tests.

## Step 2: Deploy-Ablauf lesen

`$WF deploy-config`. **`DEPLOY_CONFIGURED=no`:** nichts deployen, nichts raten; PO fragen (`command`, `verify`, `rollback`), Bestätigtes in `openspec.yaml` unter `deploy:`, neu bei Step 1.

## Step 3: Deploy ausführen

Ohne Issue-Nummer `deploy-status` überspringen. `workflow.py deploy-status running <N>`, dann `command`-Zeilen **wörtlich, in Reihenfolge**. Abbruch: `workflow.py deploy-status failed <N> --note "<Grund>"`, STOPP, Meldung an den PO.

## Step 4: Nachprüfung

`verify`-Zeilen ausführen; erst bei Erfolg `workflow.py deploy-status done <N>`. Scheitert sie (#561):

**a) Technischer Fehlschlag:** `deploy-status failed <N> --note "<Grund>"`, `rollback`-Zeilen dem PO **vorschlagen**. Auto-Modus mit `deploy.autonomous`: Claude behebt selbst, deployt neu (#1072).

**b) Fachlicher Befund** (AC live nicht erfüllt) = **BROKEN-Pfad**: `workflow.py deploy-status failed <N> --note "<AC-N verletzt: Befund>"`, `workflow.py phase phase6_implement`, dann `/50-implement`, eine Adversary-Runde aus demselben Kontingent, `/60-validate`, ausliefern, `/70-deploy`. **Kein Korrektur-PR, kein Developer-Agent am Workflow vorbei.** Schon archiviert: neuer Workflow mit derselben Issue-Nummer (`/00-intake #<N>`).

## Haupt-Ordner nachziehen

Neue Session im Haupt-Ordner: `python3 ${_H}/session_singleton_guard.py sync-main`

## Abschluss: Endzustand melden (Pflicht, #550)

`$WF endstate <N>` (ohne Nummer `workflow.py endstate <name>`), Wert hinter `FOOTER=` **wörtlich** als letzte Zeile.

Kette bei offenem Auftrag (#551): nur wenn `FOOTER=` „aus deinem Auftrag“ enthält; `M` = Nummer darin (`NEXT=M` aus `workflow.py queue`).
Bei `ENDSTATE=waiting`: `workflow.py handoff`; steht `HANDOFF_DONE=` da (#668): ⏳-Zeile, Turn beenden, keine weitere Sitzung starten. Sonst je nach `HANDOFF=`:
- `cloud`: `create_session` (`prompt` = Text zwischen `PROMPT_BEGIN`/`PROMPT_END`, `source_url` = `REPO_URL` außer `none`), dann `workflow.py handoff --mark cloud`, Turn beenden; misslingt es, wie `inline`.
- `herdr`: `workflow.py handoff --start` (Seitenleiste: Arbeitsbereich, sonst Tab); `STARTED=yes`/`already` → Turn beenden, `no` → wie `inline`.
- `inline`/`none`: `/00-intake #M` selbst aufrufen.

Bei `ENDSTATE=you` Zeile ausgeben, auf den PO warten.

## Versions-Marker (Pflicht)

Letzte Nachricht endet so (Gründe: `docs/befehle/fusszeile.md`):

❗ Du: `/<befehl> #<N>` — <ein Halbsatz, warum>
ℹ️ Status: Workflow `<name>` · Phase `<x>` von 8
<<<<<<< HEAD
⚙ /70-deploy · agent-os-openspec 4.90.1
=======
⚙ /70-deploy · agent-os-openspec 4.89.4
>>>>>>> 9b97f335 (fix: Selbst-Leeren – nach Abbruch geht die Arbeit weiter, Release 4.89.4 (Refs #1178))

Erste Zeile genau einmal, in einer Form: `✅ Erledigt: <was>. …` (abgeschlossen), `⏳ Läuft noch: <worauf gewartet wird>. …` (vorher `workflow.py waiting "…"`, danach `--clear`) oder `❗ Du: …` (PO ist dran, auch wenn du nur auf ihn wartest; dringend `‼️`). Genaue Zeile: `workflow.py endstate`.

Schritt/Phase = Stand AM ENDE dieser Nachricht: Hook-Hinweis („Nächster Pflicht-Schritt“), nach eigenem Phasenwechsel `workflow.py status`; ohne Hinweis keine Statuszeile. Vor `phase8_complete` ist der Schritt Pflicht (nie bei Bedarf/optional), Workflow nie fertig/abgeschlossen/erledigt. In frei formulierten Arbeitsstandsmeldungen steht er vor `/clear`- oder Kosten-Empfehlung (Übergabe-Blöcke oben bleiben unverändert). Platzhalter ersetzen; nach dem Übergabe-Block, ⚙-Zeile wörtlich zuletzt, auch wenn die übrigen Zeilen entfallen.
