---
description: "Intake: Aufgaben-Klassifikation"
disable-model-invocation: false
---

# Intake: Aufgaben-Klassifikation

**Immer der erste Schritt**, auch für Bugs. Bestimmt den Track.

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

## Scoring

Zuerst `$WF process-mode`: bei `INTAKE_RULE=score` alte Regel (Fast Track nur bei Summe 0, sonst voll), sonst Risikofragen:

| Risikofrage | Ja, wenn … | z. B. voll | z. B. Fast Track |
|---|---|---|---|
| **Datenverlust** | löschen, überschreiben, migrieren | Migration | Log-Zeile |
| **Sicherheit** | Login, Rechte, Secrets, Gates, Netz | Gate-Logik, Login | Gate-Meldungstext |
| **Kundenwirkung** | Kunden sehen es, API bricht | Kunden-Mail | interne Doku |

Fast Track (`feature-fast`, 3→4→6→8), auch groß; voll (`feature`, 1→8, Runden `python3 ${_H}/adversary_dialog.py risk`) nur bei Risiko UND umfangreich (mehrere Module, neue Schnittstelle), im Zweifel Fast Track.
**Direkt** (`direct`, 6→8): kein Risiko, ≤1 Code-Datei oder nur Doku/Config, ~30 Zeilen, nichts in `core/hooks/`.
`workflow.py intake-rule --risiko keins|daten|sicherheit|kunden --umfang winzig|normal|gross` → Pflicht: Wahl plus `KRITERIUM=` als Satz ins Issue.

`--score`-Punkte (Zeitschätzung, Modell, Tiefe): Scope, Blast Radius, Unsicherheit je 0–2.

## Deine Aufgaben

### 1. Aufgabe verstehen

Aus ARGUMENTS oder letzter Nachricht; nur lesen: `Explore` (#834).

### 1b. Session-Register und Issue-Kurzfassung

Mit Issue-Nummer(n): `python3 ${_H}/session_singleton_guard.py claim --issue <N>[,<M>...]`.
Dann `workflow.py issue-brief <N>`; ist `PROBLEM=` oder `ZIEL=` leer oder falsch: `workflow.py issue-brief <N> --problem "<was heute stört>" --ziel "<was danach gilt>"` (Alltagssprache).

### 1e. Ticket-Zusammenfassung (#1283)

`python3 ${_H}/ticket_zusammenfassung.py read <N>`. Nur bei `ZUSAMMENFASSUNG=fehlt` die vier Teile in Alltagssprache aus dem Issue-Text schreiben: `ticket_zusammenfassung.py write <N> --ziel "…" --warum "…" --aendert "…" (1–3×) --nicht-dabei "…"`. Vorhandene nicht anfassen; `offline` hält nichts an.

### 1d. Nur Nachweis offen? (#994)

Mit Issue-Nummer: `workflow.py nachweis <N>`. `WEG=bau`: weiter wie bisher. `WEG=pruefen`: `BEFUND` lesen; nur Nachweise fehlen → `--nur-nachweis` anhängen, sonst weiter wie bisher.
`WEG=nachweis`: kein Track, kein `start`; die Nachweise aus `BEFUND` im echten Betrieb erbringen (Abbruch wie Step 3), Beleg per `gh issue comment <N>`, `workflow.py nachweis <N> --fertig`, `gh issue close <N>`. Fehlt doch Code oder Abbruch: erst `--fertig`, dann weiter wie bisher.

### 1a. Mehr-Issue-Auftrag sichern (#551)

Mehrere Issues: vor dem ersten Workflow `workflow.py queue add <N...> [--autark] [--note "<Wortlaut>"] [--spur <name>]`.
`--autark` nur, wenn der PO „autark“ bzw. „melde dich nur, wenn …“ gesagt hat. `--spur <name>` (einzeln: `workflow.py spur <name>`)
bei genannter Spur oder erkennbarer Reihe (#591): `endstate` schlägt dann Issues mit Label `spur:<name>` vor; Epic und Meilenstein haben Vorrang. `ALTAUFTRAG=`: Hintergrund.

Autarker Auftrag (#622): nichts, was override braucht, wenn es anders geht; wirksame Gate-Config nicht ändern (außer `next_suggestion`, `time_estimate`).

### 1c. Bugs: Vorprüfung vor dem Scoring

1. **Duplikatsuche:** `gh issue list --search "<Stichwort>" --state open`.
2. **Fehler nachstellen**, Ursache mit `file:line` belegen (`/20-analyse` Step 2b).
3. Ursache bekannt und ≤3 Dateien → Unsicherheit **Low**; Ursache unklar → mindestens Medium.
4. **STOP** und nachfragen bei: Ursache unklar, nicht reproduzierbar, mehreren möglichen Ursachen, Fix > 5 Dateien.

### 2. Score präsentieren und Track vorschlagen

```
## Intake-Bewertung: [Aufgaben-Titel]

Datenverlust: Nein — liest nur
Sicherheit: Nein — kein Gate betroffen
Kundenwirkung: Nein — intern

→ **Fast Track** · Summe 2 · Modell: **Sonnet**
```

Direkt: `→ **Direkt** — <Grund in einem Satz>`.
Modell: Sonnet; Opus nur im vollen Prozess bei Summe 4–6.
**Workflow-Name:** selbst aus dem Titel ableiten, nie erfragen.

### 2b. Autonomie prüfen (#472)

`$WF autonomy`:
- **`AUTONOMY=auto`** — Track ohne Rückfrage, Bewertung als Info, sofort `workflow.py start` (Step 3), weiter. STOPs aus Step 1c (Ursache unklar …) bleiben.
- **Sonst** — Track vorschlagen, auf Bestätigung des Users warten.

Immer menschlich, auch bei `AUTONOMY=auto`: AMBIGUOUS-Verdict, drittes BROKEN bzw. Circuit Breaker, Override, Deploy, Stop-Lock.

### 3. Workflow starten (nach Bestätigung, bei `AUTONOMY=auto` sofort)

`--issue <N>` nur mit bekannter Nummer, `--score <S>` immer (0–6). Registrierung (#461): bricht `start` ab (`ABGEBROCHEN: …`),
nicht weiterarbeiten, PO sagen, wer wo seit wann arbeitet; `--uebernehmen` nur mit PO-Okay; lehnt laufende Sitzung auf jedem Rechner ab.

```bash
$WF start [name] --type feature-fast --issue <N> --score <S>   # Fast Track
$WF start [name] --type feature --issue <N> --score <S> --begruendung "<Satz>"  # Voll
$WF start [name] --type direct --issue <N> --score <S>  # Direkt
export OPENSPEC_ACTIVE_WORKFLOW=[name]
```

- Fast Track → `/30-write-spec` (Mini-Spec), nach "approved" `/50-implement`. Auto-Modus (#470): unabhängiges PO-Briefing
  (`/30-write-spec` Step 3b), `workflow.py set-briefing <pfad>`, `workflow.py auto-approve` (`AUTO_APPROVE=done` → `/50-implement`, `human` → "approved").
- Direkt → ändern, `qa_gate.py --run`, `workflow.py phase phase8_complete`, ausliefern; zu groß: `workflow.py upgrade`.
- Voll: Summe ≤3 → `/10-context` (mit Analyse); 4–6 → `/10-context`, `/20-analyse`, `/30-write-spec`.

Nach dem Start `workflow.py estimate` (`ESTIMATE=on`: `LINE=` als Schlusszeile), dann `workflow.py model-switch --start`: `STARTED=yes` → mit `FOOTER=` enden; `SWITCH=hint` → `HINT=` dazu.

**Phasenende:** ohne `STARTED=yes`, nicht bei Direkt: `$WF chain 30-write-spec` (Fast Track) bzw. `$WF chain 10-context` (voll). Erste Zeile `CHAIN=call`: Folgeskill sofort selbst aufrufen; `wait`: PO abwarten; `stop`: Übergabe und ❗ Du: `/<Folgeskill> #<N>`; `handoff`: ⏳-Zeile (nur dann; nie ✅).

IMMER aktiv, Fast Track: Spec + Freigabe, Rebase-Gate, Secrets Guard, Stop-Lock; bei Direkt: Rebase-Gate, Secrets Guard, Testlauf-Stempel, Stop-Lock.

## Versions-Marker (Pflicht)

Letzte Nachricht endet so (Gründe: `docs/befehle/fusszeile.md`):

❗ Du: `/<befehl> #<N>` — <ein Halbsatz, warum>
ℹ️ Status: Workflow `<name>` · Phase `<x>` von 8
⚙ /00-intake · agent-os-openspec 4.114.15

Erste Zeile genau einmal, in einer Form: `✅ Erledigt: <was>. …` (abgeschlossen), `⏳ Läuft noch: <worauf gewartet wird>. …` (vorher `workflow.py waiting "…"`, danach `--clear`) oder `❗ Du: …` (PO ist dran, auch wenn du nur auf ihn wartest; dringend `‼️`). Genaue Zeile: `workflow.py endstate`.

Schritt/Phase = Stand AM ENDE dieser Nachricht: Hook-Hinweis („Nächster Pflicht-Schritt“), nach eigenem Phasenwechsel `workflow.py status`; ohne Hinweis keine Statuszeile. Vor `phase8_complete` ist der Schritt Pflicht (nie bei Bedarf/optional), Workflow nie fertig/abgeschlossen/erledigt. In frei formulierten Arbeitsstandsmeldungen steht er vor `/clear`- oder Kosten-Empfehlung (Übergabe-Blöcke oben bleiben unverändert). Platzhalter ersetzen; nach dem Übergabe-Block, ⚙-Zeile wörtlich zuletzt, auch wenn die übrigen Zeilen entfallen.
