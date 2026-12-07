# Mini-Spec: fix-768-waitid-macos (Issue #768)

`qa_gate.py --run` wartet auf das Ende des Testlaufs mit `os.waitid(..., WNOWAIT)`
(Ende erkennen, ohne den Prozess abzuholen, #404 F002). Python unter macOS kennt
`os.waitid` erst ab 3.13; mit 3.12 (Homebrew, iMac-venv) und 3.9 (System) endet
`--run` mit `AttributeError`. Nachgestellt auf dem iMac mit Python 3.12: 25 Tests rot
(test_qa_gate_run_345 11, test_qa_run_require_404 11, test_qa_stamp_forgery_404 1,
test_agent_spawn_gate_578 2); mit 3.14 alle grün.

## Was ändert sich

- **`core/hooks/qa_gate.py` `_leader_exited`**: Rückfall-Kette
  1. `os.waitid` vorhanden → unverändert.
  2. sonst `select.kqueue` (macOS/BSD): `KQ_FILTER_PROC` + `KQ_NOTE_EXIT` wartet bis
     `timeout` auf das Ende, **ohne zu reapen** — gleiche Semantik wie WNOWAIT. Ein
     zurückgegebenes Ereignis (Exit oder `EV_ERROR`/ESRCH bei Zombie oder fremder PID)
     und `OSError` beim Registrieren gelten als „beendet“; leere Antwort bis zur Frist
     als „läuft noch“.
  3. weder noch → `RuntimeError` mit klarer Meldung (kein stiller Fehlschluss).
- Bewusst **kein** `waitpid(WNOHANG)`-Rückfall: der holt den Prozess ab. Danach könnte
  die Gruppen-ID einem fremden Prozess gehören (#404 F002), und `proc.wait()` bekäme
  ECHILD und meldet dann Exit 0 — ein roter Lauf würde grün.
- CHANGELOG, Version 4.45.1.

## Was darf sich nicht ändern

- Linux und Python ≥ 3.13 unter macOS: unverändert `os.waitid`.
- Gruppen-Kill nach Timeout, Exit-Code-Urteil „rot gewinnt“, Stempel.

## Inline-Test

- [ ] Ohne `os.waitid` (monkeypatch) und mit Ersatz-kqueue: `run_and_capture` liefert
      Exit-Code und Ausgabe korrekt (grün und rot), Timeout beendet die Gruppe.
- [ ] Ersatz-kqueue: Ereignis → True, leere Antwort → False nach Frist, OSError → True.
- [ ] Ohne `os.waitid` und ohne `select.kqueue` → `RuntimeError`.
- [ ] Auf dem iMac mit Python 3.12 (echtes kqueue): die vier betroffenen Testdateien
      und `test_bash_gate_erkennung_299` grün.
