---
description: "Deploy to production"
disable-model-invocation: false
---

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

## Step 0: Selbstaufruf nur bei deploy.autonomous (#707)

Selbst aufgerufen (nicht vom PO)? `$WF deploy-config`: nur bei
`autonomous: true` weiter, sonst STOP und dem PO melden, dass das Deploy auf sein Wort wartet.

## Step 1: Vorabprüfungen

`git status --porcelain`, `git fetch`, `git log HEAD..B --oneline` (B: `workflow.py base-ref`). **STOPP** bei offenen Änderungen, Stand hinter B oder roten Tests.

## Step 2: Deploy-Ablauf lesen

`$WF deploy-config`. **`DEPLOY_CONFIGURED=no`:** nichts deployen, nichts raten; PO fragen (`command`, `verify`, `rollback`), Bestätigtes in `openspec.yaml` unter `deploy:`, neu bei Step 1.

## Step 3: Deploy ausführen

`command`-Zeilen **wörtlich, in Reihenfolge**. Abbruch: STOPP, Grund als Kommentar ins Issue, Meldung an den PO.

## Step 4: Nachprüfung

`verify`-Zeilen ausführen. Scheitert sie (#561):

**a) Technischer Fehlschlag:** Grund ins Issue, `rollback`-Zeilen dem PO **vorschlagen**. Mit `deploy.autonomous`: Claude behebt selbst, deployt neu (#1072).

**b) Fachlicher Befund** (Anforderung live nicht erfüllt): Befund ins Issue, beheben, testen, ausliefern, `/70-deploy` erneut. Ist das Issue schon zu, neu öffnen (`/00-intake #<N>`).

## Haupt-Ordner nachziehen

Neue Session im Haupt-Ordner: `python3 ${_H}/session_singleton_guard.py sync-main`

## Abschluss

Ergebnis in Alltagssprache melden: was jetzt live ist, und bei einem Fehlschlag der nächste Schritt.

## Versions-Marker (Pflicht)

Letzte Nachricht endet so (Gründe: `docs/befehle/fusszeile.md`):

❗ Du: `/<befehl> #<N>` — <ein Halbsatz, warum>
ℹ️ Status: Workflow `<name>` · Phase `<x>` von 8
⚙ /70-deploy · agent-os-openspec 4.134.0

Erste Zeile genau einmal, in einer Form: `✅ Erledigt: <was>. …` (abgeschlossen), `⏳ Läuft noch: <worauf gewartet wird>. …` (vorher `workflow.py waiting "…"`, danach `--clear`) oder `❗ Du: …` (PO ist dran, auch wenn du nur auf ihn wartest; dringend `‼️`). Genaue Zeile: `workflow.py endstate`.

Schritt/Phase = Stand AM ENDE dieser Nachricht: Hook-Hinweis („Nächster Pflicht-Schritt“), nach eigenem Phasenwechsel `workflow.py status`; ohne Hinweis keine Statuszeile. Vor `phase8_complete` ist der Schritt Pflicht (nie bei Bedarf/optional), Workflow nie fertig/abgeschlossen/erledigt. In frei formulierten Arbeitsstandsmeldungen steht er vor `/clear`- oder Kosten-Empfehlung (Übergabe-Blöcke oben bleiben unverändert). Platzhalter ersetzen; nach dem Übergabe-Block, ⚙-Zeile wörtlich zuletzt, auch wenn die übrigen Zeilen entfallen.
