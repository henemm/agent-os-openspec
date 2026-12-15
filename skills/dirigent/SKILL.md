---
description: "Dirigent eines Epics: Rechner auslasten, Fertiges schließen, Wartestellen melden"
disable-model-invocation: true
---

# Dirigent

`/dirigent <Repo> #<Epic>` (#881, #896): registriert den Auftrag im Dirigent-Dienst und zeigt den Stand. Die Sitzung startet keine Schleife; die Runden fährt der Dienst.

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

1. `python3 ${_H}/dirigent.py auftrag add <Repo> #<Epic>` (Kette: `#<N> [<Repo>]#<M> …`).
2. Stand zeigen: `dirigent.py auftrag list` und die letzten Zeilen von `dirigent.log` (in `$OPENSPEC_DIRIGENT_DIR`, Standard `~/.openspec/dirigent/`).
3. Seitenleiste einmal: `unteraufgaben-seitenleiste.sh --epic <Epic>` (henemm-infra). Dann fertig.

Beenden: `dirigent.py auftrag remove <Schlüssel>`.

## Dienst (#895, #896)

`dirigent.py run` führt je Auftrag eine Runde von `dirigent.py plan` aus (Start über den Fernstart-Weg, Schließen des Arbeitsbereichs, Meldungen nur ins Protokoll `dirigent.log`); Sperre gegen Doppelläufe, Exit 1 bei gescheiterter Aktion. Der Server-Cron ruft alle 2 Minuten `henemm-infra/scripts/dirigent-takt.sh` auf: eigener Checkout auf `origin/main`, ein `run`, Heartbeat nur bei Erfolg.

Unklare Fälle (#897): `fehler`, `melden_haenger` und unbekannte Aktionen werden zu Störungen; je Störung startet der Dienst genau eine Fragesitzung (Sonnet, bevorzugt iMac) mit Issue, Beleg und erwarteter Entscheidung. Ablage `stoerungen.json` (Eintrag fällt weg, sobald die Störung nicht mehr vorkommt; gescheiterter Start wird im nächsten Lauf wiederholt). Wartende Sitzungen stehen in `wartet.json`, der Pfad geht in `OPENSPEC_DIRIGENT_WARTET` an das Seitenleisten-Skript.

Fragesitzungen schließt der Dienst selbst (#917): Er merkt sich ihre Pane in `stoerungen.json` und schließt sie, sobald die Störung behoben ist oder die Pane 30 Minuten durchgehend idle/done steht (nie bei `working`/`blocked`); vorher geht die letzte Ausgabe als Kommentar ins Issue der Störung. Offene Fragesitzungen belegen keinen Umsetzungsplatz; nach dem Schließen startet für dieselbe Störung keine zweite. Gescheitertes Schließen: Protokoll `fragesitzung_schliessen`, Exit 1, erneuter Versuch im nächsten Lauf.

Abnahme (#915): Ein offen gesehenes, nun geschlossenes Issue bekommt nach einer Vorprüfung (PR, Release, DoD) eine Abnahmesitzung (`Abnahme #n`, Opus, max. 2). Ihr Kommentar `Abnahme: erreicht`/`nicht erreicht` entscheidet: Nachfolger starten erst nach `erreicht`; nicht erreicht öffnet das Issue, beim zweiten Mal Status `po` (frei per `dirigent.py abnahme neu <repo>#<n>`). Ablage `abnahmen.json`.

Epic-Abnahme (#916): Epic offen, alle Teile fertig → eine Sitzung `Epic-Abnahme #n` (Opus); Kommentar `Epic-Abnahme: erreicht` (Status `abschluss`, Epic bleibt offen, siehe Abschluss), `nicht erreicht` (neue Teile, dann neue Runde) oder `… bis <ISO-Zeit>`. Nach 3 Runden ohne Erfolg entscheidet der PO (`abnahme neu`). Ablage `epic_abnahmen.json`. Gleiche Aktion zu oft (`starten` 3, sonst 10 je 60 Min) → Störung `wiederholung`.

Abschluss (#919): Nach `erreicht` startet genau eine Sitzung `Abschluss Epic #n` (Opus, Rechner des Dienstes, kein Platz). Sie schreibt `Epic-Abschluss: vorgestellt` + `Für den PO:` (Bericht in Alltagssprache, Vorführung) und fragt den PO; der Dienst schließt dann das Epic und meldet den Satz. `bestätigt` → Sitzung zu, `Einwände` (neue Teile) → Epic wieder offen, neue Runde. Ohne Antwort: zu nach 30 Min idle (war beim PO) bzw. 7 Tagen; ohne Bericht Störung `abschluss_ohne_bericht`. Leiste zeigt `Abschluss #n`. Nachträglich: `dirigent.py abschluss <repo>#<Epic>`.

Anstoßen (#913): Idle-Sitzung ohne `wartet` und nicht `blocked`: nach 5 Min sendet der Dienst `next` einmal; nach 5 weiteren Min `melden_haenger`.

## Ortsregel

Plätze nur auf erlaubten Rechnern laut `PROJEKTE` in `henemm-infra/scripts/sitzung-starten.sh` (#888); Label `ort:imac` am Issue erlaubt den iMac.

## Altweg (Sitzung ohne Dienst)

Bleibt als Migrationspfad: `hook_utils.dirigent_uebernehmen(None, '<Repo>', <Epic>, {'iMac': 5, 'Server': 2, 'MacBook Pro': 4, 'MacBook Air': 0})` (`False`: anderer Dirigent aktiv), dann `dirigent.py plan` und die Aktionen selbst ausführen (`starten` per `herdr_bridge.start_session(..., handoff=False)`, `schliessen` per `workflow.py handoff --close-prev <pane> --fertig`), `dirigent.py ausfall` für Rechner-Ausfall. Altweg: `dirigent.py warten` im Hintergrund weckt bei Änderung.

## Grenzen

`dirigent.py plan` handelt nie selbst; ausgeführt wird von `dirigent.py run` (oder im Altweg von der Sitzung). Ein Dirigent je Epic. Telegram nur bei Rechner-Ausfall, entprellt.

## Versions-Marker (Pflicht)

Letzte Nachricht endet so (Gründe: `docs/befehle/fusszeile.md`):

❗ Du: `/<befehl> #<N>` — <ein Halbsatz, warum>
ℹ️ Status: Workflow `<name>` · Phase `<x>` von 8
⚙ /dirigent · agent-os-openspec 4.48.62

Erste Zeile genau einmal, in einer Form: `✅ Erledigt: <was>. …` (abgeschlossen), `⏳ Läuft noch: <worauf gewartet wird>. …` (vorher `workflow.py waiting "…"`, danach `--clear`) oder `❗ Du: …` (PO ist dran, auch wenn du nur auf ihn wartest; dringend `‼️`). Genaue Zeile: `workflow.py endstate`.

Schritt/Phase = Stand AM ENDE dieser Nachricht: Hook-Hinweis („Nächster Pflicht-Schritt“), nach eigenem Phasenwechsel `workflow.py status`; ohne Hinweis keine Statuszeile. Vor `phase8_complete` ist der Schritt Pflicht (nie bei Bedarf/optional), Workflow nie fertig/abgeschlossen/erledigt. In frei formulierten Arbeitsstandsmeldungen steht er vor `/clear`- oder Kosten-Empfehlung (Übergabe-Blöcke oben bleiben unverändert). Platzhalter ersetzen; nach dem Übergabe-Block, ⚙-Zeile wörtlich zuletzt, auch wenn die übrigen Zeilen entfallen.
