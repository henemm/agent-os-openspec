---
description: "Rolle Klären: Anforderung bis zur Freigabe"
disable-model-invocation: true
---
<!-- openspec-alias: do-not-treat-as-legacy-duplicate -->

# Rolle Klären: Anforderung bis zur Freigabe

Hintergrund (Ablauf der Rollen, kurzer Weg, Rückweg): `docs/befehle/rollen.md` im Plugin-Ordner, nur bei Bedarf lesen. Ergebnis dieser Rolle: eine freigegebene Anforderung.

## Setup

```bash
# Hook-Pfad: (1) CLAUDE_PLUGIN_ROOT (2) installed_plugins.json (3) .claude/hooks
_H="${CLAUDE_PLUGIN_ROOT:+${CLAUDE_PLUGIN_ROOT}/core/hooks}"
if [ -z "$_H" ]; then _p="$(python3 -c 'import json,os;d=json.load(open(os.path.expanduser("~/.claude/plugins/installed_plugins.json")));print(next((e["installPath"] for k,v in d.get("plugins",{}).items() if k.startswith("agent-os-openspec@") for e in [next((x for x in v if x.get("scope")=="user"),v[0])]),""))' 2>/dev/null)"; [ -n "$_p" ] && [ -d "$_p/core/hooks" ] && _H="$_p/core/hooks"; fi
_H="${_H:-.claude/hooks}"
WF="python3 ${_H}/workflow.py"
_S="${_H%/core/hooks}/scripts"; [ "$_H" = ".claude/hooks" ] && _S=".claude/scripts"
```

## Einstieg (`/klaeren #42`, optional `/klaeren #42 Auftraggeber <Terminal>`)

Läuft schon ein Workflow: `$WF resume <N>` (bei `/klaeren #42`: `workflow.py resume 42`), dann die Übergabe-Datei lesen. Arbeitsordner ist der Worktree des Workflows.

## Regeln der Rolle (gehen den Schlusszeilen der aufgerufenen Befehle vor)

- Starte nie die nächste Sitzung selbst: kein `handoff`, kein `model-switch --start`, keine Auftragskette, kein Befehl einer anderen Rolle.
- Am Ende Notizen nachziehen (`workflow.py note`, `note --offen`, `note --datei`); die Übergabe-Datei schreibt sich bei jedem Speichern des Stands selbst.
- Mit Auftraggeber: Ergebnis samt nächstem Rollenbefehl per `hc send` melden, danach als letzte Handlung die eigene Sitzung schließen (neue App `hc kill <eigenes Terminal>`, altes herdr `herdr pane close $HERDR_PANE_ID`).
- Ohne Auftraggeber: offen bleiben und den nächsten Befehl in der Schlusszeile nennen. Wartet die Sitzung auf den PO, schließt sie sich nicht.
- Meldungen per `hc send` enthalten keine Freigabe-, Anhalte- oder Override-Wörter, weil die Auftraggeberin sie als Nutzertext liest.

## Ablauf

1. Ohne Workflow: Einordnung nach den Regeln von `00-intake`. Kurzer Weg: Ergibt sie Direkt oder Fast Track, setze `ablauf` nicht und arbeite wie heute weiter, ohne Rollen.
2. Nur beim vollen Prozess: `$WF start --type feature "<name>" --issue <N>`, dann `$WF set-field ablauf rollen` (nur beim vollen Prozess). `workflow.py start` legt keinen Ticket-Zweig an: Steht die Sitzung auf `main`, `master`, dem Default-Branch oder detached `HEAD`, vor dem ersten Commit `git switch -c <workflow-name>` (wie `60-validate`), sonst sperrt später der Commit von Bauen.
3. `10-context`, bei Bedarf `20-analyse`, dann `30-write-spec` samt PO-Briefing.
4. Testangaben und betroffene Dateien eintragen: `workflow.py set-field test_command "<Befehl>"`, `workflow.py set-field test_env "<Umgebung>"`, betroffene Dateien wie in `30-write-spec`.
5. Vor der Freigabe-Frage: Notizen setzen, Kontext, Spec und Briefing committen. Erst danach die Freigabe zeigen. Nur diese Sitzung nennt das Freigabe-Wort; die Autonomie-Einstellung gilt wie heute (`auto-approve`).
6. Nach der Freigabe: keine Tests, kein Code. Mit Auftraggeber melden und schließen, ohne Auftraggeber `/bauen #<N>` als nächsten Befehl nennen.

## Versions-Marker (Pflicht)

Letzte Nachricht endet so (Gründe: `docs/befehle/fusszeile.md`):

❗ Du: `/<befehl> #<N>` — <ein Halbsatz, warum>
ℹ️ Status: Workflow `<name>` · Phase `<x>` von 8
<<<<<<< HEAD
⚙ /klaeren · agent-os-openspec 4.90.1
=======
⚙ /klaeren · agent-os-openspec 4.89.4
>>>>>>> 9b97f335 (fix: Selbst-Leeren – nach Abbruch geht die Arbeit weiter, Release 4.89.4 (Refs #1178))

Erste Zeile genau einmal, in einer Form: `✅ Erledigt: <was>. …` (abgeschlossen), `⏳ Läuft noch: <worauf gewartet wird>. …` (vorher `workflow.py waiting "…"`, danach `--clear`) oder `❗ Du: …` (PO ist dran, auch wenn du nur auf ihn wartest; dringend `‼️`). Genaue Zeile: `workflow.py endstate`.

Schritt/Phase = Stand AM ENDE dieser Nachricht: Hook-Hinweis („Nächster Pflicht-Schritt“), nach eigenem Phasenwechsel `workflow.py status`; ohne Hinweis keine Statuszeile. Vor `phase8_complete` ist der Schritt Pflicht (nie bei Bedarf/optional), Workflow nie fertig/abgeschlossen/erledigt. In frei formulierten Arbeitsstandsmeldungen steht er vor `/clear`- oder Kosten-Empfehlung (Übergabe-Blöcke oben bleiben unverändert). Platzhalter ersetzen; nach dem Übergabe-Block, ⚙-Zeile wörtlich zuletzt, auch wenn die übrigen Zeilen entfallen.
