---
description: "Dirigent eines Epics: Rechner auslasten, Fertiges schließen, Wartestellen melden"
disable-model-invocation: true
---

# Dirigent

`/dirigent <Repo> #<Epic>` (#881, #896): registriert den Auftrag beim Dienst und zeigt den Stand.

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
2. Stand zeigen: `dirigent.py auftrag list` und das Ende von `dirigent.log` (in `$OPENSPEC_DIRIGENT_DIR`, Standard `~/.openspec/dirigent/`).
3. Seitenleiste einmal: `unteraufgaben-seitenleiste.sh --epic <Epic>` (henemm-infra).

Beenden: `dirigent.py auftrag remove <Schlüssel>`. Probe: `dirigent.py probe <Repo> '#<Epic>'`, nichts ausgeführt oder geändert.

## Dienst (#895, #896)

`dirigent.py run` führt je Auftrag eine Runde von `dirigent.py plan` aus (Fernstart, Schließen, Meldungen in `dirigent.log`); Sperre gegen Doppelläufe, Exit 1 bei Fehlschlag. Cron alle 2 Minuten: Plugin-`scripts/dirigent-takt.sh` (Checkout `origin/main`, ein `run`, Stempel/Heartbeat bei Erfolg).

Störungen (#897): `fehler`, `melden_haenger`, unbekannte Aktionen → je Störung genau eine Fragesitzung (Sonnet) mit Issue, Beleg und erwarteter Entscheidung; Ablage `stoerungen.json`. Wartende Sitzungen in `wartet.json` (`OPENSPEC_DIRIGENT_WARTET` an die Seitenleiste). Fragesitzungen schließt der Dienst (#917), sobald die Störung behoben ist oder sie 30 Min ohne offene Frage idle/done stehen; letzte Ausgabe als Kommentar ins Issue. Je Sitzung meldet nur ein Auftrag, zu dessen Aufgaben sie gehört (#968).

Abnahme (#915): Geschlossenes Issue → Vorprüfung (PR, Release, DoD), dann Sitzung `Abnahme #n` (Opus); `Abnahme: erreicht`/`nicht erreicht` entscheidet, beim zweiten Mal Status `po` (`dirigent.py abnahme neu <repo>#<n>`). Ablage `abnahmen.json`.

Epic-Abnahme (#916): Alle Teile fertig → Sitzung `Epic-Abnahme #n`; `erreicht` (Status `abschluss`), `nicht erreicht` (neue Teile, neue Runde) oder `… bis <ISO-Zeit>`; nach 3 Runden ohne Erfolg der PO (`abnahme neu`). Ablage `epic_abnahmen.json`. Gleiche Aktion zu oft → Störung `wiederholung`.

Abschluss (#919): Danach Sitzung `Abschluss Epic #n` (Opus, Rechner des Dienstes): Bericht und Vorführung als `Epic-Abschluss: vorgestellt` + `Für den PO:`; der Dienst schließt das Epic und meldet den Satz. `bestätigt` → Sitzung zu; `Einwände` → Epic wieder offen. Ohne Bericht Störung `abschluss_ohne_bericht`. Nachträglich: `dirigent.py abschluss <repo>#<Epic>`.

Anstoßen (#913): ruht sie ohne `wartet`, nach 5 Min einmal `next`, 5 Min darauf `melden_haenger`.
Arbeitend/Hintergrundlauf: kein Anstoß, Hänger ab 180 Min (#967).
Ruht sie, `state=du`, `next` ohne `/` (z. B. Freigabe): nur `melden_wartet` (#990).

Wartefrist (#902): `waiting "…" --bis <ISO-Zeit>` → Token `wartet_bis`. Davor nur `melden_geplant`; danach, wenn sie steht, einmal `wecken`, nach 5 Min `melden_haenger` (mit Hintergrundlauf erst nach 180 Min); arbeitet sie, zählt die Schwelle ab Fristablauf.

Nutzungslimit (#1012): ruhend mit `You've hit your … limit · resets …` als letzter Meldung → `melden_pausiert`; der Rechner bis zur Rücksetzzeit ohne Start, Anstoß, Wecken, Meldung, Fragesitzung (weicht aus). Danach einmal Fortsetzen-Satz an eigene Sitzungen, 5 Min Ruhe; 60 s ohne Meldung beendet die Sperre früher. `limit.json`.

PO und Stillstand (#943): Abnahme- oder Epic-Fall `po` → genau eine Fragesitzung (Sonnet), die technische Ursachen selbst klärt und dem PO den Rest in Alltagssprache mit Empfehlung per AskUserQuestion vorlegt; erledigt und ruhend zu. Offene, nicht-`deferred` Aufgaben ohne arbeitende, beim PO offene oder startende Sitzung seit 15 Min, ohne Fehlstartsperre → Störung `stillstand`. Bereiche des Dienstes ohne Claude-Agent schließt der nächste Takt (`verwaist_schliessen`). Ablage `po.json`.

## Ortsregel

Belegt: Arbeitende jedes Projekts, Starts < 5 Min (#969). `ohne_repos` je Rechner: dort nicht, außer mit Label `ort:<rechner>` (klein, `-` statt Leerzeichen).

## Rechner und Auslastung (#963, #1049)

`<Dienstordner>/rechner.json`, Reihenfolge = Ortswahl: `plaetze`, `ssh`, `mobil`, `zugang`, `ordner` (Repo → Pfad, nur diese), `arbeitsordner` (#1046). Eigener: `OPENSPEC_DIRIGENT_RECHNER`, `zugang: lokal`, einziger ohne `ssh`, Systemname; ohne Datei nur er (1 Platz), kaputt: Exit 1. Übergang (#1050), ohne `plaetze`: `henemm-infra` (`rechner.json`, `sitzung-starten.sh`). Bekannt: eingeschaltete aus `herdr machine list`; unbekannte und mobile, ausgeschaltete Rechner: keine Plätze, kein Ausfall. Je Lauf eigene Messung (#1066): kritischer Speicherdruck oder Load ≥ Kerne → dort kein Start (laufende bleiben); Messung gescheitert: keine Sperre (Protokoll `kapazitaet`).

Ausfall (#983): fester Rechner zwei Läufe in Folge unerreichbar → einmal `~/claude-mq/send.sh` (`OPENSPEC_DIRIGENT_MELDEN`); gescheitert: Exit 1, später erneut. `ausfall.json`.

Fehlstart: Start übersteuert `enabledPlugins: false`.

## Altweg (Sitzung ohne Dienst)

Migrationspfad: `hook_utils.dirigent_uebernehmen(None, '<Repo>', <Epic>, <Plätze>)` (`False`: anderer aktiv), dann `dirigent.py plan` und die Aktionen selbst ausführen (`starten` per `herdr_bridge.start_session(..., handoff=False)`, `schliessen` per `workflow.py handoff --close-prev <pane> --fertig`), `dirigent.py ausfall` bei Ausfall. Altweg: `dirigent.py warten` (Hintergrund) weckt bei Änderung.

## Grenzen

`plan` handelt nie selbst. Ein Dirigent je Epic.

## Versions-Marker (Pflicht)

Letzte Nachricht endet so (Gründe: `docs/befehle/fusszeile.md`):

❗ Du: `/<befehl> #<N>` — <ein Halbsatz, warum>
ℹ️ Status: Workflow `<name>` · Phase `<x>` von 8
<<<<<<< HEAD
⚙ /dirigent · agent-os-openspec 4.90.0
=======
⚙ /dirigent · agent-os-openspec 4.89.4
>>>>>>> 9b97f335 (fix: Selbst-Leeren – nach Abbruch geht die Arbeit weiter, Release 4.89.4 (Refs #1178))

Erste Zeile genau einmal, in einer Form: `✅ Erledigt: <was>. …` (abgeschlossen), `⏳ Läuft noch: <worauf gewartet wird>. …` (vorher `workflow.py waiting "…"`, danach `--clear`) oder `❗ Du: …` (PO ist dran, auch wenn du nur auf ihn wartest; dringend `‼️`). Genaue Zeile: `workflow.py endstate`.

Schritt/Phase = Stand AM ENDE dieser Nachricht: Hook-Hinweis („Nächster Pflicht-Schritt“), nach eigenem Phasenwechsel `workflow.py status`; ohne Hinweis keine Statuszeile. Vor `phase8_complete` ist der Schritt Pflicht (nie bei Bedarf/optional), Workflow nie fertig/abgeschlossen/erledigt. In frei formulierten Arbeitsstandsmeldungen steht er vor `/clear`- oder Kosten-Empfehlung (Übergabe-Blöcke oben bleiben unverändert). Platzhalter ersetzen; nach dem Übergabe-Block, ⚙-Zeile wörtlich zuletzt, auch wenn die übrigen Zeilen entfallen.
