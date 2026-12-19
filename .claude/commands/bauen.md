---
description: "Rolle Bauen: rote Tests, dann grüne Lösung"
disable-model-invocation: true
---
<!-- openspec-alias: do-not-treat-as-legacy-duplicate -->

# Rolle Bauen: rote Tests, dann grüne Lösung

Hintergrund (Ablauf der Rollen, Rückweg): `docs/befehle/rollen.md` im Plugin-Ordner, nur bei Bedarf lesen. Ergebnis dieser Rolle: rote Tests, dann eine grüne Lösung.

## Setup

```bash
# Hook-Pfad: (1) CLAUDE_PLUGIN_ROOT (2) installed_plugins.json (3) .claude/hooks
_H="${CLAUDE_PLUGIN_ROOT:+${CLAUDE_PLUGIN_ROOT}/core/hooks}"
if [ -z "$_H" ]; then _p="$(python3 -c 'import json,os;d=json.load(open(os.path.expanduser("~/.claude/plugins/installed_plugins.json")));print(next((e["installPath"] for k,v in d.get("plugins",{}).items() if k.startswith("agent-os-openspec@") for e in [next((x for x in v if x.get("scope")=="user"),v[0])]),""))' 2>/dev/null)"; [ -n "$_p" ] && [ -d "$_p/core/hooks" ] && _H="$_p/core/hooks"; fi
_H="${_H:-.claude/hooks}"
WF="python3 ${_H}/workflow.py"
_S="${_H%/core/hooks}/scripts"; [ "$_H" = ".claude/hooks" ] && _S=".claude/scripts"
```

## Einstieg (`/bauen #42`, optional `/bauen #42 Auftraggeber <Terminal>`)

`$WF resume <N>` (bei `/bauen #42`: `workflow.py resume 42`), dann die Übergabe-Datei lesen (Spec, Dateien, Testen, offene Punkte). Arbeitsordner ist der Worktree des Workflows.

## Regeln der Rolle (gehen den Schlusszeilen der aufgerufenen Befehle vor)

- Starte nie die nächste Sitzung selbst: kein `handoff`, kein `model-switch --start`, keine Auftragskette, kein Befehl einer anderen Rolle.
- Am Ende Notizen nachziehen (`workflow.py note`, `note --offen`, `note --datei`); die Übergabe-Datei schreibt sich bei jedem Speichern des Stands selbst.
- Mit Auftraggeber: Ergebnis samt nächstem Rollenbefehl per `hc send` melden, danach als letzte Handlung die eigene Sitzung schließen (neue App `hc kill <eigenes Terminal>`, altes herdr `herdr pane close $HERDR_PANE_ID`).
- Ohne Auftraggeber: offen bleiben und den nächsten Befehl in der Schlusszeile nennen. Wartet die Sitzung auf den PO, schließt sie sich nicht.
- Meldungen per `hc send` enthalten keine Freigabe-, Anhalte- oder Override-Wörter, weil die Auftraggeberin sie als Nutzertext liest.

## Ablauf

1. `40-tdd-red`, dann `50-implement` bis einschließlich Step 6.
2. Die GREEN-Freigabe mit `go` wird im Rollenablauf nicht erfragt (PO, 17.12.2026); `auto-green` darf wie heute greifen. Die unabhängige Prüfung folgt in eigener Sitzung.
3. Keine Versions-Erhöhung. CHANGELOG-Eintrag unter `[Unreleased]`.
4. Committen (`git commit` ohne vorangestelltes `cd`), dann `$WF phase phase6b_adversary`. Sperrt eine Sperre den Commit (etwa fehlender Lauf-Stempel bei `qa_gate.require_run`, kein Ticket-Zweig), nie umgehen: Änderungen uncommittet lassen, per `workflow.py note` festhalten, weiter mit `phase phase6b_adversary`; Prüfen committet nach VERIFIED.
5. Nach einem BROKEN der Prüfung: genau die Befunde aus der Übergabe beheben, nicht committen (die Sperre erlaubt es nicht, sie wird nicht umgangen), dann `workflow.py phase phase6b_adversary`.
6. Nächster Befehl: `/pruefen #<N>`. Mit Auftraggeber melden und schließen, ohne Auftraggeber ihn in der Schlusszeile nennen.

## Versions-Marker (Pflicht)

Letzte Nachricht endet so (Gründe: `docs/befehle/fusszeile.md`):

❗ Du: `/<befehl> #<N>` — <ein Halbsatz, warum>
ℹ️ Status: Workflow `<name>` · Phase `<x>` von 8
<<<<<<< HEAD
⚙ /bauen · agent-os-openspec 4.90.1
=======
⚙ /bauen · agent-os-openspec 4.89.4
>>>>>>> 9b97f335 (fix: Selbst-Leeren – nach Abbruch geht die Arbeit weiter, Release 4.89.4 (Refs #1178))

Erste Zeile genau einmal, in einer Form: `✅ Erledigt: <was>. …` (abgeschlossen), `⏳ Läuft noch: <worauf gewartet wird>. …` (vorher `workflow.py waiting "…"`, danach `--clear`) oder `❗ Du: …` (PO ist dran, auch wenn du nur auf ihn wartest; dringend `‼️`). Genaue Zeile: `workflow.py endstate`.

Schritt/Phase = Stand AM ENDE dieser Nachricht: Hook-Hinweis („Nächster Pflicht-Schritt“), nach eigenem Phasenwechsel `workflow.py status`; ohne Hinweis keine Statuszeile. Vor `phase8_complete` ist der Schritt Pflicht (nie bei Bedarf/optional), Workflow nie fertig/abgeschlossen/erledigt. In frei formulierten Arbeitsstandsmeldungen steht er vor `/clear`- oder Kosten-Empfehlung (Übergabe-Blöcke oben bleiben unverändert). Platzhalter ersetzen; nach dem Übergabe-Block, ⚙-Zeile wörtlich zuletzt, auch wenn die übrigen Zeilen entfallen.
