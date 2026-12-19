---
description: "Gather context for a new feature or bug fix"
disable-model-invocation: false
---

# Phase 1: Context Generation

Hintergrund (Begründungen, Sonderfälle): `docs/befehle/10-context.md` im Plugin-Ordner — nur bei Bedarf lesen.

## Setup

```bash
# Hook-Pfad: (1) CLAUDE_PLUGIN_ROOT (2) installed_plugins.json (3) .claude/hooks
_H="${CLAUDE_PLUGIN_ROOT:+${CLAUDE_PLUGIN_ROOT}/core/hooks}"
if [ -z "$_H" ]; then _p="$(python3 -c 'import json,os;d=json.load(open(os.path.expanduser("~/.claude/plugins/installed_plugins.json")));print(next((e["installPath"] for k,v in d.get("plugins",{}).items() if k.startswith("agent-os-openspec@") for e in [next((x for x in v if x.get("scope")=="user"),v[0])]),""))' 2>/dev/null)"; [ -n "$_p" ] && [ -d "$_p/core/hooks" ] && _H="$_p/core/hooks"; fi
_H="${_H:-.claude/hooks}"
WF="python3 ${_H}/workflow.py"
_S="${_H%/core/hooks}/scripts"; [ "$_H" = ".claude/hooks" ] && _S=".claude/scripts"
```

## Wiedereinstieg (`/10-context #<N>`, nach `/clear`)

`$WF resume 42` (`export` reicht NICHT), Stand in 2 Sätzen; Schritt 1 entfällt. `KEIN laufender Workflow`: fragen, ob neu starten.

## Your Tasks

1. **Start:** `$WF start "[feature-name]" --issue <N>` (`--issue` nur mit bekannter Nummer). Bricht `start` ab (andere Sitzung am Issue registriert, #461): dem PO sagen, wer wo seit wann arbeitet; `--uebernehmen` nur, wenn die andere ruht (`workflow.py claim status`) oder der PO zustimmt. Bestehend: `workflow.py switch "[feature-name]"`.
2. **Gather Context:** betroffene Dateien, Specs in `docs/specs/`, ähnliche Lösungen, Dependencies. **Kontext-Haushalt:** Nachschlagen an einen Explore-Teilagenten (Haiku), nie `general-purpose`; das Context-Dokument schreibt der Hauptkontext (#834); selbst nur mit Zeilenbereich oder gezielter Suche lesen; `workflow.py batch a -- b -- c` bündelt Aufrufe.
3. **Context-Dokument** `docs/context/[workflow-name].md` (Vorlage im Hintergrund).
4. `$WF set-field context_file docs/context/[workflow-name].md`, dann `$WF phase phase2_analyse` (Kontrolle: `workflow.py status`).

## Next Step

### Ausgabe: Zusammenfassung (genau einmal, zuletzt)

---
**Kontext gesammelt.**

Was ich gefunden habe: [betroffene Bereiche, ähnliche Lösungen, Risiken — ohne Dateinamen oder Technik]

---

**Phasenende:** `$WF chain 20-analyse` → erste Zeile von `workflow.py chain`: `CHAIN=call` (`AUTONOMY=auto`): Rufe den Skill `20-analyse` jetzt sofort selbst auf; `wait`: auf den PO warten; `stop`: Turn mit Übergabe und ❗ Du: `/20-analyse #<N>` beenden; `handoff`: Turn mit ⏳-Zeile beenden (nie ✅).

Immer menschlich bleiben — auch bei `AUTONOMY=auto`: AMBIGUOUS-Verdict, zweites BROKEN bzw. Circuit Breaker, Override, Deploy, Stop-Lock.

Nichts zu bauen: `workflow.py no-build --reason "…"`, dann `/99-reset`.

**IMPORTANT:** Do NOT skip to implementation. Context → Analyse → Spec → Implement.

## Versions-Marker (Pflicht)

Letzte Nachricht endet so (Gründe: `docs/befehle/fusszeile.md`):

❗ Du: `/<befehl> #<N>` — <ein Halbsatz, warum>
ℹ️ Status: Workflow `<name>` · Phase `<x>` von 8
<<<<<<< HEAD
⚙ /10-context · agent-os-openspec 4.90.0
=======
⚙ /10-context · agent-os-openspec 4.89.4
>>>>>>> 9b97f335 (fix: Selbst-Leeren – nach Abbruch geht die Arbeit weiter, Release 4.89.4 (Refs #1178))

Erste Zeile genau einmal, in einer Form: `✅ Erledigt: <was>. …` (abgeschlossen), `⏳ Läuft noch: <worauf gewartet wird>. …` (vorher `workflow.py waiting "…"`, danach `--clear`) oder `❗ Du: …` (PO ist dran, auch wenn du nur auf ihn wartest; dringend `‼️`). Genaue Zeile: `workflow.py endstate`.

Schritt/Phase = Stand AM ENDE dieser Nachricht: Hook-Hinweis („Nächster Pflicht-Schritt“), nach eigenem Phasenwechsel `workflow.py status`; ohne Hinweis keine Statuszeile. Vor `phase8_complete` ist der Schritt Pflicht (nie bei Bedarf/optional), Workflow nie fertig/abgeschlossen/erledigt. In frei formulierten Arbeitsstandsmeldungen steht er vor `/clear`- oder Kosten-Empfehlung (Übergabe-Blöcke oben bleiben unverändert). Platzhalter ersetzen; nach dem Übergabe-Block, ⚙-Zeile wörtlich zuletzt, auch wenn die übrigen Zeilen entfallen.
