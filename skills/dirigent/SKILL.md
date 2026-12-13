---
description: "Dirigent eines Epics: Rechner auslasten, Fertiges schließen, Wartestellen melden"
disable-model-invocation: true
---

# Dirigent

Diese Sitzung wird Dirigent eines Epics (`/dirigent <Repo> #<Epic>`, #881): Sie hält alle Rechner mit offenen Epic-Kindern ausgelastet, schließt Fertiges und meldet Wartestellen und Hänger. Was zu tun ist, entscheidet regelbasiert `dirigent.py plan`; die Sitzung führt nur aus. Kein Telegram, kein eigener Code.

Plätze (PO-Entscheidung 2026-12-13): iMac 5, Server 2, MacBook Pro 4, MacBook Air 0. Höchstens ein Start je Rechner und Runde, Ortswahl iMac vor Server vor MacBook Pro.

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

```bash
python3 -c "import sys; sys.path.insert(0, '${_H}/'); import hook_utils as h; print(h.dirigent_uebernehmen(None, '<Repo>', <Epic>, {'iMac': 5, 'Server': 2, 'MacBook Pro': 4, 'MacBook Air': 0}))"
```

`False`: eine andere Sitzung dirigiert dieses Epic schon. Dem PO sagen und aufhören. Nach `/clear` ist `True` normal (gleiche herdr-Kennung bzw. ohne herdr derselbe Claude-Prozess); der Zustand (Epic, Repo, Plätze, `gestartet_um`) steht im Auftrag.

Seitenleiste für den PO (einmal, aus henemm-infra): `unteraufgaben-seitenleiste.sh --epic <Epic>`.

## Runde (Schleife)

1. **Plan:** `python3 ${_H}/dirigent.py plan`. Jede Zeile ist eine Aktion als JSON (`art`, `issue`, `rechner`, ggf. `pane`, `minuten`).
2. **Ausführen**, Aktion für Aktion:
   - `starten`: `python3 ${_H}/dirigent.py gestartet <issue> <rechner>` (zählt 5 min als belegt, gegen Doppelstart), dann starten mit Prompt `/00-intake #<issue>`: auf dem Server `herdr_bridge.start_session(prompt, cwd, label=f"#<issue>", workspace=True)`, sonst `herdr_bridge.start_session_remote(prompt, cwd, f"#<issue>", "<rechner>")`. Die neue Sitzung registriert sich am Issue über `workflow.py start --issue <issue>` (Claim); `workflow.py claim status` zeigt, wer wo arbeitet.
   - `schliessen`: `$WF handoff --close-prev <pane>` (nutzt `close_predecessor`/`_hc_close`). Ist die Pane schon weg, gilt das als Erfolg.
   - `melden_wartet`, `melden_steht`, `melden_haenger`, `melden_rechner`: dem PO in einer kurzen Zeile melden (Issue, Rechner, seit wie vielen Minuten bzw. Rechner nicht erreichbar). Keine Rückfrage, kein Telegram.
   - `fehler`: dem PO melden, Runde trotzdem beenden.
3. **Wecker neu scharf schalten (Pflicht in jeder Runde):** `python3 ${_H}/dirigent.py warten` im Hintergrund starten (Bash mit `run_in_background`). Er endet, sobald sich der Plan 60 s stabil ändert, spätestens nach 20 min. Danach Turn beenden.
4. Meldet sich der Wecker (Ereignis `aenderung` oder `zeitlimit`): zurück zu Schritt 1.

Ohne Schritt 3 schläft der Dirigent ein; deshalb nie eine Runde ohne neuen Wecker beenden.

## Grenzen

- `dirigent.py` startet, schließt und meldet nichts selbst; das tut nur diese Sitzung.
- Ein Dirigent je Epic (Sperre im Auftrag).
- Vorgänger („wartet auf #X“ / „blocked by #X“) zählen nur innerhalb des Epics; ein offener Vorgänger außerhalb blockiert den Start nicht.
- Beenden: `$WF queue clear` hebt Auftrag und Sperre auf.

## Versions-Marker (Pflicht)

Letzte Nachricht endet so (Gründe: `docs/befehle/fusszeile.md`):

❗ Du: `/<befehl> #<N>` — <ein Halbsatz, warum>
ℹ️ Status: Workflow `<name>` · Phase `<x>` von 8
⚙ /dirigent · agent-os-openspec 4.48.37

Erste Zeile genau einmal, in einer Form: `✅ Erledigt: <was>. …` (abgeschlossen), `⏳ Läuft noch: <worauf gewartet wird>. …` (vorher `workflow.py waiting "…"`, danach `--clear`) oder `❗ Du: …` (PO ist dran, auch wenn du nur auf ihn wartest; dringend `‼️`). Genaue Zeile: `workflow.py endstate`.

Schritt/Phase = Stand AM ENDE dieser Nachricht: Hook-Hinweis („Nächster Pflicht-Schritt“), nach eigenem Phasenwechsel `workflow.py status`; ohne Hinweis keine Statuszeile. Vor `phase8_complete` ist der Schritt Pflicht (nie bei Bedarf/optional), Workflow nie fertig/abgeschlossen/erledigt. In frei formulierten Arbeitsstandsmeldungen steht er vor `/clear`- oder Kosten-Empfehlung (Übergabe-Blöcke oben bleiben unverändert). Platzhalter ersetzen; nach dem Übergabe-Block, ⚙-Zeile wörtlich zuletzt, auch wenn die übrigen Zeilen entfallen.
