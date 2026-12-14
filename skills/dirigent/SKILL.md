---
description: "Dirigent eines Epics: Rechner auslasten, Fertiges schließen, Wartestellen melden"
disable-model-invocation: true
---

# Dirigent

`/dirigent <Repo> #<Epic>` (#881): hält alle Rechner mit offenen Epic-Kindern ausgelastet, schließt Fertiges, meldet Wartestellen und Hänger. `dirigent.py plan` entscheidet, die Sitzung führt aus.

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

`hook_utils.dirigent_uebernehmen(None, '<Repo>', <Epic>, {'iMac': 5, 'Server': 2, 'MacBook Pro': 4, 'MacBook Air': 0})`. `False`: anderer Dirigent aktiv, dem PO sagen, aufhören. Seitenleiste einmal: `unteraufgaben-seitenleiste.sh --epic <Epic>` (henemm-infra).

## Ortsregel

Plätze nur auf erlaubten Rechnern laut `PROJEKTE` in `henemm-infra/scripts/sitzung-starten.sh` (#888); Label `ort:imac` am Issue erlaubt den iMac.

## Runde

1. `python3 ${_H}/dirigent.py plan`: je Zeile eine Aktion (JSON: `art`, `issue`, `rechner`, ggf. `pane`, `minuten`).
2. Ausführen:
   - `starten`: erst `dirigent.py gestartet <issue> <rechner>`, dann `/00-intake #<issue>` per `herdr_bridge.start_session(prompt, cwd, label=f"#<issue>", workspace=True, handoff=False)` bzw. `start_session_remote(..., "<rechner>")`.
   - `schliessen`: `workflow.py handoff --close-prev <pane> --fertig`; schon weg = Erfolg. Wer schließt was: der Aufräumer schließt nur Vorgängerinnen mit Übergabe-Beleg (ohne `--fertig`), der Dirigent nur Panes geschlossener Issues.
   - Alle `melden_*` (außer `melden_rechner`) und `fehler`: eine Zeile in Sitzung/Leiste, nie Telegram.
3. `dirigent.py ausfall`: je `senden`-Zeile eine Nachricht, auf dem Server `/home/hem/claude-mq/send.sh infra broadcast high "Rechner <R> nicht erreichbar" "<Details>"` (Mac: `ssh henemm`); nach 2 Runden, einmal je Störung.
4. **Pflicht:** `dirigent.py warten` im Hintergrund als Wecker, dann Turn beenden. Bei `aenderung`/`zeitlimit` zurück zu 1.

## Dienst ohne Sitzung (#895)

`dirigent.py run` führt je Auftrag eine Runde selbst aus (Start über den Fernstart-Weg, Schließen des Arbeitsbereichs, Meldungen nur ins Protokoll `dirigent.log`); Sperre gegen Doppelläufe, Exit 1 bei gescheiterter Aktion. Aufträge: `dirigent.py auftrag add <Repo> #<Epic>` oder Kette `#<N> [<Repo>]#<M> …`, `auftrag list`, `auftrag remove <Schlüssel>`; Daten in `$OPENSPEC_DIRIGENT_DIR`. Takt und Heartbeat folgen in #896.

## Grenzen

`dirigent.py plan` handelt nie selbst; ausgeführt wird von der Sitzung oder von `dirigent.py run`. Ein Dirigent je Epic. Beenden: `workflow.py queue clear`.

## Versions-Marker (Pflicht)

Letzte Nachricht endet so (Gründe: `docs/befehle/fusszeile.md`):

❗ Du: `/<befehl> #<N>` — <ein Halbsatz, warum>
ℹ️ Status: Workflow `<name>` · Phase `<x>` von 8
⚙ /dirigent · agent-os-openspec 4.48.45

Erste Zeile genau einmal, in einer Form: `✅ Erledigt: <was>. …` (abgeschlossen), `⏳ Läuft noch: <worauf gewartet wird>. …` (vorher `workflow.py waiting "…"`, danach `--clear`) oder `❗ Du: …` (PO ist dran, auch wenn du nur auf ihn wartest; dringend `‼️`). Genaue Zeile: `workflow.py endstate`.

Schritt/Phase = Stand AM ENDE dieser Nachricht: Hook-Hinweis („Nächster Pflicht-Schritt“), nach eigenem Phasenwechsel `workflow.py status`; ohne Hinweis keine Statuszeile. Vor `phase8_complete` ist der Schritt Pflicht (nie bei Bedarf/optional), Workflow nie fertig/abgeschlossen/erledigt. In frei formulierten Arbeitsstandsmeldungen steht er vor `/clear`- oder Kosten-Empfehlung (Übergabe-Blöcke oben bleiben unverändert). Platzhalter ersetzen; nach dem Übergabe-Block, ⚙-Zeile wörtlich zuletzt, auch wenn die übrigen Zeilen entfallen.
