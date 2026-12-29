bump: patch

### Changed — Rückbau Teil 4c-1: Fernstart, Übergabedatei und Leitstand-Freigabe entfernt (#1712)

- `herdr_bridge`: toter Fernstart (`start_session_remote`), `prompt_pane`, `pane_lesen`, `close_pane_workspace` und `_pp_*`-Hilfen entfernt.
- `handoff_file`: schreibt keine Übergabedateien mehr, räumt nur noch alte weg.
- `leitstand_freigabe`: Spec-Freigabe durch den Leitstand entfernt, nur die `hc`-/SSH-Hilfen für `melden.py` bleiben.
