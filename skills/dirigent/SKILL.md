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

`dirigent.py run` führt je Auftrag eine Runde von `dirigent.py plan` aus (Start per Fernstart, Schließen, Meldungen ins Protokoll `dirigent.log`); Sperre gegen Doppelläufe, Exit 1 bei gescheiterter Aktion. Server-Cron alle 2 Minuten: `henemm-infra/scripts/dirigent-takt.sh` (Checkout `origin/main`, ein `run`, Heartbeat nur bei Erfolg).

Störungen (#897): `fehler`, `melden_haenger`, unbekannte Aktionen → je Störung genau eine Fragesitzung (Sonnet) mit Issue, Beleg und erwarteter Entscheidung; Ablage `stoerungen.json`. Wartende Sitzungen in `wartet.json` (`OPENSPEC_DIRIGENT_WARTET` an die Seitenleiste). Fragesitzungen schließt der Dienst (#917), sobald die Störung behoben ist oder sie 30 Min idle/done stehen; letzte Ausgabe als Kommentar ins Issue. Sie belegen keinen Platz.

Abnahme (#915): Geschlossenes Issue → Vorprüfung (PR, Release, DoD), dann Sitzung `Abnahme #n` (Opus); `Abnahme: erreicht`/`nicht erreicht` entscheidet, beim zweiten Mal Status `po` (`dirigent.py abnahme neu <repo>#<n>`). Ablage `abnahmen.json`.

Epic-Abnahme (#916): Alle Teile fertig → Sitzung `Epic-Abnahme #n`; `erreicht` (Status `abschluss`), `nicht erreicht` (neue Teile, neue Runde) oder `… bis <ISO-Zeit>`; nach 3 Runden ohne Erfolg der PO (`abnahme neu`). Ablage `epic_abnahmen.json`. Gleiche Aktion zu oft → Störung `wiederholung`.

Abschluss (#919): Danach Sitzung `Abschluss Epic #n` (Opus, Rechner des Dienstes): Bericht und Vorführung als `Epic-Abschluss: vorgestellt` + `Für den PO:`; der Dienst schließt das Epic und meldet den Satz. `bestätigt` → Sitzung zu; `Einwände` → Epic wieder offen. Ohne Bericht Störung `abschluss_ohne_bericht`. Nachträglich: `dirigent.py abschluss <repo>#<Epic>`.

Anstoßen (#913): Idle-Sitzung ohne `wartet`, nicht `blocked`: nach 5 Min einmal `next`, nach 5 weiteren `melden_haenger`.

PO und Stillstand (#943): Abnahme- oder Epic-Fall `po` → genau eine Fragesitzung (Sonnet), die technische Ursachen selbst klärt und dem PO den Rest in Alltagssprache mit Empfehlung per AskUserQuestion vorlegt; nach Erledigung und Ruhezustand zu. Offene Aufgaben ohne arbeitende, beim PO offene oder startende Sitzung seit 15 Min → Störung `stillstand` (eine Klärungssitzung). Vom Dienst geöffnete Bereiche ohne Claude-Agent schließt der nächste Takt (Protokoll `verwaist_schliessen`). Ablage `po.json`.

Verwaiste Registrierungen (#966): Schließt der Dienst eine Sitzung oder öffnet die Abnahme ein Issue wieder, merkt er `<repo>#<n>` in `registrierung.json` vor (24 h). Der nächste Lauf gibt vor der Planung die aktiven, vorher angelegten `Erreichbar: herdr`-Einträge des Eigentümers frei, aber nicht bei lebender Sitzung, frischem Start, nicht erreichbarem festem Rechner oder unlesbarer `herdr machine list`. Protokoll `registrierung_freigeben`.

## Ortsregel

Plätze nur auf erlaubten Rechnern laut `PROJEKTE` in `henemm-infra/scripts/sitzung-starten.sh` (#888); Label `ort:imac` am Issue erlaubt den iMac.

## Rechner und Auslastung (#963)

Plätze, SSH-Name, `mobil` und optional `ordner` (Repo → Pfad) je Rechner aus `henemm-infra/scripts/rechner.json`; fehlt oder unlesbar → iMac 5, Server 2, MacBook Pro 4, MacBook Air 0. Mit `ordner` laufen dort nur die eingetragenen Repos, im eingetragenen Pfad. Bekannt sind die eingeschalteten Einträge von `herdr machine list` (sonst `config.yaml`); unbekannte und mobile, ausgeschaltete Rechner bekommen keine Plätze und gelten nicht als Ausfall. Je Lauf einmal `lage.py --kapazitaet`: kritischer Speicherdruck oder Load ≥ Kerne → dort kein neuer Start (laufende bleiben); scheitert die Messung, Protokollzeile `kapazitaet` und keine Sperre.

## Altweg (Sitzung ohne Dienst)

Bleibt als Migrationspfad: `hook_utils.dirigent_uebernehmen(None, '<Repo>', <Epic>, {'iMac': 5, 'Server': 2, 'MacBook Pro': 4, 'MacBook Air': 0})` (`False`: anderer Dirigent aktiv), dann `dirigent.py plan` und die Aktionen selbst ausführen (`starten` per `herdr_bridge.start_session(..., handoff=False)`, `schliessen` per `workflow.py handoff --close-prev <pane> --fertig`), `dirigent.py ausfall` für Rechner-Ausfall. Altweg: `dirigent.py warten` im Hintergrund weckt bei Änderung.

## Grenzen

`dirigent.py plan` handelt nie selbst; ausgeführt wird von `dirigent.py run` (oder im Altweg von der Sitzung). Ein Dirigent je Epic. Telegram nur bei Rechner-Ausfall, entprellt.

## Versions-Marker (Pflicht)

Letzte Nachricht endet so (Gründe: `docs/befehle/fusszeile.md`):

❗ Du: `/<befehl> #<N>` — <ein Halbsatz, warum>
ℹ️ Status: Workflow `<name>` · Phase `<x>` von 8
⚙ /dirigent · agent-os-openspec 4.48.76

Erste Zeile genau einmal, in einer Form: `✅ Erledigt: <was>. …` (abgeschlossen), `⏳ Läuft noch: <worauf gewartet wird>. …` (vorher `workflow.py waiting "…"`, danach `--clear`) oder `❗ Du: …` (PO ist dran, auch wenn du nur auf ihn wartest; dringend `‼️`). Genaue Zeile: `workflow.py endstate`.

Schritt/Phase = Stand AM ENDE dieser Nachricht: Hook-Hinweis („Nächster Pflicht-Schritt“), nach eigenem Phasenwechsel `workflow.py status`; ohne Hinweis keine Statuszeile. Vor `phase8_complete` ist der Schritt Pflicht (nie bei Bedarf/optional), Workflow nie fertig/abgeschlossen/erledigt. In frei formulierten Arbeitsstandsmeldungen steht er vor `/clear`- oder Kosten-Empfehlung (Übergabe-Blöcke oben bleiben unverändert). Platzhalter ersetzen; nach dem Übergabe-Block, ⚙-Zeile wörtlich zuletzt, auch wenn die übrigen Zeilen entfallen.
