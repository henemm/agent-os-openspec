# Kontext: Dirigentenmodus (#881)

## Auftrag (PO 2026-12-13)
Per Knopfdruck soll eine Sitzung zum Dirigenten eines Epics werden: Kontrolle über das Epic, Seitenleiste für den PO, Meldung bei „PO gefragt“ und bei Hängern, vor allem **alle Rechner möglichst ausgelastet**. Vorgabe: vor Umsetzung echte Seitenleisten ansehen und Best Practice recherchieren (Ist-Aufnahme und erste Recherche: Issue-Kommentar 7668135732).

## Bausteine (Ist)
- **Plugin** `core/hooks/lage_uebersicht.py` (#765): Plan-Fenster-Übersicht für „steuernde Sitzung“ mit Auftrag (`.claude/auftrag/<key>.json`, `hook_utils.auftrag_*`); liest herdr je Rechner (`herdr.plan_pane.machines`) + GitHub-Titel/Claims. Zeigt Zustand arbeitet/wartet auf dich/ruht, offene ohne Sitzung (rot), nicht erreichbare Rechner. Nur lesend.
- **Plugin** `next_suggestion.py` (`choose`, Spur/Epic, claimed, offene PRs, Meilenstein), `workflow.py claim`, `herdr_bridge.start_session / start_session_remote` (Start frischer Sitzungen, auch remote per `--machine`).
- **henemm-infra** `seitenleiste.py` (310 Z.) + `unteraufgaben-seitenleiste.sh` (101 Z., `--epic`, `--zeigen`, `--laufen`, Zustand `~/.local/state/unteraufgaben`), `lage.py` (836 Z., Register aus Claims, herdr, Cloud, Kapazität Server/iMac via Swap/Speicher, „seit“-Zustand), `sitzung-starten.sh` (Ortswahl iMac vor Server, `--ort`), `herdr-aufraeumer.py`.
- Regeln heute nur als Text (CLAUDE.md, Memory `feedback_steuerung_aktiv_ueberwachen`).

## Ist-Aufnahme der Leisten (aus Issue)
Healthy Habits: 25/27 „fertig“ verdecken die zwei relevanten; keine Kapazität, keine Dauer, Wartestelle nicht in der Leiste. gregor_zwanzig: „steht“ ohne Grund/Dauer, nur Nummern, Server/MBP leer ohne Hinweis. Restock: „steht · ? · Opus“ ohne Phase/Grund; drei Issues „später“ bei freiem iMac/Server → fehlende Auslastung.

## Erkenntnisse für die Analyse
- Zwei Orte für ähnliche Logik (Plugin `lage_uebersicht`, Infra `seitenleiste.py`/`lage.py`): Dopplung; der Dirigent braucht „Ist-Zustand + Soll aus Epic“ an **einer** Stelle.
- Festlegung „herdr tippt nie“: der Wächter darf lesen und anzeigen; Aktionen (schließen, starten) macht die Dirigentensitzung selbst → Wächter weckt nur (z. B. Monitor/ScheduleWakeup), startet selbst nichts.
- Auftrag-Mechanik (`auftrag`, `spur`) überlebt `/clear` bereits: Kandidat für den Dirigenten-Zustand (Epic, Rechner, Plätze, Schwellen).
- Offene Teile: Plätze je Rechner (WIP-Grenze), Hänger-Erkennung (Dauer ohne Zustandswechsel, Phase „?“), Abhängigkeiten/Reihenfolge im Epic vor Auslastung, Idempotenz (gestartet-aber-noch-nicht-laufend zählt als Ist).

## Best Practice (aus Issue, in /20-analyse zu ergänzen)
Kubernetes-Reconcile (Soll/Ist, zustandsgetrieben, idempotent), Anthropic Orchestrator-Worker (präzise Aufträge, ~15× Token, nur unabhängige Teile), Parallel-Coding (Worktree-Isolation, Benachrichtigung bei Eingabebedarf), Kanban-WIP-Grenzen. Eigene Recherche offen: Scheduling mit Abhängigkeiten (DAG/kritischer Pfad), Hänger-Erkennung (Watchdog/Heartbeat, Zeitüberschreitung je Phase).

## Offen (Fragen)
Wo lebt der Wächter (Plugin vs. Infra)? Schwellen für „steht“? Plätze je Rechner (Speicher-Messung aus lage.py nutzbar)? Wird das per `/dirigent` Plugin-Befehl und Infra-Skript geteilt (zwei Repos → Epic-Schnitt)?

## Analysis

### Art und Ziel
Feature. Kern: eine Sitzung per `/dirigent <Repo> #<Epic>` zur Steuerung eines Epics machen, die regelbasiert (ohne Modell) Soll (offene Epic-Kinder in Plan-Reihenfolge) gegen Ist (herdr-Sitzungen aller Rechner, Claims, frisch Gestartetes) abgleicht, freie Plätze füllt, Fertiges schließt, Wartestellen und Hänger meldet. Hauptziel PO: Rechner auslasten.

### Recherche (ergänzt zum Issue-Kommentar)
- Kontrollschleife nach Reconcile-Muster: zustandsgetrieben, jede Runde volle Neubewertung, Aktionen idempotent; „gestartet, noch nicht sichtbar“ zählt als belegt (sonst Doppelstart). https://kubernetes.io/docs/concepts/architecture/controller/
- Abhängigkeiten: List-Scheduling, nur bereitstehende Aufgaben (Vorgänger erledigt) kommen in die Liste, Priorität = Plan-Reihenfolge (Ersatz für kritischen Pfad, Epic-Reihenfolge ist schon priorisiert). https://en.wikipedia.org/wiki/List_scheduling
- Hänger: Heartbeat-Timeout statt Gesamt-Timeout (Temporal: heartbeatTimeout vs. startToClose); Schwelle = erwartete Höchstdauer + Puffer, hier „Zustand unverändert seit“ je Phase. https://docs.temporal.io/encyclopedia/detecting-activity-failures , https://janbjorge.github.io/pgqueuer/guides/heartbeat/
- Wecken in Claude Code: Hintergrund-Befehl, der blockiert bis sich der Abgleich ändert (oder Zeitlimit) und dann endet, weckt die Sitzung genau einmal; kein kurzes ScheduleWakeup-Polling (Spec feat-88).

### Bausteine (wiederverwenden, nicht neu bauen)
- Ist: `lage_uebersicht.collect_sessions(repo)` (alle Rechner parallel, Zustand, Phase, nicht erreichbare Rechner).
- Soll: `next_suggestion._fetch_session`/`_session_choice` (Epic-Kinder in Plan-Reihenfolge, Filter belegt/offener PR).
- Zustand über `/clear`: `hook_utils.auftrag_*` (Auftrag je Sitzung), Feld für Epic/Plätze/Schwellen/`gestartet_um`.
- Aktionen: `herdr_bridge.start_session` / `start_session_remote(--machine)`, `workflow.py claim`; Schließen über `close_predecessor`/`_hc_close`, `herdr-aufraeumer.py` bleibt Rückfall.
- Ortswahl/Kapazität: `sitzung-starten.sh --ort`, `lage.py messe_kapazitaet` (iMac MAX_SITZUNGEN=4, Druck/Load; Server nur Swap).
- Leiste: infra `seitenleiste.py` (`--epic`), heute ohne Dauer, ohne Kapazität, Fertige nicht eingeklappt.

### Varianten
| | A Plugin-Kern + `/dirigent` | B Dienst in infra `lage.py` | C nur Befehlstext |
|---|---|---|---|
| App-Code | Plugin ~240 Z. (1 neues Modul + Auftrag-Feld), Befehl ~60 Z. Text | infra ~300 Z. in schon 836 Z. großer Datei | 0, ~80 Z. Text |
| Auslastung verlässlich | ja, regelbasiert, idempotent | ja | nein (Gedächtnis) |
| Grundsätze | erfüllt („Start nur durch Claude-Sitzung“, „herdr tippt nie“) | kippt beide | erfüllt formal |
| Token/Stunde | ~0 ruhig, 40–100k bei vielen Wechseln | 0 | unbestimmt (Polling oder Vergessen) |
| Risiko | mittel | hoch | Betrieb: hoch |

Empfehlung **A**. Alternative B würde gelten, wenn der PO die Festlegung „Starten nur durch Claude-Sitzungen / herdr tippt nie“ (docs/architektur.md, #662/#663) aufgibt.

### Schnitt (Grenzen je Änderung)
#881 wird Epic. Dieser Workflow liefert den senkrechten Schnitt Plugin:
1. **(dieser Workflow)** `core/hooks/dirigent.py`: `plan(soll, ist, plaetze, jetzt) -> Aktionen` als reine Funktion (starten/schließen/melden-wartet/melden-steht), `warten` (blockiert bis Plan sich ändert, höchstens 20 min, Entprellen 60 s, gibt Ereignis aus und endet), Auftrag-Felder; Befehl `core/commands/dirigent.md` (Schleife: plan → ausführen → `warten` im Hintergrund neu scharf). ≤ 250 Z. App-Code, ≤ 5 Dateien.
2. infra: Leiste — Fertige einklappen, Block „Braucht dich“ (❗ mit Grund), „steht seit … (Grund)“, Titel statt Nummer, freie Plätze je Rechner, „später: wartet auf #X“.
3. infra: Kapazität je Rechner als JSON aus `lage.py` (statt Text), damit der Dirigent Druck/Swap nutzt (bis dahin feste Plätze + iMac-Messung über `sitzung-starten.sh --ort`).
4. Plugin: Abstimmung mit `herdr-aufraeumer`, Telegram nur bei Rechner-Ausfall, Doku/CLAUDE.md-Regeltext auf `/dirigent` umstellen.
Folge-Issues werden in /30-write-spec angelegt.

### Regeln (Vorschlag)
- Plätze (**PO-Entscheidung 2026-12-13**): iMac 5, Server 2, MacBook Pro 4, MacBook Air 0. Nicht erreichbar (z. B. zugeklappt) = 0, Meldung ohne Telegram. Speicherdruck kritisch / Load ≥ Kerne bleibt Sperre (Starter-Regel). Folge: infra `MAX_SITZUNGEN=4` (sitzung-starten.sh, lage.py) passt nicht zu iMac 5, Grenze im Folge-Issue auf die Dirigenten-Plätze abstimmen.
- Belegt = herdr-Sitzung am Issue ODER aktiver Claim ODER Start < 5 min her.
- Bereit = offenes Epic-Kind ohne Sitzung/Claim/offenen PR, nicht `status:deferred`, Vorgänger laut „wartet auf #X“/„blocked by“ erledigt.
- „steht“: Zustand unverändert länger als Schwelle je Phase (Analyse/Spec 20, RED 20, Implementierung 30, Validierung/Gegenprüfung 25, unbekannt 10 min); „wartet auf dich“ sofort ❗; 2× Schwelle = Hänger-Meldung an PO.
- Ein Dirigent je Epic (Sperre im Auftrag), höchstens ein Start je Runde und Rechner.

### Risiken
Doppelstart (gegen: Claim vor Start, `gestartet_um`), Wettlauf mit Aufräumer (Schließen prüft Zustand neu, „schon weg“ = Erfolg), stiller Stillstand wenn Wecker nicht neu scharf (Befehlstext erzwingt Neu-Scharfschalten in jeder Runde; Leiste zeigt „Dirigent zuletzt aktiv“ in Schritt 2), Token durch häufiges Wecken (nur bei Planänderung, Entprellen).
