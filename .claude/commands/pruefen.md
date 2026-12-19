---
description: "Rolle Prüfen: unabhängiges Urteil"
disable-model-invocation: true
---
<!-- openspec-alias: do-not-treat-as-legacy-duplicate -->

# Rolle Prüfen: unabhängiges Urteil mit Belegen

Hintergrund (Ablauf der Rollen, Rückweg): `docs/befehle/rollen.md` im Plugin-Ordner, nur bei Bedarf lesen. Ergebnis dieser Rolle: ein unabhängiges Urteil mit Belegen.

## Setup

```bash
# Hook-Pfad: (1) CLAUDE_PLUGIN_ROOT (2) installed_plugins.json (3) .claude/hooks
_H="${CLAUDE_PLUGIN_ROOT:+${CLAUDE_PLUGIN_ROOT}/core/hooks}"
if [ -z "$_H" ]; then _p="$(python3 -c 'import json,os;d=json.load(open(os.path.expanduser("~/.claude/plugins/installed_plugins.json")));print(next((e["installPath"] for k,v in d.get("plugins",{}).items() if k.startswith("agent-os-openspec@") for e in [next((x for x in v if x.get("scope")=="user"),v[0])]),""))' 2>/dev/null)"; [ -n "$_p" ] && [ -d "$_p/core/hooks" ] && _H="$_p/core/hooks"; fi
_H="${_H:-.claude/hooks}"
WF="python3 ${_H}/workflow.py"
_S="${_H%/core/hooks}/scripts"; [ "$_H" = ".claude/hooks" ] && _S=".claude/scripts"
```

## Einstieg (`/pruefen #42`, optional `/pruefen #42 Auftraggeber <Terminal>`)

`$WF resume <N>` (bei `/pruefen #42`: `workflow.py resume 42`); die Übergabe-Datei dient nur der Orientierung. Arbeitsordner ist der Worktree des Workflows.

## Regeln der Rolle (gehen den Schlusszeilen der aufgerufenen Befehle vor)

- Starte nie die nächste Sitzung selbst: kein `handoff`, kein `model-switch --start`, keine Auftragskette, kein Befehl einer anderen Rolle.
- Am Ende Notizen nachziehen (`workflow.py note`, `note --offen`, `note --datei`); die Übergabe-Datei schreibt sich bei jedem Speichern des Stands selbst.
- Mit Auftraggeber: Ergebnis samt nächstem Rollenbefehl per `hc send` melden, danach als letzte Handlung die eigene Sitzung schließen (neue App `hc kill <eigenes Terminal>`, altes herdr `herdr pane close $HERDR_PANE_ID`).
- Ohne Auftraggeber: offen bleiben und den nächsten Befehl in der Schlusszeile nennen. Wartet die Sitzung auf den PO, schließt sie sich nicht.
- Meldungen per `hc send` enthalten keine Freigabe-, Anhalte- oder Override-Wörter, weil die Auftraggeberin sie als Nutzertext liest.

## Ablauf

1. Ändert keinen Code und keine Tests. Maßstab sind Spec, Issue und der Stand des Arbeitsordners gegen den Merge-Basis-Stand, einschließlich nicht committeter und neuer Dateien.
2. `50-implement` ab Step 7; die Sitzung prüft selbst nach der Anleitung des Agenten `implementation-validator`. Verlangt eine Sperre den Teilagenten, wird er gestartet.
3. VERIFIED: `60-validate` Step 1 bis 4 bis `phase8_complete` (Step 1 holt bei `qa_gate.require_run` den Lauf `qa_gate.py --run` nach), danach committen, auch von Bauen uncommittet gelassene Änderungen.
4. Nicht bestanden: zuerst `$WF set-verdict BROKEN:<Grund> --source adversary` (auch vor einem `qa_gate.py`-Lauf, damit der Zähler stimmt), Befunde als `workflow.py note --offen` und in einer Datei mit `workflow.py note --datei`, dann `workflow.py phase phase6_implement`. Nächster Befehl: `/bauen #<N>`. Beim zweiten BROKEN entscheidet der PO wie heute, die Sitzung bleibt offen.
5. Hauptstand einholen und Versionsnummer gehören zum Ausliefern. Mit Auftraggeber liefert die Sitzung nicht selbst aus, sondern meldet „bereit zum Ausliefern“. Ohne Auftraggeber liefert sie nach den bestehenden Regeln von `60-validate` aus, startet dabei aber nie `70-deploy`, `handoff` oder eine Folgesitzung.

## Versions-Marker (Pflicht)

Letzte Nachricht endet so (Gründe: `docs/befehle/fusszeile.md`):

❗ Du: `/<befehl> #<N>` — <ein Halbsatz, warum>
ℹ️ Status: Workflow `<name>` · Phase `<x>` von 8
<<<<<<< HEAD
⚙ /pruefen · agent-os-openspec 4.90.1
=======
⚙ /pruefen · agent-os-openspec 4.89.4
>>>>>>> 9b97f335 (fix: Selbst-Leeren – nach Abbruch geht die Arbeit weiter, Release 4.89.4 (Refs #1178))

Erste Zeile genau einmal, in einer Form: `✅ Erledigt: <was>. …` (abgeschlossen), `⏳ Läuft noch: <worauf gewartet wird>. …` (vorher `workflow.py waiting "…"`, danach `--clear`) oder `❗ Du: …` (PO ist dran, auch wenn du nur auf ihn wartest; dringend `‼️`). Genaue Zeile: `workflow.py endstate`.

Schritt/Phase = Stand AM ENDE dieser Nachricht: Hook-Hinweis („Nächster Pflicht-Schritt“), nach eigenem Phasenwechsel `workflow.py status`; ohne Hinweis keine Statuszeile. Vor `phase8_complete` ist der Schritt Pflicht (nie bei Bedarf/optional), Workflow nie fertig/abgeschlossen/erledigt. In frei formulierten Arbeitsstandsmeldungen steht er vor `/clear`- oder Kosten-Empfehlung (Übergabe-Blöcke oben bleiben unverändert). Platzhalter ersetzen; nach dem Übergabe-Block, ⚙-Zeile wörtlich zuletzt, auch wenn die übrigen Zeilen entfallen.
