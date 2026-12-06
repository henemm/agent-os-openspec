---
description: "Intake: Aufgaben-Klassifikation"
disable-model-invocation: false
---

# Intake: Aufgaben-Klassifikation

**Immer der erste Schritt** — vor jedem Feature-Workflow. Auch Bugs starten hier. Bestimmt den Track.

Hintergrund (Begründungen, Sonderfälle): `docs/befehle/00-intake.md` im Plugin-Ordner — nur bei Bedarf lesen.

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

| Kriterium | Low (0) | Medium (1) | High (2) |
|-----------|---------|------------|---------|
| **Scope** | 1–3 Dateien, ≤30 LoC | 4–8 Dateien, ≤100 LoC | Neue Architektur, neue Dateien |
| **Blast Radius** | Internes Utility, isoliert | Service-Schnittstelle | Infra, Auth, kritischer Pfad, Breaking Change |
| **Unsicherheit** | Bekanntes Pattern, vertrauter Code | Teilweise bekannt | Neue Technologie, unbekannter Bereich |

**Summe 0**: Fast Track (`feature-fast`) — Phasen 3→4→6→8
**Summe ≥ 1**: Voller Prozess (`feature`) — alle Phasen 1→8, Adversary: mindestens 2 Dialog-Runden bei hohem Risiko, eine Runde bei niedrigem Risiko
(Stufe aus der Dateiliste, im Zweifel hoch): `python3 ${_H}/adversary_dialog.py risk` (#342)

## Deine Aufgaben

### 1. Aufgabe verstehen

Aus ARGUMENTS oder letzter User-Nachricht; Scope unklar: kurz suchen.

### 1b. Session-Register und Issue-Kurzfassung

Mit Issue-Nummer(n): `python3 ${_H}/session_singleton_guard.py claim --issue <N>[,<M>...]`.
Dann `workflow.py issue-brief <N>`; ist `PROBLEM=` oder `ZIEL=` leer oder falsch: `workflow.py issue-brief <N> --problem "<was heute stört>" --ziel "<was danach gilt>"` (Alltagssprache).

### 1a. Mehr-Issue-Auftrag sichern (#551)

Mehrere Issues: vor dem ersten Workflow `workflow.py queue add <N...> [--autark] [--note "<Wortlaut>"] [--spur <name>]`.
`--autark` nur, wenn der PO „autark“ bzw. „melde dich nur, wenn …“ gesagt hat. `--spur <name>` (einzeln: `workflow.py spur <name>`)
bei genannter Spur oder erkennbarer Reihe (#591): `endstate` schlägt dann Issues mit Label `spur:<name>` vor; Epic und Meilenstein haben Vorrang. `ALTAUFTRAG=`: Hintergrund.

Autarker Auftrag (#622): keine Schritte, die eine menschliche Sperre (override) brauchen, wenn ein anderer Weg genügt; die wirksame Gate-Config nicht ändern (nur `next_suggestion` und `time_estimate` per Edit ohne override).

### 1c. Bugs: Vorprüfung vor dem Scoring

1. **Duplikatsuche:** `gh issue list --label "bug" --state open`, `gh issue list --search "<Stichwort>" --state open`.
2. **Fehler nachstellen**, Ursache mit `file:line` belegen (`/20-analyse` Step 2b).
3. Ursache bekannt und ≤3 Dateien → Unsicherheit **Low**; Ursache unklar → mindestens Medium.
4. **STOP** und nachfragen, wenn: Ursache unklar, nicht reproduzierbar, mehrere mögliche Ursachen, Fix > 5 Dateien.

### 2. Score präsentieren und Track vorschlagen

```
## Intake-Bewertung: [Aufgaben-Titel]

| Kriterium     | Score  | Begründung            |
|---------------|--------|-----------------------|
| Scope         | Low    | 2 Dateien, ~20 LoC    |
| Blast Radius  | Low    | Internes Utility      |
| Unsicherheit  | Low    | Bekanntes Pattern     |

Summe: 0 → **Fast Track** · Modell: **Sonnet**
```

Modell: Sonnet bei Fast Track und Summe 1–3, Opus bei Summe 4–6.
**Workflow-Name:** selbst aus dem Titel ableiten (z.B. `fix-862-col-labels`). Nie beim User erfragen.

### 2b. Autonomie prüfen (#472)

`$WF autonomy`:
- **`AUTONOMY=auto`** — Track ohne Rückfrage übernehmen: Bewertung als Info ausgeben und sofort mit `workflow.py start`
  (Step 3) starten, dann direkt weiter. Fast Track nur bei Summe 0 — im Zweifel höher bewerten. Die STOPs aus Step 1c
  (Ursache unklar …) bleiben, auch bei `AUTONOMY=auto`.
- **Sonst** — Track vorschlagen und auf die Bestätigung des Users warten.

Immer menschlich bleiben — auch bei `AUTONOMY=auto`: AMBIGUOUS-Verdict, zweites BROKEN bzw. Circuit Breaker, Override, Deploy, Stop-Lock.

### 3. Workflow starten (nach Bestätigung, bei `AUTONOMY=auto` sofort)

`--issue <N>` nur mit bekannter Nummer, `--score <S>` immer (0–6, #620). Registrierung am Issue (#461): bricht `start` ab
(`ABGEBROCHEN: An Issue #N arbeitet bereits eine andere Sitzung`), nicht weiterarbeiten, dem PO sagen, wer wo seit wann
arbeitet; `--uebernehmen` nur, wenn die andere nachweislich ruht oder der PO zustimmt.

```bash
$WF start [name] --type feature-fast --issue <N> --score <S>   # Fast Track
$WF start [name] --type feature --issue <N> --score <S>        # Voller Prozess
export OPENSPEC_ACTIVE_WORKFLOW=[name]
```

- Fast Track → `/30-write-spec` (Mini-Spec), nach "approved" `/50-implement`. Auto-Modus (#470): auch hier ein unabhängiges
  PO-Briefing (`/30-write-spec` Step 3b), `workflow.py set-briefing <pfad>`, `workflow.py auto-approve` (`AUTO_APPROVE=done` → `/50-implement`, `human` → "approved" vom PO).
- Summe 1–3 → `/10-context` (Context + Analyse in einem Durchgang); Summe 4–6 → `/10-context`, `/20-analyse`, `/30-write-spec`.

Direkt nach dem Start `workflow.py estimate`: bei `ESTIMATE=on` den Satz aus `LINE=` als letzte Zeile der Bewertung, bei `ESTIMATE=off` weglassen.

Beim Fast Track bleiben IMMER aktiv: Spec + User-Freigabe, Rebase-Gate, Secrets Guard, Stop-Lock.

## Versions-Marker (Pflicht)

Letzte Nachricht endet so (Gründe: `docs/befehle/fusszeile.md`):

❗ Du: `/<befehl> #<N>` — <ein Halbsatz, warum>
ℹ️ Status: Workflow `<name>` · Phase `<x>` von 8
⚙ /00-intake · agent-os-openspec 4.38.0

Erste Zeile genau einmal, in einer Form: `✅ Erledigt: <was>. …` (abgeschlossen), `⏳ Läuft noch: <worauf gewartet wird>. …` (vorher `workflow.py waiting "…"`, danach `--clear`) oder `❗ Du: …` (PO ist dran, auch wenn du nur auf ihn wartest; dringend `‼️`). Genaue Zeile: `workflow.py endstate`.

Schritt/Phase = Stand AM ENDE dieser Nachricht: Hook-Hinweis („Nächster Pflicht-Schritt“), nach eigenem Phasenwechsel `workflow.py status`; ohne Hinweis keine Statuszeile. Vor `phase8_complete` ist der Schritt Pflicht (nie bei Bedarf/optional), Workflow nie fertig/abgeschlossen/erledigt. In frei formulierten Arbeitsstandsmeldungen steht er vor `/clear`- oder Kosten-Empfehlung (Übergabe-Blöcke oben bleiben unverändert). Platzhalter ersetzen; nach dem Übergabe-Block, ⚙-Zeile wörtlich zuletzt, auch wenn die übrigen Zeilen entfallen.
