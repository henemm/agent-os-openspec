---
description: "Write a specification for the current feature or bug fix"
disable-model-invocation: false
---

# Phase 3: Write Specification

Hintergrund (Begründungen, Sonderfälle): `docs/befehle/30-write-spec.md` im Plugin-Ordner — nur bei Bedarf lesen.

## Setup

```bash
# Hook-Pfad: (1) CLAUDE_PLUGIN_ROOT (2) installed_plugins.json (3) .claude/hooks
_H="${CLAUDE_PLUGIN_ROOT:+${CLAUDE_PLUGIN_ROOT}/core/hooks}"
if [ -z "$_H" ]; then _p="$(python3 -c 'import json,os;d=json.load(open(os.path.expanduser("~/.claude/plugins/installed_plugins.json")));print(next((e["installPath"] for k,v in d.get("plugins",{}).items() if k.startswith("agent-os-openspec@") for e in [next((x for x in v if x.get("scope")=="user"),v[0])]),""))' 2>/dev/null)"; [ -n "$_p" ] && [ -d "$_p/core/hooks" ] && _H="$_p/core/hooks"; fi
_H="${_H:-.claude/hooks}"
WF="python3 ${_H}/workflow.py"
_S="${_H%/core/hooks}/scripts"; [ "$_H" = ".claude/hooks" ] && _S=".claude/scripts"
```

## Step 0: Workflow-State auflösen

Mit Issue-Nummer (`/30-write-spec #42`, nach `/clear`): `$WF resume 42` (`export` reicht NICHT), Stand in 2 Sätzen. Ohne Issue: `workflow.py status`.

## Fast Track (workflow_type == feature-fast)

**Kein Sonnet-Agent, kein Haiku-Validator**: Mini-Spec im Hauptkontext in `docs/specs/fast/[name].md` (Vorlage:
`docs/befehle/00-intake.md`; Pflicht: `## Acceptance Criteria` mit `- **AC-N:**`-Einträgen
≥30 Zeichen, sonst sperrt das Edit-Gate), `workflow.py set-field spec_file <pfad>`, „approved“ abwarten, dann `/50-implement`. **Kein PO-Briefing**, außer bei `po_briefing_gate.skip_fast_track: false` oder Auto-Modus (dann Step 3b).

AC erst nach Deploy belegbar: Label `(nachgelagert)`, Beleg per `workflow.py nachweis`.

## Your Tasks

### Step 1: Vorbereitung

Lies `docs/context/[workflow-name].md` und `docs/specs/_template.md`. **Autarker Auftrag (#622):** Bei `AUTARK=on`
(`workflow.py queue`) keine Schritte, die eine menschliche Sperre (override) brauchen, wenn ein anderer Weg genügt;
keine Änderung an der wirksamen Gate-Config (nur `next_suggestion` und `time_estimate` per Edit ohne override). Hinweis an den spec-writer.

Hängende Subagenten: `TaskList`, `TaskStop`, neu starten. Nur-Lese-Recherche: `Explore`, nie `general-purpose` (#834).

### Agent-Typen und Fallback (#577)

Start **ohne `model`**. Fehlt ein Typ:
- spec-writer → `agent-os-openspec:spec-writer`, sonst `Agent(subagent_type="general-purpose", model="sonnet", prompt="Lies zuerst .claude/agents/spec-writer.md und folge ihr. …")`
- po-briefer → `agent-os-openspec:po-briefer`, sonst `Agent(subagent_type="general-purpose", model="sonnet", prompt="Lies zuerst .claude/agents/po-briefer.md und folge ihr. …")`

### Step 2: Spec erstellen

`Agent(subagent_type="spec-writer", description="Spec schreiben", run_in_background=true, prompt="feature_name, analysis_summary, affected_files, dependencies, workflow_name: [aus Phase 2]. Spec in docs/specs/[category]/[entity].md.")`

### Step 3: Spec prüfen (ohne Agent, #803; bis ok)

`$WF spec-check docs/specs/[category]/[entity].md` → `SPEC_CHECK=ok`: weiter. `SPEC_CHECK=fail`:
die Befund-Zeilen (`- …`) in der Spec beheben (spec-writer per SendMessage oder direkt), erneut prüfen bis `ok`.
Dieselbe Regel wie Freigabe- und CI-Spec-Gate; einziger unabhängiger Spec-Leser bleibt der po-briefer.

### Step 3b: PO-Briefing (po-briefer) — PFLICHT vor der Freigabe

`Agent(subagent_type="po-briefer", description="PO-Briefing schreiben", run_in_background=true, prompt="Spec: docs/specs/[category]/[entity].md; Ursprungsanfrage: Issue #[N]: [Titel + Text]; Workflow: [workflow-name]. Schreibe docs/briefings/[workflow-name].md.")`
Dann registrieren (sonst blockiert das Gate): `$WF set-briefing docs/briefings/[workflow-name].md`.
**Spec danach geändert → Briefing ungültig**, Step 3b wiederholen; nach einem Rücksprung ebenso (#647).

### Step 4: State und Auto-Freigabe (#470)

`$WF set-field spec_file "docs/specs/[category]/[entity].md"`, `$WF phase phase3_spec`, dann `$WF auto-approve`:
- **`AUTO_APPROVE=done`** — Briefing wörtlich als Info, „automatisch freigegeben (Ampel grün)", **ohne** ❗Du-Zeile; weiter mit dem Phasenende unten.
- **`AUTO_APPROVE=human`** — Ampel grün (jeder Modus): den PO nicht um `approved` bitten (#1348, #1497), `REASON` beheben, `auto-approve` wiederholen. Nur bei roter/gelber Ampel oder offener Freigabe-Frage die Freigabe-Ausgabe unten.

## Next Step

### Freigabe-Ausgabe an den User (bei `AUTO_APPROVE=human`)

**Keine eigene Zusammenfassung.** Das Briefing wörtlich ab `## Was gebaut wird` (samt `## Sichtbare Änderung`); optional je widersprochener *Kritischer Anmerkung* eine Zeile `Meine Einschätzung: …` (max. 3); als letzte beiden Zeilen:

---
[Kurzfassung ab '## Was gebaut wird' WÖRTLICH]

❗ Du: `approved` — Freigabe von: <die Sache in einem Satz, nie „so“/„das“>
⚙ PO-Briefing unabhängig erstellt · agent-os-openspec 4.127.11

---

## After Approval

Nach "approved" (State `phase4_approved`) bzw. `AUTO_APPROVE=done`:
**Zusammenfassung schärfen (#1283):** die vier Teile aus Spec und PO-Briefing schärfen, `python3 ${_H}/ticket_zusammenfassung.py write <N> --ziel … --warum … --aendert … --nicht-dabei …` ersetzt den Block (nie doppelt, übriger Text bleibt); `offline` hält nichts an.
**Phasenende:** `$WF chain 40-tdd-red` → erste Zeile von `workflow.py chain`: `CHAIN=call` oder `wait`: Rufe den Skill `40-tdd-red` jetzt sofort selbst auf ("approved" ist die Entscheidung); `stop`: Turn mit Übergabe und ❗ Du: `/40-tdd-red #<N>` beenden; `handoff`: Turn mit ⏳-Zeile beenden (nie ✅).

**IMPORTANT:**
- Do NOT implement until approved; nichts zu bauen: `workflow.py no-build --reason "…"`, dann `/99-reset`
- Die Spec-Freigabe nie per Auswahldialog (`AskUserQuestion`) erfragen, sondern immer mit der ❗Du-Zeile `approved`: der `phase_listener` sieht nur getippte Nachrichten, eine im Dialog geklickte Freigabe wirkt nicht. Schon im Dialog freigegeben: in genau einer Zeile um das Stichwort bitten (#183, #485)
