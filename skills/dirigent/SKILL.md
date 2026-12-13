---
description: "Dirigent eines Epics: Rechner auslasten, Fertiges schließen, Wartestellen melden"
disable-model-invocation: true
---

# Dirigent

`/dirigent <Repo> #<Epic>` (#881): Diese Sitzung hält alle Rechner mit offenen Epic-Kindern ausgelastet, schließt Fertiges, meldet Wartestellen und Hänger. Was zu tun ist, entscheidet `dirigent.py plan`; die Sitzung führt nur aus. Kein Telegram, kein eigener Code.

Plätze (PO 2026-12-13): iMac 5, Server 2, MacBook Pro 4, MacBook Air 0.

## Setup

```bash
# Hook-Pfad: (1) CLAUDE_PLUGIN_ROOT (2) installed_plugins.json (3) .claude/hooks
_H="${CLAUDE_PLUGIN_ROOT:+${CLAUDE_PLUGIN_ROOT}/core/hooks}"
if [ -z "$_H" ]; then _p="$(python3 -c 'import json,os;d=json.load(open(os.path.expanduser("~/.claude/plugins/installed_plugins.json")));print(next((e["installPath"] for k,v in d.get("plugins",{}).items() if k.startswith("agent-os-openspec@") for e in [next((x for x in v if x.get("scope")=="user"),v[0])]),""))' 2>/dev/null)"; [ -n "$_p" ] && [ -d "$_p/core/hooks" ] && _H="$_p/core/hooks"; fi
_H="${_H:-.claude/hooks}"
WF="python3 ${_H}/workflow.py"
_S="${_H%/core/hooks}/scripts"; [ "$_H" = ".claude/hooks" ] && _S=".claude/scripts"
```

## Übernehmen (auch nach `/clear`)

`hook_utils.dirigent_uebernehmen(None, '<Repo>', <Epic>, {'iMac': 5, 'Server': 2, 'MacBook Pro': 4, 'MacBook Air': 0})` (aus `${_H}/`). `False`: anderer Dirigent aktiv, dem PO sagen, aufhören. Nach `/clear` ist `True` normal; Zustand steht im Auftrag. Seitenleiste (einmal, henemm-infra): `unteraufgaben-seitenleiste.sh --epic <Epic>`.

## Runde

1. `python3 ${_H}/dirigent.py plan`: je Zeile eine Aktion (JSON: `art`, `issue`, `rechner`, ggf. `pane`, `minuten`).
2. Ausführen:
   - `starten`: erst `dirigent.py gestartet <issue> <rechner>`, dann Prompt `/00-intake #<issue>` per `herdr_bridge.start_session(prompt, cwd, label=f"#<issue>", workspace=True)` (Server) bzw. `start_session_remote(prompt, cwd, f"#<issue>", "<rechner>")`.
   - `schliessen`: `workflow.py handoff --close-prev <pane>`; Pane schon weg = Erfolg.
   - `melden_*`, `fehler`: dem PO eine kurze Zeile (Issue, Rechner, Minuten). Keine Rückfrage.
3. **Pflicht:** `python3 ${_H}/dirigent.py warten` im Hintergrund (`run_in_background`) als Wecker, dann Turn beenden. Ohne Wecker schläft der Dirigent ein.
4. Wecker meldet `aenderung`/`zeitlimit`: zurück zu 1.

## Grenzen

`dirigent.py` handelt nie selbst. Ein Dirigent je Epic. Vorgänger zählen nur im Epic. Beenden: `workflow.py queue clear`.

## Versions-Marker (Pflicht)

Letzte Nachricht endet so (Gründe: `docs/befehle/fusszeile.md`):

❗ Du: `/<befehl> #<N>` — <ein Halbsatz, warum>
ℹ️ Status: Workflow `<name>` · Phase `<x>` von 8
⚙ /dirigent · agent-os-openspec 4.48.38

Erste Zeile genau einmal, in einer Form: `✅ Erledigt: <was>. …` (abgeschlossen), `⏳ Läuft noch: <worauf gewartet wird>. …` (vorher `workflow.py waiting "…"`, danach `--clear`) oder `❗ Du: …` (PO ist dran, auch wenn du nur auf ihn wartest; dringend `‼️`). Genaue Zeile: `workflow.py endstate`.

Schritt/Phase = Stand AM ENDE dieser Nachricht: Hook-Hinweis („Nächster Pflicht-Schritt“), nach eigenem Phasenwechsel `workflow.py status`; ohne Hinweis keine Statuszeile. Vor `phase8_complete` ist der Schritt Pflicht (nie bei Bedarf/optional), Workflow nie fertig/abgeschlossen/erledigt. In frei formulierten Arbeitsstandsmeldungen steht er vor `/clear`- oder Kosten-Empfehlung (Übergabe-Blöcke oben bleiben unverändert). Platzhalter ersetzen; nach dem Übergabe-Block, ⚙-Zeile wörtlich zuletzt, auch wenn die übrigen Zeilen entfallen.
