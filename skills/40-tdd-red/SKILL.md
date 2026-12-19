---
description: "Write failing tests (RED phase)"
disable-model-invocation: false
---

# Phase 5: TDD RED - Write Failing Tests

Hintergrund (Begründungen, Sonderfälle): `docs/befehle/40-tdd-red.md` im Plugin-Ordner — nur bei Bedarf lesen.

Tests vor der Implementierung; sie MÜSSEN scheitern.

## Setup

```bash
# Hook-Pfad: (1) CLAUDE_PLUGIN_ROOT (2) installed_plugins.json (3) .claude/hooks
_H="${CLAUDE_PLUGIN_ROOT:+${CLAUDE_PLUGIN_ROOT}/core/hooks}"
if [ -z "$_H" ]; then _p="$(python3 -c 'import json,os;d=json.load(open(os.path.expanduser("~/.claude/plugins/installed_plugins.json")));print(next((e["installPath"] for k,v in d.get("plugins",{}).items() if k.startswith("agent-os-openspec@") for e in [next((x for x in v if x.get("scope")=="user"),v[0])]),""))' 2>/dev/null)"; [ -n "$_p" ] && [ -d "$_p/core/hooks" ] && _H="$_p/core/hooks"; fi
_H="${_H:-.claude/hooks}"
WF="python3 ${_H}/workflow.py"
_S="${_H%/core/hooks}/scripts"; [ "$_H" = ".claude/hooks" ] && _S=".claude/scripts"
```

## Step 0: Workflow-State auflösen (ZUERST)

Mit Issue-Nummer (`/40-tdd-red #42`, typisch nach `/clear`): `$WF resume 42` (`export` reicht NICHT), Stand in 2 Sätzen. Ohne Issue-Argument reicht `workflow.py status`.

## Your Tasks

1. `$WF phase phase5_tdd_red`
2. Je Anforderung aus dem Test Plan ein Test (GIVEN/WHEN/THEN), der am fehlenden Feature scheitert. Tests schon grün? Kein Fake-RED: `workflow.py phase-skip phase5_tdd_red "<Grund>" --evidence <Log>`. Schreibt ein developer-agent die Tests, dessen Agent-ID für `/50-implement` festhalten (Fortsetzen per `SendMessage`, #808).
3. Ausführen, echtes Artefakt sichern: `pytest tests/ -q --no-header -rfE --tb=short > docs/artifacts/[workflow]/test-red-output.txt 2>&1`, in den Kontext nur `tail -n 30` davon (FAIL mit klarer Fehlermeldung; UI/API: echte Screenshots/Antworten).
4. Register Artifacts: `$WF add-artifact test_output "docs/artifacts/[workflow]/test-red-output.txt" "Test FAILED: [function] - assertion error line 42" phase5_tdd_red`
5. Gleich danach: `workflow.py mark-red "<kurzes Ergebnis, z. B. 3 tests failed>"`

## Next Step

Artefakte registriert, Spec + RED-Testdateien committed: `$WF phase phase6_implement`

### Ausgabe: Zusammenfassung (genau einmal, zuletzt)

---
✅ Phase 5 (TDD RED) abgeschlossen.

Workflow: `<name>` · Issue: **#<N>** · jetzt: `phase6_implement`

**Was wurde gemacht:** Die Qualitätsprüfungen (Tests) sind aufgesetzt und schlagen wie geplant fehl, denn die Funktion ist noch nicht gebaut. Wir messen zuerst, dann bauen wir.

---

**Phasenende:** `$WF chain 50-implement` → erste Zeile von `workflow.py chain`: `CHAIN=call` oder `wait`: Rufe den Skill `50-implement` jetzt sofort selbst auf (jeder Autonomie-Modus, #472); `stop`: Turn mit Übergabe und ❗ Du: `/50-implement #<N>` beenden; `handoff`: Turn mit ⏳-Zeile beenden (nie ✅).

Immer menschlich bleiben — auch bei `AUTONOMY=auto`: AMBIGUOUS-Verdict, zweites BROKEN bzw. Circuit Breaker, Override, Deploy, Stop-Lock.

## Common Mistakes

Grüne Tests, alles gemockt, Platzhalter-Artefakte, Sprung zur Implementierung (Hook blockt).

## Versions-Marker (Pflicht)

Letzte Nachricht endet so (Gründe: `docs/befehle/fusszeile.md`):

❗ Du: `/<befehl> #<N>` — <ein Halbsatz, warum>
ℹ️ Status: Workflow `<name>` · Phase `<x>` von 8
<<<<<<< HEAD
⚙ /40-tdd-red · agent-os-openspec 4.90.0
=======
⚙ /40-tdd-red · agent-os-openspec 4.89.4
>>>>>>> 9b97f335 (fix: Selbst-Leeren – nach Abbruch geht die Arbeit weiter, Release 4.89.4 (Refs #1178))

Erste Zeile genau einmal, in einer Form: `✅ Erledigt: <was>. …` (abgeschlossen), `⏳ Läuft noch: <worauf gewartet wird>. …` (vorher `workflow.py waiting "…"`, danach `--clear`) oder `❗ Du: …` (PO ist dran, auch wenn du nur auf ihn wartest; dringend `‼️`). Genaue Zeile: `workflow.py endstate`.

Schritt/Phase = Stand AM ENDE dieser Nachricht: Hook-Hinweis („Nächster Pflicht-Schritt“), nach eigenem Phasenwechsel `workflow.py status`; ohne Hinweis keine Statuszeile. Vor `phase8_complete` ist der Schritt Pflicht (nie bei Bedarf/optional), Workflow nie fertig/abgeschlossen/erledigt. In frei formulierten Arbeitsstandsmeldungen steht er vor `/clear`- oder Kosten-Empfehlung (Übergabe-Blöcke oben bleiben unverändert). Platzhalter ersetzen; nach dem Übergabe-Block, ⚙-Zeile wörtlich zuletzt, auch wenn die übrigen Zeilen entfallen.
