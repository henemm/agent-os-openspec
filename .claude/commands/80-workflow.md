---
description: "Manage workflows"
disable-model-invocation: true
---
<!-- openspec-alias: do-not-treat-as-legacy-duplicate -->

# Workflow Management

Manage multiple parallel workflows with isolated state (v3).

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

## Wiedereinstieg (`/80-workflow #<N>`, nach `/clear`)

Zuerst `$WF resume 42`, Stand in 2 Sätzen inklusive des nächsten Pflicht-Schritts. Andere Argumente (`list`, `status`, `switch <name>` …) laufen wie unten.

## Commands

```bash
$WF list
$WF sessions [--json]
$WF status
$WF start "feature-name"
$WF switch "other-feature"
$WF phase phase4_approved
$WF set-field spec_file|context_file|github_issue <wert>
$WF set-field loc_limit_override 500   # test_loc_limit_override für Testcode
$WF set-affected-files src/auth.py src/login.py
$WF add-artifact test_output "docs/artifacts/feature/test-red.txt" "Test FAILED: assertion error" phase5_tdd_red
$WF mark-red "3 tests failed"
$WF mark-ui-red "UI test assertion"
$WF write-log success|partial|reverted   # Pflicht vor finish
$WF override-ambiguous "reason for proceeding"
$WF finish
$WF abandon --reason "Analyse-Vorlauf, Umsetzung in FEAT_002 abgeschlossen"
$WF retro-list | retro [<name>]   # Slash-Command: /90-retro
python3 ${_H}/qa_gate.py --run [--checklist <dialog.md>]   # Testlauf, setzt Adversary-Verdict (Hintergrund: "QA Gate")
```

`start` mit Issue-Nummer registriert die Sitzung am Issue (#461); ist dort eine andere registriert, bricht `start` ab und
nennt Sitzung, Ort, Beginn. `workflow.py claim status` (Übersicht), `workflow.py claim nachholen` (nach Offline-Start),
`workflow.py start "feature-name" --uebernehmen` (bewusste Übernahme).

`abandon` für Workflows OHNE Prüfgegenstand (vor phase8); NICHT den workflow_type umklassifizieren,
um das Gate loszuwerden. Die Begründung ist Pflicht.

### Endzustand der Fußzeile (#550)

`$WF endstate [#N|name]` gibt die Schlusszeile aus (`✅ Erledigt`, `⏳ Läuft noch` oder `❗ Du`);
`$WF waiting "<text>"` bzw. `waiting --clear`.

### Auftragsliste (#551)

`$WF queue add <N...> [--autark] [--note "<Wortlaut>"]`, `queue` (bzw. `queue list`),
`queue done <N>`, `queue clear`, `queue claim` (verwaisten Auftrag übernehmen, #613). Ausgabe `QUEUE=`, `AUTARK=`,
`NEXT=`, bei offenem Auftrag `PROMPT=/00-intake #<NEXT>`.

### Übergabe an eine frische Sitzung (#667)

```bash
$WF handoff                 # Weg + Startauftrag
$WF handoff --start         # Herdr: Seitenleiste/Arbeitsbereich, sonst Tab/Split
$WF handoff --mark cloud    # Start vermerken (nach create_session)
$WF handoff --same --start  # #763: derselbe Workflow, Seitenleiste
```
Ausgabe `HANDOFF=cloud|herdr|inline|none`, `NEXT=`, Startauftrag zwischen `PROMPT_BEGIN`/`PROMPT_END`; `--start` meldet
`STARTED=yes|no|already`; schon vermerkter Start: `HANDOFF_DONE=<weg>` (#668, keine zweite Sitzung); `--mark` meldet
`MARKED=yes|no`, sonst `WARN=Vermerk fehlgeschlagen (<Typ>)`. Die neue Sitzung (Arbeitsbereich „#M Titel“, #743)
schließt den der Vorgängerin nach Übergabe (⏳).

## Versions-Marker (Pflicht)

Letzte Nachricht endet so (Gründe: `docs/befehle/fusszeile.md`):

❗ Du: `/<befehl> #<N>` — <ein Halbsatz, warum>
ℹ️ Status: Workflow `<name>` · Phase `<x>` von 8
<<<<<<< HEAD
⚙ /80-workflow · agent-os-openspec 4.90.1
=======
⚙ /80-workflow · agent-os-openspec 4.89.4
>>>>>>> 9b97f335 (fix: Selbst-Leeren – nach Abbruch geht die Arbeit weiter, Release 4.89.4 (Refs #1178))

Erste Zeile genau einmal, in einer Form: `✅ Erledigt: <was>. …` (abgeschlossen), `⏳ Läuft noch: <worauf gewartet wird>. …` (vorher `workflow.py waiting "…"`, danach `--clear`) oder `❗ Du: …` (PO ist dran, auch wenn du nur auf ihn wartest; dringend `‼️`). Genaue Zeile: `workflow.py endstate`.

Schritt/Phase = Stand AM ENDE dieser Nachricht: Hook-Hinweis („Nächster Pflicht-Schritt“), nach eigenem Phasenwechsel `workflow.py status`; ohne Hinweis keine Statuszeile. Vor `phase8_complete` ist der Schritt Pflicht (nie bei Bedarf/optional), Workflow nie fertig/abgeschlossen/erledigt. In frei formulierten Arbeitsstandsmeldungen steht er vor `/clear`- oder Kosten-Empfehlung (Übergabe-Blöcke oben bleiben unverändert). Platzhalter ersetzen; nach dem Übergabe-Block, ⚙-Zeile wörtlich zuletzt, auch wenn die übrigen Zeilen entfallen.
