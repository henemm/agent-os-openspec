# Kontext: dirigent-rechner-auslasten (#963), Befunde aus Intake und Spec

- `herdr machine list` (Server): tabgetrennt `id, Name, ssh-Ziel, Sitzung, enabled`; heute nur iMac.
- Rechnerabfrage: `lage_uebersicht._machines()` liest `config.yaml` `herdr.plan_pane.machines: [iMac]`; `collect_sessions()` meldet nur diese als unerreichbar. `dirigent._ist` setzt alle anderen auf erreichbar (Ursache #929).
- Entwurf: unbekannt oder mobil-und-aus -> `erreichbar[r] = False` plus `ist["kein_ausfall"]`, damit `plan()` kein `melden_rechner` erzeugt; Abnahme/Epic/Abschluss (`dirigent_abnahme._rechner`) folgen dann von selbst. Last-Sperren getrennt als `ist["gesperrt"]`, nur in `_freie_rechner`.
- `dirigent_dienst.ist_sammeln` führt je Repo zusammen: neue Schlüssel dort mitnehmen; Messung und Rechnerliste je Lauf nur einmal holen (zwischenspeichern).
- `rechner.json` über denselben Suchweg wie `PROJEKTE_PFADE` in `dirigent.py`; Rückfall = Werte im Code.
- Startordner: `dirigent_dienst._starten` -> `herdr_bridge.remote_cwd` macht `/Users/hem/Developer/<repo>`; auf dem MacBook Pro abweichend: gregor_zwanzig liegt in `gregor-zwanzig`. Dort vorhanden: agent-os-openspec, gregor-zwanzig, loose-ends, Restock, helix-mvp. Kein git-Ordner henemm-infra.
- MacBook Pro geprüft (nur gelesen): herdr 0.9.5 wie Server, claude 2.1.345, gh angemeldet, Plugin 4.48.74, 15 Kerne. ssh-Alias `mbp`, herdr unter /opt/homebrew/bin.
- `pgrep -x claude` zählt dort Chrome-Helfer mit: `sitzungen` im JSON besser aus `lage.lies_herdr` (Anzahl Agenten).
- henemm-infra: `MAX_SITZUNGEN=4` in `scripts/lage.py` und `scripts/sitzung-starten.sh`; Tests mit „3 von 4“ / „3/4“ in `tests/test_sitzung_starten.py`, `tests/test_lage.py`. Eigenen Worktree nehmen. Dienst ruft `scripts/dirigent-takt.sh` alle 2 min, Checkout `~/.openspec/dirigent/agent-os-openspec` = origin/main.
- Reihenfolge: erst henemm-infra und `herdr machine add` klären, dann dieses Repo; `herdr machine add --label "MacBook Pro" mbp` erst eintragen, wenn der neue Dienst-Code läuft.
