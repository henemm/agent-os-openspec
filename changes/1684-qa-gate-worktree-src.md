bump: patch

### Fixed — qa_gate --run testet im Worktree den Worktree-Code (#1684)
- Bei `src/`-Layout setzt `qa_gate.py --run` im Worktree `PYTHONPATH=<worktree>/src`, damit ein editable install der Hauptkopie (verlinkte `.venv`) den Worktree-Code nicht verdeckt.
