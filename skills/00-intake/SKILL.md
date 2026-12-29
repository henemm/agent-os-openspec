---
description: "Intake: Aufgaben-Klassifikation"
disable-model-invocation: false
---

# Intake: Ticket aufnehmen

**Einstieg für jede Aufgabe**, auch für Bugs. Kein Track, keine Phasen, keine Freigabewörter (Epic #1709).

Hintergrund: `docs/befehle/00-intake.md` im Plugin.

## Setup

```bash
# Hook-Pfad: (1) CLAUDE_PLUGIN_ROOT (2) installed_plugins.json (3) .claude/hooks
_H="${CLAUDE_PLUGIN_ROOT:+${CLAUDE_PLUGIN_ROOT}/core/hooks}"
if [ -z "$_H" ]; then _p="$(python3 -c 'import json,os;d=json.load(open(os.path.expanduser("~/.claude/plugins/installed_plugins.json")));print(next((e["installPath"] for k,v in d.get("plugins",{}).items() if k.startswith("agent-os-openspec@") for e in [next((x for x in v if x.get("scope")=="user"),v[0])]),""))' 2>/dev/null)"; [ -n "$_p" ] && [ -d "$_p/core/hooks" ] && _H="$_p/core/hooks"; fi
_H="${_H:-.claude/hooks}"
WF="python3 ${_H}/workflow.py"
_S="${_H%/core/hooks}/scripts"; [ "$_H" = ".claude/hooks" ] && _S=".claude/scripts"
```

## Ablauf

1. **Verstehen.** Aufgabe aus ARGUMENTS oder letzter Nachricht; mit Issue-Nummer `gh issue view <N> --json title,body,labels,comments`, bei Epic-Zugehörigkeit auch das Epic lesen. Problem in zwei Sätzen festhalten. Nur lesen: `Explore`.
   Bei Bugs: Duplikat suchen (`gh issue list --search "<Stichwort>" --state open`), Fehler nachstellen, Ursache mit `Datei:Zeile` belegen, erst dann fixen.
2. **Belegtes nicht anfassen.** Laufende Sitzungen (`hc ls`, `ListAgents`) und offene Pull Requests des Projekts prüfen.
3. **Eintragen.** Mit Issue-Nummer: `python3 ${_H}/session_singleton_guard.py claim --issue <N>[,<M>...]`. Lehnt es ab, nicht weiterarbeiten und melden, wer wo seit wann daran arbeitet; `--uebernehmen` nur, wenn die andere Sitzung nachweislich ruht. Stand prüfen: `$WF claim status`.
4. **Eigene Arbeitskopie** (`EnterWorktree`) vom neuesten Hauptstand.
5. **Bauen und testen.** Tests für Logik und jede sichtbare Änderung zuerst rot, dann grün; Aufwand nach Risiko: Kleinkram ein gezielter Test plus betroffene Tests, Komplettlauf nur bei echtem Risiko (Daten, Sicherheit, Geld, schwer Umkehrbares).
6. **Benutzen.** Ergebnis so durchspielen, wie der PO es benutzt (App im Simulator, Seite im Browser, Dienst per Aufruf); Beleg ins Issue.
7. **Gegenprüfung bei echtem Risiko.** Frischer Teilagent `implementation-validator` vor dem Ausliefern.
8. **Ausliefern.** PR mit `Closes #<N>` über `python3 scripts/ship.py --merge` (wartet auf CI, führt zusammen); Release abwarten, Issue schließen, eigene Reste wegräumen.

## Grenzen

Höchstens 4–5 Dateien und ±250 Zeilen App-Code je Änderung; darüber aufteilen. Mehrere Issues: je Issue eine eigene Sitzung. Fragen nur zum Produkt, nie zur Umsetzung.

## Versions-Marker (Pflicht)

Letzte Nachricht endet so (Gründe: `docs/befehle/fusszeile.md`):

❗ Du: `/<befehl> #<N>` — <ein Halbsatz, warum>
ℹ️ Status: Workflow `<name>` · Phase `<x>` von 8
⚙ /00-intake · agent-os-openspec 4.133.0

Erste Zeile genau einmal, in einer Form: `✅ Erledigt: <was>. …` (abgeschlossen), `⏳ Läuft noch: <worauf gewartet wird>. …` (vorher `workflow.py waiting "…"`, danach `--clear`) oder `❗ Du: …` (PO ist dran, auch wenn du nur auf ihn wartest; dringend `‼️`). Genaue Zeile: `workflow.py endstate`.

Schritt/Phase = Stand AM ENDE dieser Nachricht: Hook-Hinweis („Nächster Pflicht-Schritt“), nach eigenem Phasenwechsel `workflow.py status`; ohne Hinweis keine Statuszeile. Vor `phase8_complete` ist der Schritt Pflicht (nie bei Bedarf/optional), Workflow nie fertig/abgeschlossen/erledigt. In frei formulierten Arbeitsstandsmeldungen steht er vor `/clear`- oder Kosten-Empfehlung (Übergabe-Blöcke oben bleiben unverändert). Platzhalter ersetzen; nach dem Übergabe-Block, ⚙-Zeile wörtlich zuletzt, auch wenn die übrigen Zeilen entfallen.
