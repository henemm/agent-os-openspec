# Kontext: #1069 Hauptordner selbst nachziehen (Epic #1060)

## Ist (4.52.1)
- `core/hooks/session_singleton_guard.py`: `_do_sync_main` (ab Z. ~950) bricht im Worktree ab; `_is_sync_main_command` ist die einzige Bash-Ausnahme im Hauptordner.
- `core/hooks/session_banner.py`: zweite Umsetzung derselben Regeln (`_blocker`, `_ff_merge`, `_pull_forward`, `main_folder_sync`), nur bei Sitzungsstart im Hauptordner; Schalter `session_banner.behind_check`.
- `core/hooks/post_bash.py`: PostToolUse Bash (auch Failure), in `hooks/hooks.json` registriert; `framework_disabled()` steigt früh aus.
- `scripts/ship.py`: `push()` Z. 292, `merge_pr()` Z. 447, `start_plugin_refresh()` danach (Vorbild für Folgeaktion nach Merge).
- Helfer: `hook_utils.find_main_repo_from_worktree` (Z. 1655).

## Tests
- `tests/test_sync_main_169.py` (echtes Git, `clones`-Fixture; `test_sync_aborts_in_worktree` kehrt sich um), `tests/test_banner_behind_origin_185.py`.

## Doku
- `docs/bedienung.md` Abschnitte Worktree-Pflicht und Einstellungen.

## Risiken / offene Punkte für die Analyse
- Eine gemeinsame Umsetzung (Soll 3) statt der zwei vorhandenen.
- `gh pr merge` ohne lokalen Push: Fetch nötig; Zeitbudget im Hook.
- Hauptzweig erkennen: Nachziehen nur, wenn der Hauptordner auf dem Standardzweig steht.
- Im Framework-Repo selbst: Hauptordner stand bei Sitzungsstart auf einem fremden Zweig mit offenen Änderungen, darunter versionierte `__pycache__/*.pyc` (17 Dateien im Index, trotz `.gitignore`). Solche Dateien würden das Nachziehen dauerhaft verhindern.
- Die Sitzungsisolation von Claude Code verbietet direkte git-Befehle auf den Hauptordner; der Weg muss über Hook/Skript laufen.
- Offener PR #1067 (#885) ändert `docs/bedienung.md`, `config_loader.py`, Version: Konfliktgefahr beim Ausliefern.

## Analysis

### Art
Feature (Erweiterung vorhandener Logik), Risiko mittel: schreibt in einen Ordner außerhalb des eigenen Worktrees, aber nur per Fast-Forward.

### Befunde
- Die Banner-Umsetzung (`session_banner._blocker`/`_ff_merge`) ist die strengere: prüft auch laufenden Merge/Rebase, hat Zeitbudget, keine Anmeldedialoge, keine Autowartung. `_do_sync_main` prüft Merge/Rebase nicht und wartet bis 120 s je git-Aufruf.
- Beide prüfen nicht, ob der Hauptordner auf dem Standardzweig steht (Soll 3).
- `git push` meldet sein Ziel auf stderr (`... -> main`); `post_bash._extract_stdout` liest nur stdout.
- `gh pr merge --delete-branch` aus einem Worktree kann den PR übernehmen und danach trotzdem mit Fehler enden, weil `main` schon im Hauptordner ausgecheckt ist (Annahme, nicht nachgestellt). Das Ereignis ist dann PostToolUseFailure: nach `gh pr merge` deshalb auch im Fehlerfall prüfen. Ist nichts übernommen, gibt es nichts nachzuziehen, also stumm.
- `ship.py` kann im Hintergrund laufen; PostToolUse meldet dann nicht das Ende. `ship.py` muss nach dem Merge selbst nachziehen.
- `post_bash.main` steigt bei `framework_disabled()` aus, die Worktree-Pflicht gilt dort aber weiter: Nachziehen gehört vor diesen Ausstieg.
- Zwei Worktrees können gleichzeitig nachziehen (`index.lock`): schlägt der Merge fehl, Rückstand neu messen; 0 gilt als erledigt.

### Ansatz (Empfehlung)
Ein gemeinsamer Kern in `session_banner.py`, aus `main_folder_sync` herausgelöst: `sync_folder(folder, ...)` mit strukturiertem Ergebnis (aktuell / nachgezogen N / Grund). Aufrufer: Banner, `sync-main` (Worktree wird auf den Hauptordner aufgelöst), `post_bash`, `ship.py`. Die Regeln in `_do_sync_main` entfallen.
- Auslöser in `post_bash`: `git push` nur bei Erfolg und Ziel Standardzweig; `gh pr merge` immer. Nur aus einem Worktree.
- Hinweis nur, wenn der Standardzweig im Hauptordner wirklich zurückliegt.
- Schalter `main_folder.auto_sync` (Vorgabe an); `session_banner.behind_check` bleibt für den Sitzungsstart.
- Jeder Fehler wird geschluckt, Exit 0.

### Alternativen
- Neues Modul `main_sync.py`: sauberer Name, verschiebt aber rund 190 Zeilen samt Tests, die `session_banner._git` ersetzen; sprengt die Grenze von 250 Zeilen.
- Nur `sync-main` freigeben, kein Automatismus: kleiner, erfüllt Soll 1 nicht.
- Frühere Entscheidung, die kippt: #169 (`sync-main` nur im Hauptordner). Der Grundsatz aus #399, dass der Banner im Worktree schweigt, bleibt.

### Umfang
`session_banner.py`, `session_singleton_guard.py`, `post_bash.py`, `scripts/ship.py`, `config.yaml`; geschätzt +150/-70 Zeilen App-Code. Dazu Tests, `docs/bedienung.md`, CHANGELOG, Version (nach #1067).

### Nicht enthalten
Versionierte `.pyc`-Dateien im Framework-Repo: läuft in #980, betrifft nur dieses Repo.

### Unabhängige Bewertung (Plan-Agent): Plan trägt, Festlegungen dazu
- Standardzweig: `origin/HEAD`, sonst `main`/`master`. Der Kern zieht heute den Upstream jedes ausgecheckten Zweigs nach; der Hauptordner dieses Repos stand real auf einem Arbeitszweig.
- Auslöser `git push`: Befehlstext enthält `git push` und das Ziel ist der Standardzweig, belegt durch `-> <zweig>` in stdout oder stderr, ersatzweise durch den Refspec im Befehl (`-q`). Pushes auf Arbeitszweige bleiben stumm, sonst käme der Hinweis bei jedem Push.
- Auslöser `gh pr merge`: Befehlstext genügt, danach Fetch und Rückstand messen. `additionalContext` bei PostToolUseFailure nutzt `post_bash` schon (#403).
- Hauptordner aus dem ersten Eintrag von `git worktree list` (wie `_main_checkout`), nicht aus dem Pfadmuster.
- Ergebnis des Kerns kennt auch „lokal voraus“ (`sync-main` meldet das mit Exit 0).
- `ship.py` ruft `sync-main` als Unterprozess mit Zeitgrenze auf, vor `start_plugin_refresh`.
- Nicht erfasst: `gh pr merge --auto` und Übernahmen im Browser; der nächste Auslöser oder Sitzungsstart holt sie nach. In `docs/bedienung.md` nennen.
- Bricht: `test_sync_aborts_in_worktree`, kehrt sich um und braucht ein echtes `git worktree add`. `docs/architektur.md` Z. 416-420 mitändern.
