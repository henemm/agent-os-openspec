---
description: "Manage workflows"
disable-model-invocation: true
---

# Sitzungssteuerung

Die verbliebenen Befehle von `workflow.py` (Epic #1709: keine Phasen, kein Workflow-Zustand mehr).

Hintergrund (Begründungen, Sonderfälle): `docs/befehle/80-workflow.md` im Plugin-Ordner — nur bei Bedarf lesen.

## Setup

```bash
# Hook-Pfad: (1) CLAUDE_PLUGIN_ROOT (2) installed_plugins.json (3) .claude/hooks
_H="${CLAUDE_PLUGIN_ROOT:+${CLAUDE_PLUGIN_ROOT}/core/hooks}"
if [ -z "$_H" ]; then _p="$(python3 -c 'import json,os;d=json.load(open(os.path.expanduser("~/.claude/plugins/installed_plugins.json")));print(next((e["installPath"] for k,v in d.get("plugins",{}).items() if k.startswith("agent-os-openspec@") for e in [next((x for x in v if x.get("scope")=="user"),v[0])]),""))' 2>/dev/null)"; [ -n "$_p" ] && [ -d "$_p/core/hooks" ] && _H="$_p/core/hooks"; fi
_H="${_H:-.claude/hooks}"
WF="python3 ${_H}/workflow.py"
_S="${_H%/core/hooks}/scripts"; [ "$_H" = ".claude/hooks" ] && _S=".claude/scripts"
```

## Befehle

```bash
$WF claim <N> [--uebernehmen]     # am Issue eintragen (Konflikt → Exit 1)
$WF claim status [<N>]            # Einträge am Issue
$WF claim freigeben [<N>]         # Arbeit beendet, Issue frei
$WF context                       # Kontextmessung, CONTEXT_HANDOFF=on|off
$WF melden <rechner>/<terminal> "<Text>"   # Nachricht an eine Sitzung
$WF close-self                    # eigene Sitzung schließen (zeitversetzt)
```

### Übergabe an eine frische Sitzung (#667)

```bash
$WF handoff                 # Weg + Startauftrag
$WF handoff --start         # Herdr: eigener Arbeitsbereich in der Seitenleiste
$WF handoff --mark cloud    # Start vermerken (nach create_session)
$WF handoff --same --start  # gleiche Arbeitskopie, frische Sitzung
$WF handoff --close-prev <terminal>   # Vorgängerin schließen
```
Ausgabe `HANDOFF=cloud|herdr|inline|none`, `NEXT=`, Startauftrag zwischen `PROMPT_BEGIN`/`PROMPT_END`; `--start` meldet
`STARTED=yes|no|already`; schon vermerkter Start: `HANDOFF_DONE=<weg>` (#668, keine zweite Sitzung); `--mark` meldet
`MARKED=yes|no`, sonst `WARN=Vermerk fehlgeschlagen (<Typ>)`. Die neue Sitzung schließt die Vorgängerin nach der Übergabe.

## Versions-Marker (Pflicht)

Letzte Nachricht endet so (Gründe: `docs/befehle/fusszeile.md`):

❗ Du: `/<befehl> #<N>` — <ein Halbsatz, warum>
ℹ️ Status: Workflow `<name>` · Phase `<x>` von 8
⚙ /80-workflow · agent-os-openspec 4.134.0

Erste Zeile genau einmal, in einer Form: `✅ Erledigt: <was>. …` (abgeschlossen), `⏳ Läuft noch: <worauf gewartet wird>. …` (vorher `workflow.py waiting "…"`, danach `--clear`) oder `❗ Du: …` (PO ist dran, auch wenn du nur auf ihn wartest; dringend `‼️`). Genaue Zeile: `workflow.py endstate`.

Schritt/Phase = Stand AM ENDE dieser Nachricht: Hook-Hinweis („Nächster Pflicht-Schritt“), nach eigenem Phasenwechsel `workflow.py status`; ohne Hinweis keine Statuszeile. Vor `phase8_complete` ist der Schritt Pflicht (nie bei Bedarf/optional), Workflow nie fertig/abgeschlossen/erledigt. In frei formulierten Arbeitsstandsmeldungen steht er vor `/clear`- oder Kosten-Empfehlung (Übergabe-Blöcke oben bleiben unverändert). Platzhalter ersetzen; nach dem Übergabe-Block, ⚙-Zeile wörtlich zuletzt, auch wenn die übrigen Zeilen entfallen.
