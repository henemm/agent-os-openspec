bump: patch

### Fixed — Worktree-Pflicht: `git commit` & Co. im Haupt-Ordner per `-C`/`cd` gesperrt (#1573)
- `session_singleton_guard`: Aus einer Arbeitskopie heraus sperrt der Wächter `git commit`, `checkout`, `switch`, `reset`, `merge` und `rebase`, wenn `git -C <Haupt-Ordner>` oder `cd <Haupt-Ordner> && git …` einen Haupt-Ordner mit Worktree-Pflicht trifft (eigenes und fremdes Projekt). Frei bleiben `worktree add`, `fetch`, Lesen, Override, `worktree: required: false` und Repos ohne `.claude/`.
