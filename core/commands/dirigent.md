# Dirigent

`/dirigent <Repo> #<Epic>` (#881): Diese Sitzung hält alle Rechner mit offenen Epic-Kindern ausgelastet, schließt Fertiges, meldet Wartestellen und Hänger. Was zu tun ist, entscheidet `dirigent.py plan`; die Sitzung führt nur aus. Kein Telegram, kein eigener Code.

Plätze (PO 2026-12-13): iMac 5, Server 2, MacBook Pro 4, MacBook Air 0.

## Übernehmen (auch nach `/clear`)

`hook_utils.dirigent_uebernehmen(None, '<Repo>', <Epic>, {'iMac': 5, 'Server': 2, 'MacBook Pro': 4, 'MacBook Air': 0})` (aus `.claude/hooks/`). `False`: anderer Dirigent aktiv, dem PO sagen, aufhören. Nach `/clear` ist `True` normal; Zustand steht im Auftrag. Seitenleiste (einmal, henemm-infra): `unteraufgaben-seitenleiste.sh --epic <Epic>`.

## Runde

1. `python3 .claude/hooks/dirigent.py plan`: je Zeile eine Aktion (JSON: `art`, `issue`, `rechner`, ggf. `pane`, `minuten`).
2. Ausführen:
   - `starten`: erst `dirigent.py gestartet <issue> <rechner>`, dann Prompt `/00-intake #<issue>` per `herdr_bridge.start_session(prompt, cwd, label=f"#<issue>", workspace=True)` (Server) bzw. `start_session_remote(prompt, cwd, f"#<issue>", "<rechner>")`.
   - `schliessen`: `workflow.py handoff --close-prev <pane>`; Pane schon weg = Erfolg.
   - `melden_*`, `fehler`: dem PO eine kurze Zeile (Issue, Rechner, Minuten). Keine Rückfrage.
3. **Pflicht:** `python3 .claude/hooks/dirigent.py warten` im Hintergrund (`run_in_background`) als Wecker, dann Turn beenden. Ohne Wecker schläft der Dirigent ein.
4. Wecker meldet `aenderung`/`zeitlimit`: zurück zu 1.

## Grenzen

`dirigent.py` handelt nie selbst. Ein Dirigent je Epic. Vorgänger zählen nur im Epic. Beenden: `workflow.py queue clear`.
