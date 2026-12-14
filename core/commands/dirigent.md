# Dirigent

`/dirigent <Repo> #<Epic>` (#881): hält alle Rechner mit offenen Epic-Kindern ausgelastet, schließt Fertiges, meldet Wartestellen und Hänger. `dirigent.py plan` entscheidet, die Sitzung führt aus.

## Übernehmen (auch nach `/clear`)

`hook_utils.dirigent_uebernehmen(None, '<Repo>', <Epic>, {'iMac': 5, 'Server': 2, 'MacBook Pro': 4, 'MacBook Air': 0})`. `False`: anderer Dirigent aktiv, dem PO sagen, aufhören. Seitenleiste einmal: `unteraufgaben-seitenleiste.sh --epic <Epic>` (henemm-infra).

## Ortsregel

Plätze nur auf erlaubten Rechnern laut `PROJEKTE` in `henemm-infra/scripts/sitzung-starten.sh` (#888); Label `ort:imac` am Issue erlaubt den iMac.

## Runde

1. `python3 .claude/hooks/dirigent.py plan`: je Zeile eine Aktion (JSON: `art`, `issue`, `rechner`, ggf. `pane`, `minuten`).
2. Ausführen:
   - `starten`: erst `dirigent.py gestartet <issue> <rechner>`, dann `/00-intake #<issue>` per `herdr_bridge.start_session(prompt, cwd, label=f"#<issue>", workspace=True, handoff=False)` bzw. `start_session_remote(..., "<rechner>")`.
   - `schliessen`: `workflow.py handoff --close-prev <pane> --fertig`; schon weg = Erfolg. Wer schließt was: der Aufräumer schließt nur Vorgängerinnen mit Übergabe-Beleg (ohne `--fertig`), der Dirigent nur Panes geschlossener Issues.
   - Alle `melden_*` (außer `melden_rechner`) und `fehler`: eine Zeile in Sitzung/Leiste, nie Telegram.
3. `dirigent.py ausfall`: je `senden`-Zeile eine Nachricht, auf dem Server `/home/hem/claude-mq/send.sh infra broadcast high "Rechner <R> nicht erreichbar" "<Details>"` (Mac: `ssh henemm`); nach 2 Runden, einmal je Störung.
4. **Pflicht:** `dirigent.py warten` im Hintergrund als Wecker, dann Turn beenden. Bei `aenderung`/`zeitlimit` zurück zu 1.

## Dienst ohne Sitzung (#895)

`dirigent.py run` führt je Auftrag eine Runde selbst aus (Start über den Fernstart-Weg, Schließen des Arbeitsbereichs, Meldungen nur ins Protokoll `dirigent.log`); Sperre gegen Doppelläufe, Exit 1 bei gescheiterter Aktion. Aufträge: `dirigent.py auftrag add <Repo> #<Epic>` oder Kette `#<N> [<Repo>]#<M> …`, `auftrag list`, `auftrag remove <Schlüssel>`; Daten in `$OPENSPEC_DIRIGENT_DIR`. Takt und Heartbeat folgen in #896.

## Grenzen

`dirigent.py plan` handelt nie selbst; ausgeführt wird von der Sitzung oder von `dirigent.py run`. Ein Dirigent je Epic. Beenden: `workflow.py queue clear`.
